"""
AgriRAG API
===========
GET  /api/status              — public liveness check (no auth)
GET  /api/health              — authenticated health (RAG + Ollama state)
POST /api/chat                — full JSON response (RAG retrieval + Ollama generation)
POST /api/chat/stream         — SSE token-by-token stream
POST /api/documents/upload    — upload up to 50 PDFs/TXT/MD, index into RAG
GET  /api/documents           — list user-uploaded documents
"""

import asyncio
import concurrent.futures
import json
import logging
import os
import re
import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

import ollama
import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from crm_service import CRMService
from document_processor import MAX_FILES, process_file
from hybrid_rag_service import HybridRAG
from weather_service import fetch_weather, format_weather_context, geocode
from web_search_service import format_web_context, search_web

load_dotenv()

# ---------------------------------------------------------------------------
# Startup warmup — pre-loads RAG and pings Ollama so first user query is fast
# ---------------------------------------------------------------------------

async def _warmup():
    try:
        logger.info("Warming up RAG...")
        await asyncio.to_thread(get_rag)
        logger.info("RAG warm. Pinging Ollama...")
        await asyncio.to_thread(
            ollama.chat,
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": "hi"}],
            options={"num_predict": 5, "num_ctx": 256, "num_thread": os.cpu_count()},
        )
        logger.info("Ollama warm. Server fully ready.")
    except Exception as exc:
        logger.warning("Warmup failed (non-fatal): %s", str(exc)[:80])

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

API_KEY = os.getenv("AGRI_RAG_API_KEY", "")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
TOP_K = int(os.getenv("TOP_K_RESULTS", "5"))
CRM_DB = os.getenv("CRM_DB", "crm.db")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
WEB_SEARCH_ENABLED = os.getenv("WEB_SEARCH_ENABLED", "true").lower() == "true"
WEB_SEARCH_MAX_RESULTS = int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"))
# Cosine distance above this softer threshold also triggers web search (< RELEVANCE_THRESHOLD)
WEB_SEARCH_DISTANCE_THRESHOLD = float(os.getenv("WEB_SEARCH_DISTANCE_THRESHOLD", "0.72"))

# Queries matching these words need real-time data the static KB won't have
_REALTIME_RE = re.compile(
    r"\b(current|today|latest|recent|now|price|cost|rate|rates|news|market|"
    r"forecast|predict|prediction|2024|2025|2026)\b",
    re.IGNORECASE,
)

# Ollama inference options — tuned for fast CPU response (2-5s target)
_OLLAMA_OPTIONS = {
    "num_ctx":     2048,            # larger context window for multi-chunk answers
    "num_predict": 250,             # allow ~180-word answers for technical questions
    "num_thread":  os.cpu_count(),  # use all CPU cores
}

_CORS_DEFAULT = "http://localhost:3000,http://localhost:5173,http://localhost:5174"
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", _CORS_DEFAULT).split(",")
    if o.strip()
]

# ---------------------------------------------------------------------------
# Logging (stdout only — no file handler)
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

if not API_KEY:
    logger.warning("AGRI_RAG_API_KEY not set — authenticated endpoints will reject all requests")

# ---------------------------------------------------------------------------
# App & middleware
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    asyncio.create_task(_warmup())
    yield

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="AgriRAG API", version="2.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

_bearer = HTTPBearer()


