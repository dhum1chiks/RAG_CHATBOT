"""
DuckDuckGo web search fallback — no API key required, completely free.
Used when RAG retrieval returns low-confidence results so queries aren't
silently dropped when the knowledge base lacks coverage.
"""
from typing import List, Dict


def search_web(query: str, max_results: int = 5) -> List[Dict]:
    """
    Returns up to max_results results as list of {title, url, body}.
    Returns an empty list on any error (network failure, rate-limit, etc.)
    so callers never need to handle exceptions.
    """
    try:
        from ddgs import DDGS
        results: List[Dict] = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                body = (r.get("body") or "").strip()
                results.append({
                    "title": (r.get("title") or "").strip(),
                    "url":   (r.get("href")  or "").strip(),
                    "body":  body[:400],
                })
        return results
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Web search failed: %s", exc)
        return []


def format_web_context(results: List[Dict]) -> str:
    """Compact string for injection into the LLM prompt."""
    if not results:
        return ""
    lines: List[str] = []
    for i, r in enumerate(results, 1):
        lines.append(f"{i}. {r['title']}")
        if r["body"]:
            lines.append(f"   {r['body']}")
    return "\n".join(lines)
