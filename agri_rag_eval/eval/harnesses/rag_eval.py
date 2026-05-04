from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from ..config import EvalConfig
from ..http_client import APIClient
from ..utils import mean


def _load_ground_truth(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text())
    return data.get("queries", [])


def _precision_recall(retrieved: list[str], relevant: list[str]) -> tuple[float, float]:
    if not retrieved:
        return 0.0, 0.0
    rel = set(relevant)
    hit = [r for r in retrieved if r in rel]
    precision = len(hit) / len(retrieved) if retrieved else 0.0
    recall = len(hit) / len(rel) if rel else 0.0
    return precision, recall


def _mrr(retrieved: list[str], relevant: list[str]) -> float:
    rel = set(relevant)
    for idx, doc_id in enumerate(retrieved, start=1):
        if doc_id in rel:
            return 1.0 / idx
    return 0.0


def _inject_backend_venv(agrirag_code_dir: Path) -> None:
    """Add the backend's venv site-packages to sys.path so we can import chromadb etc."""
    import glob
    backend_venv_lib = agrirag_code_dir / "backend" / "venv" / "lib"
    for site_pkgs in glob.glob(str(backend_venv_lib / "python*" / "site-packages")):
        if site_pkgs not in sys.path:
            sys.path.insert(0, site_pkgs)


_rag_singleton = None


def _load_rag_contexts(config: EvalConfig, query: str) -> list[str] | None:
    global _rag_singleton
    if not config.agrirag_code_dir:
        return None
    backend_dir = config.agrirag_code_dir / "backend"
    if not backend_dir.exists():
        return None

    # Inject backend venv so chromadb, sentence-transformers, etc. are importable
    _inject_backend_venv(config.agrirag_code_dir)
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    try:
        if _rag_singleton is None:
            from hybrid_rag_service import HybridRAG  # type: ignore
            _rag_singleton = HybridRAG()
        res = _rag_singleton.query(query, top_k=5)
    except Exception:
        return None

    context = res.get("answer_context", "")
    if not context:
        return []
    return [c.strip() for c in context.split("\n\n---\n\n") if c.strip()]


def run_rag_eval(config: EvalConfig) -> dict[str, Any]:
    dataset_path = config.dataset_dir / "rag_ground_truth.json"
    if not dataset_path.exists():
        return {"status": "skipped", "reason": "rag_ground_truth.json not found"}

    queries = _load_ground_truth(dataset_path)
    client = APIClient(config)

    precisions = []
    recalls = []
    mrrs = []
    ragas_rows = []
    for item in queries:
        query = item["query"]
        relevant = item.get("relevant_chunk_ids", [])

        resp = client.chat(query, session_id=f"rag_{item['id']}")
        retrieved = resp.get("graph_nodes", [])

        p, r = _precision_recall(retrieved, relevant)
        precisions.append(p)
        recalls.append(r)
        mrrs.append(_mrr(retrieved, relevant))

        contexts = _load_rag_contexts(config, query)
        if contexts is not None:
            ragas_rows.append({
                "question": query,
                "answer": resp.get("content", ""),
                "contexts": contexts,
            })

    client.close()

    ragas_result: dict[str, Any] | str = "skipped (contexts not available)"
    if ragas_rows:
        try:
            from datasets import Dataset
            from ragas import evaluate
            from ragas.metrics import faithfulness, context_relevancy

            dataset = Dataset.from_list(ragas_rows)
            scores = evaluate(dataset, metrics=[faithfulness, context_relevancy])
            ragas_result = {
                "faithfulness": round(scores["faithfulness"], 3),
                "context_relevancy": round(scores["context_relevancy"], 3),
            }
        except Exception as exc:
            ragas_result = f"error: {str(exc)[:120]}"

    return {
        "status": "ok",
        "queries": len(queries),
        "precision_at_k": round(mean(precisions) or 0.0, 3),
        "recall_at_k": round(mean(recalls) or 0.0, 3),
        "mrr": round(mean(mrrs) or 0.0, 3),
        "ragas": ragas_result,
        "note": "Set agrirag_code_dir to enable context metrics",
    }