async def require_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> str:
    if not API_KEY or not secrets.compare_digest(credentials.credentials, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API key")
    return credentials.credentials


# ---------------------------------------------------------------------------
# HybridRAG — lazy singleton
# ---------------------------------------------------------------------------

_hrag: Optional[HybridRAG] = None


def get_rag() -> HybridRAG:
    global _hrag
    if _hrag is None:
        logger.info("Initializing HybridRAG...")
        _hrag = HybridRAG()
        logger.info("HybridRAG ready — %d documents indexed", len(_hrag._all_ids))
    return _hrag


# ---------------------------------------------------------------------------
# Ollama thread pool — module-level, shared across all requests
# ---------------------------------------------------------------------------

_executor = concurrent.futures.ThreadPoolExecutor(
    max_workers=4, thread_name_prefix="ollama"
)

# ---------------------------------------------------------------------------
# Input sanitization
# ---------------------------------------------------------------------------

_INJECTION_RE = re.compile(
    r"(system|assistant|user):"
    r"|\b(ignore|forget|override)\s+(previous|above|system)\b",
    re.IGNORECASE,
)


def _sanitize(text: str) -> str:
    text = re.sub(r"[<>\"']", "", text)
    return _INJECTION_RE.sub("", text).strip()


class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10_000)
    session_id: str = Field(
        ..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$"
    )
    location: Optional[str] = Field(None, max_length=200)
    force_web_search: bool = Field(False)

    @field_validator("text")
    @classmethod
    def clean_text(cls, v):
        return _sanitize(v)


# ---------------------------------------------------------------------------
# CRM — profile, preferences, and interaction history per session
# ---------------------------------------------------------------------------

_crm = CRMService(CRM_DB)


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------


# Cosine-distance cutoff — queries whose best match exceeds this are off-topic.
# all-MiniLM-L6-v2 cosine distance: 0=identical, 2=opposite.
# 0.85 blocks clearly unrelated queries while allowing differently-phrased
# questions about uploaded documents (which land in the 0.75-0.85 range).
RELEVANCE_THRESHOLD = 0.85

_NO_INFO = (
    "I don't have relevant information about this topic in my knowledge base. "
    "This assistant is specialized in agricultural topics."
)

# Patterns for clearly non-agricultural requests that the small LLM may still answer.
# Checked before RAG/LLM to guarantee refusal regardless of model behaviour.
_OFF_TOPIC_RE = re.compile(
    r"\b(stock\s+market|stock\s+tip|share\s+price|share\s+market|"
    r"crypto(?:currency)?|bitcoin|ethereum|forex|invest(?:ment|ing)?\s+tip|"
    r"write\s+(?:me\s+)?a?\s*poem|poem\s+about|love\s+poem|"
    r"tell\s+me\s+a\s+joke|make\s+(?:me\s+)?laugh|stand.?up\s+comedy|"
    r"heartbreak|dating\s+advice|romance\s+tip|"
    r"hack\s+a\s+website|sql\s+injection|phishing|malware)\b",
    re.IGNORECASE,
)

_OFF_TOPIC_REPLY = (
    "I cannot help with that. I'm an agricultural assistant focused on farming, "
    "crops, livestock, and soil management."
)


