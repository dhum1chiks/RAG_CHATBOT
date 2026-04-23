"""
Document processor for user uploads.
Handles text extraction (PDF / TXT / MD) and word-level chunking.
"""

import hashlib
import io
import re
from pathlib import Path
from typing import List, Dict

CHUNK_SIZE     = 512              # words per chunk
CHUNK_OVERLAP  = 50               # word overlap between adjacent chunks
MAX_FILE_BYTES = 30 * 1024 * 1024 # 30 MB per file
MAX_FILES      = 50
ALLOWED_EXTS   = {".pdf", ".txt", ".md"}


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def _extract_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("pypdf is not installed — run: pip install pypdf")

    reader = PdfReader(io.BytesIO(content))
    pages: List[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)

    if not pages:
        raise ValueError("PDF contains no extractable text (may be scanned/image-only)")

    return "\n\n".join(pages)


def extract_text(content: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _extract_pdf(content)
    return content.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    text = re.sub(r"\s{3,}", "\n\n", text).strip()
    words = text.split()
    if not words:
        return []

    chunks: List[str] = []
    start = 0
    while start < len(words):
        end = start + size
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return chunks


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem
    return re.sub(r"[^a-zA-Z0-9_-]", "_", stem)[:40]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_file(filename: str, content: bytes) -> None:
    """Raise ValueError with a human-readable message if the file is not acceptable."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError(
            f"Unsupported type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTS))}"
        )
    if len(content) > MAX_FILE_BYTES:
        mb = len(content) / (1024 * 1024)
        raise ValueError(f"File is {mb:.1f} MB — limit is {MAX_FILE_BYTES // (1024*1024)} MB")


def process_file(filename: str, content: bytes) -> List[Dict]:
    """
    Validate, extract text, chunk, and return ChromaDB-ready records.

    Each record: {"id": str, "text": str, "meta": dict}

    Chunk IDs use the first 12 hex chars of the file's SHA-256 so that
    re-uploading the same file is a no-op (ChromaDB upsert overwrites
    with identical data).
    """
    validate_file(filename, content)

    content_hash = hashlib.sha256(content).hexdigest()[:12]
    stem         = _safe_stem(filename)
    raw_text     = extract_text(content, filename)
    chunks       = chunk_text(raw_text)

    if not chunks:
        raise ValueError("No readable text could be extracted from this file")

    return [
        {
            "id":   f"usr_{content_hash}_{stem}_chunk{i:04d}",
            "text": chunk,
            "meta": {
                "source":       "user_upload",
                "file":         filename,
                "chunk":        i,
                "total_chunks": len(chunks),
                "content_hash": content_hash,
            },
        }
        for i, chunk in enumerate(chunks)
    ]