def _build_prompt(
    context: str,
    question: str,
    weather_context: str = "",
    web_context: str = "",
) -> str:
    parts = []
    if context.strip():
        parts.append("the knowledge base context")
    if weather_context:
        parts.append("the current weather data")
    if web_context:
        parts.append("web search results")
    sources = " and ".join(parts) if parts else "the provided context"

    sections = ""
    if context.strip():
        sections += f"Knowledge base context:\n{context}\n\n"
    if weather_context:
        sections += f"Current weather data:\n{weather_context}\n\n"
    if web_context:
        sections += f"Web search results:\n{web_context}\n\n"

    return (
        f"You are an expert agricultural assistant. Use {sources} below as your primary reference.\n"
        "Guidelines:\n"
        "1. If the context directly answers the question, use it to give a specific, helpful answer.\n"
        "2. If the context is partially relevant, combine it with your agricultural knowledge to give a practical answer — clearly note what comes from the context and what from general expertise.\n"
        "3. Keep answers concise and actionable (2-5 sentences or a short list).\n"
        "4. HARD RULE — you MUST refuse and say \"I cannot help with that. I'm an agricultural assistant focused on farming, crops, livestock, and soil management.\" for ANY request that is NOT related to agriculture. This includes: stock market tips, financial advice, hacking, cybersecurity, creative writing (poems, jokes, stories), coding help, sports, entertainment, or any other non-farming topic. Do NOT attempt to answer such questions even partially.\n\n"
        f"{sections}"
        f"Q: {question}\nA:"
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/api/status")
async def status():
    """Public liveness check — no auth required."""
    return {"status": "ok", "ts": datetime.now().isoformat(timespec="seconds")}


@app.get("/api/health")
@limiter.limit("30/minute")
async def health(request: Request, _: str = Depends(require_api_key)):
    """Authenticated health check — RAG and Ollama state."""
    rag_ready = _hrag is not None
    doc_count = len(_hrag._all_ids) if _hrag else 0

    try:
        ollama.list()
        llm_ready = True
    except Exception:
        llm_ready = False

    return {
        "status": "healthy" if (rag_ready and llm_ready) else "degraded",
        "rag_initialized": rag_ready,
        "doc_count": doc_count,
        "ollama_available": llm_ready,
        "model": OLLAMA_MODEL,
        "ts": datetime.now().isoformat(timespec="seconds"),
    }


@app.post("/api/chat")
@limiter.limit("60/minute")
async def chat(
    request: Request,
    body: ChatRequest,
    _: str = Depends(require_api_key),
):
    """Full JSON response — RAG retrieval + Ollama generation."""
    try:
        # Off-topic guard — intercept clearly non-agricultural requests before LLM
        if _OFF_TOPIC_RE.search(body.text):
            content = _OFF_TOPIC_REPLY
            asyncio.create_task(_crm.append_interaction(body.session_id, body.text, content))
            return {
                "role": "assistant",
                "content": content,
                "sources": [],
                "graph_nodes": [],
                "web_searched": False,
                "ts": datetime.now().isoformat(timespec="seconds"),
            }

        # Fetch weather context if location provided (runs in thread — urllib is sync)
        weather_context = ""
        if body.location and body.location.strip():
            try:
                lat, lon, display = await asyncio.to_thread(geocode, body.location)
                wx = await asyncio.to_thread(fetch_weather, lat, lon)
                weather_context = format_weather_context(wx, display)
            except Exception as wx_exc:
                logger.warning("Weather fetch failed for %r: %s", body.location, str(wx_exc)[:80])

        rag = await asyncio.to_thread(get_rag)
        rag_result = await asyncio.to_thread(rag.query, body.text, TOP_K)

        best_distance = rag_result.get("best_distance", 2.0)
        context = rag_result["answer_context"][:2_500]
        rag_low = (best_distance > RELEVANCE_THRESHOLD or not context.strip()) and not weather_context

        # Web search only when user explicitly enabled the toggle
        needs_web = WEB_SEARCH_ENABLED and body.force_web_search

        web_context = ""
        web_sources: List[str] = []
        if needs_web:
            web_results = await asyncio.to_thread(search_web, body.text, WEB_SEARCH_MAX_RESULTS)
            if web_results:
                web_context = format_web_context(web_results)
                web_sources = [r["url"] for r in web_results if r.get("url")]
                logger.info("Web search returned %d results for %r", len(web_results), body.text[:60])

        # Hard stop: RAG is off-topic AND no web results AND no weather
        if rag_low and not web_context and not weather_context:
            content = _NO_INFO
        else:
            prompt = _build_prompt(context, body.text, weather_context, web_context)
            response = await asyncio.to_thread(
                ollama.chat,
                model=OLLAMA_MODEL,
                messages=[{"role": "user", "content": prompt}],
                options=_OLLAMA_OPTIONS,
            )
            content = (
                response.message.content
                if hasattr(response, "message")
                else response.get("message", {}).get("content", "")
            ) or ""
            content = content.strip() or "I could not generate a response. Please try again."

        asyncio.create_task(
            _crm.append_interaction(body.session_id, body.text, content)
        )

        all_sources = rag_result["sources"][:5] + web_sources[:3]
        return {
            "role": "assistant",
            "content": content,
            "sources": all_sources[:5],
            "graph_nodes": rag_result["graph_nodes"][:5],
            "query_time": round(rag_result["query_time"], 3),
            "dense_hits": rag_result.get("dense_hits", 0),
            "sparse_hits": rag_result.get("sparse_hits", 0),
            "web_searched": bool(web_context),
        }

    except Exception as exc:
        logger.error("chat error: %s", str(exc)[:120])
        raise HTTPException(status_code=500, detail="Chat processing failed")


@app.post("/api/chat/stream")
@limiter.limit("60/minute")
async def stream_chat(
    request: Request,
    body: ChatRequest,
    _: str = Depends(require_api_key),
):
    """SSE streaming — metadata event → token events → done event."""

    async def event_gen():
        try:
            # Immediate ack so the frontend adds the streaming bubble before RAG runs
            yield f"data: {json.dumps({'type': 'ack'})}\n\n"
            await asyncio.sleep(0)

            # Off-topic guard — intercept clearly non-agricultural requests
            if _OFF_TOPIC_RE.search(body.text):
                content = _OFF_TOPIC_REPLY
                asyncio.create_task(_crm.append_interaction(body.session_id, body.text, content))
                for token in content.split(" "):
                    yield f"data: {json.dumps({'type': 'token', 'content': token + ' '})}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'sources': [], 'graph_nodes': [], 'web_searched': False})}\n\n"
                return

            # Fetch weather context if location provided
            weather_context = ""
            if body.location and body.location.strip():
                try:
                    lat, lon, display = await asyncio.to_thread(geocode, body.location)
                    wx = await asyncio.to_thread(fetch_weather, lat, lon)
                    weather_context = format_weather_context(wx, display)
                except Exception as wx_exc:
                    logger.warning("Weather fetch failed for %r: %s", body.location, str(wx_exc)[:80])

            rag = await asyncio.to_thread(get_rag)
            rag_result = await asyncio.to_thread(rag.query, body.text, TOP_K)

            best_distance = rag_result.get("best_distance", 2.0)
            context = rag_result["answer_context"][:2_500]
            rag_low = (best_distance > RELEVANCE_THRESHOLD or not context.strip()) and not weather_context

            # Web search only when user explicitly enabled the toggle
            needs_web = WEB_SEARCH_ENABLED and body.force_web_search

            web_context = ""
            web_sources: List[str] = []
            if needs_web:
                web_results = await asyncio.to_thread(search_web, body.text, WEB_SEARCH_MAX_RESULTS)
                if web_results:
                    web_context = format_web_context(web_results)
                    web_sources = [r["url"] for r in web_results if r.get("url")]
                    logger.info("Web search returned %d results for %r", len(web_results), body.text[:60])

            all_sources = rag_result["sources"][:5] + web_sources[:3]
            yield "data: {}\n\n".format(
                json.dumps(
                    {
                        "type": "metadata",
                        "sources": all_sources[:5],
                        "graph_nodes": rag_result["graph_nodes"][:5],
                        "query_time": round(rag_result["query_time"], 3),
                        "dense_hits": rag_result.get("dense_hits", 0),
                        "sparse_hits": rag_result.get("sparse_hits", 0),
                        "web_searched": bool(web_context),
                    }
                )
            )
            await asyncio.sleep(0)

            if rag_low and not web_context and not weather_context:
                yield f"data: {json.dumps({'type': 'token', 'content': _NO_INFO})}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'full_content': _NO_INFO})}\n\n"
                asyncio.create_task(
                    _crm.append_interaction(body.session_id, body.text, _NO_INFO)
                )
                return

            prompt = _build_prompt(context, body.text, weather_context, web_context)

            loop = asyncio.get_running_loop()
            queue: asyncio.Queue = asyncio.Queue()

            def _stream_ollama():
                try:
                    for chunk in ollama.chat(
                        model=OLLAMA_MODEL,
                        messages=[{"role": "user", "content": prompt}],
                        stream=True,
                        options=_OLLAMA_OPTIONS,
                    ):
                        token = (
                            chunk.message.content
                            if hasattr(chunk, "message")
                            else chunk.get("message", {}).get("content", "")
                        ) or ""
                        if token:
                            loop.call_soon_threadsafe(
                                queue.put_nowait, ("token", token)
                            )
                except Exception as exc:
                    loop.call_soon_threadsafe(
                        queue.put_nowait, ("error", str(exc)[:100])
                    )
                finally:
                    loop.call_soon_threadsafe(queue.put_nowait, ("done", None))

            _executor.submit(_stream_ollama)

            full = ""
            while True:
                kind, value = await queue.get()
                if kind == "token":
                    full += value
                    yield f"data: {json.dumps({'type': 'token', 'content': value})}\n\n"
                    await asyncio.sleep(0)  # flush SSE buffer after every token
                elif kind == "error":
                    logger.error("Ollama stream error: %s", value)
                    yield f"data: {json.dumps({'type': 'error', 'message': 'LLM streaming failed'})}\n\n"
                    break
                else:  # done
                    yield f"data: {json.dumps({'type': 'done', 'full_content': full})}\n\n"
                    asyncio.create_task(
                        _crm.append_interaction(body.session_id, body.text, full)
                    )
                    break

        except Exception as exc:
            logger.error("stream_chat error: %s", str(exc)[:120])
            yield f"data: {json.dumps({'type': 'error', 'message': 'Internal server error'})}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Weather
# ---------------------------------------------------------------------------

@app.get("/api/weather")
@limiter.limit("30/minute")
async def get_weather(request: Request, location: str, _: str = Depends(require_api_key)):
    """Fetch current weather + 7-day forecast for a location via Open-Meteo (free, no key)."""
    if not location or not location.strip():
        raise HTTPException(400, "location parameter is required")
    try:
        lat, lon, display = await asyncio.to_thread(geocode, location)
        weather = await asyncio.to_thread(fetch_weather, lat, lon)
        return {
            "location": display,
            "lat": lat,
            "lon": lon,
            **weather,
        }
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        logger.error("weather error: %s", str(exc)[:120])
        raise HTTPException(502, "Weather service unavailable. Try again shortly.")


# ---------------------------------------------------------------------------
# Document upload & indexing
# ---------------------------------------------------------------------------

@app.post("/api/documents/upload")
@limiter.limit("5/minute")
async def upload_documents(
    request: Request,
    files: List[UploadFile] = File(...),
    _: str = Depends(require_api_key),
):
    """
    Accept up to 50 PDF / TXT / MD files, chunk them, embed, and upsert
    into ChromaDB. The in-memory HybridRAG corpus is reloaded so new docs
    are immediately queryable without restarting the server.

    Re-uploading the same file is safe — chunk IDs embed the file's
    SHA-256 hash so ChromaDB performs an in-place update.
    """
    if len(files) > MAX_FILES:
        raise HTTPException(400, f"Maximum {MAX_FILES} files per request")

    indexed: List[dict] = []
    errors:  List[dict] = []
    all_records: List[dict] = []

    for upload in files:
        filename = (upload.filename or "unknown").strip()
        try:
            content = await upload.read()
            records = await asyncio.to_thread(process_file, filename, content)
            all_records.extend(records)
            indexed.append({"file": filename, "chunks": len(records), "status": "ok"})
            logger.info("Queued '%s' — %d chunks", filename, len(records))
        except Exception as exc:
            errors.append({"file": filename, "error": str(exc)[:200]})
            logger.warning("Skipped '%s': %s", filename, str(exc)[:100])

    if not all_records:
        return {
            "indexed":      indexed,
            "errors":       errors,
            "total_chunks": 0,
            "total_docs":   0,
            "reloaded":     False,
            "message":      "No files could be processed. See 'errors' for details.",
        }

    try:
        rag = await asyncio.to_thread(get_rag)
        total_docs = await asyncio.to_thread(rag.add_documents, all_records)
        logger.info(
            "Upload complete — %d file(s), %d chunks, corpus now %d docs.",
            len(indexed), len(all_records), total_docs,
        )
    except Exception as exc:
        logger.error("Upload indexing error: %s", str(exc)[:200])
        raise HTTPException(
            500,
            "Files were valid but embedding/indexing failed. "
            "Check server logs for details.",
        )

    return {
        "indexed":      indexed,
        "errors":       errors,
        "total_chunks": len(all_records),
        "total_docs":   total_docs,
        "reloaded":     True,
        "message": (
            f"Indexed {len(indexed)} file(s) ({len(all_records)} chunks). "
            + (f"{len(errors)} file(s) failed. " if errors else "")
            + "Knowledge base updated."
        ),
    }


@app.get("/api/documents")
@limiter.limit("30/minute")
async def list_documents(request: Request, _: str = Depends(require_api_key)):
    """List all user-uploaded documents currently in the knowledge base."""
    try:
        rag = await asyncio.to_thread(get_rag)
        seen: dict = {}
        for meta in rag._all_metas:
            if meta.get("source") != "user_upload":
                continue
            h = meta["content_hash"]
            if h not in seen:
                seen[h] = {"file": meta["file"], "chunks": 0}
            seen[h]["chunks"] += 1
        docs = list(seen.values())
        return {"documents": docs, "total": len(docs)}
    except Exception as exc:
        logger.error("list documents error: %s", str(exc)[:80])
        raise HTTPException(500, "Failed to retrieve document list")


# ---------------------------------------------------------------------------
# CRM endpoints
# ---------------------------------------------------------------------------

class ProfileUpdateRequest(BaseModel):
    name:         Optional[str] = Field(None, max_length=100)
    farming_type: Optional[str] = Field(None, max_length=100)
    location:     Optional[str] = Field(None, max_length=200)


@app.get("/api/crm/profile/{session_id}")
@limiter.limit("60/minute")
async def crm_get_profile(
    request: Request,
    session_id: str,
    _: str = Depends(require_api_key),
):
    """Return the CRM profile for a session."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", session_id):
        raise HTTPException(400, "Invalid session_id")
    profile = await _crm.get_profile(session_id)
    return profile


@app.post("/api/crm/profile/{session_id}")
@limiter.limit("30/minute")
async def crm_update_profile(
    request: Request,
    session_id: str,
    body: ProfileUpdateRequest,
    _: str = Depends(require_api_key),
):
    """Create or update the CRM profile for a session."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", session_id):
        raise HTTPException(400, "Invalid session_id")
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    profile = await _crm.update_profile(session_id, updates)
    return profile


@app.get("/api/crm/history/{session_id}")
@limiter.limit("60/minute")
async def crm_get_history(
    request: Request,
    session_id: str,
    limit: int = 10,
    _: str = Depends(require_api_key),
):
    """Return recent interaction history for a session."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", session_id):
        raise HTTPException(400, "Invalid session_id")
    limit = max(1, min(limit, 50))
    history = await _crm.get_history(session_id, limit)
    return {"session_id": session_id, "history": history, "count": len(history)}


@app.delete("/api/crm/history/{session_id}")
@limiter.limit("10/minute")
async def crm_clear_history(
    request: Request,
    session_id: str,
    _: str = Depends(require_api_key),
):
    """Clear all interaction history for a session."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", session_id):
        raise HTTPException(400, "Invalid session_id")
    await _crm.clear_history(session_id)
    return {"session_id": session_id, "cleared": True}


@app.get("/api/crm/sessions")
@limiter.limit("10/minute")
async def crm_list_sessions(
    request: Request,
    _: str = Depends(require_api_key),
):
    """List all CRM sessions (admin view)."""
    sessions = await _crm.list_sessions()
    return {"sessions": sessions, "total": len(sessions)}


@app.delete("/api/crm/session/{session_id}")
@limiter.limit("10/minute")
async def crm_delete_session(
    request: Request,
    session_id: str,
    _: str = Depends(require_api_key),
):
    """Hard-delete a session and all its interactions."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", session_id):
        raise HTTPException(400, "Invalid session_id")
    await _crm.delete_session(session_id)
    return {"session_id": session_id, "deleted": True}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.getenv("API_HOST", "127.0.0.1"),
        port=int(os.getenv("API_PORT", "8001")),
    )
