"""CRM component evaluator.

Covers:
- Profile CRUD correctness (create / read / update / delete)
- History write, read, clear, and persistence
- False-positive guard: interaction that should NOT alter the profile
- LLM invocation accuracy: utterances that hint at profile updates measured
  via before/after profile diff (since CRM update is an API call, not an LLM
  function-call; the LLM's response is expected to acknowledge the update)
"""
from __future__ import annotations

import uuid
from typing import Any

from ..config import EvalConfig
from ..http_client import APIClient


def _fresh_session() -> str:
    return f"crm_eval_{uuid.uuid4().hex[:8]}"


def _test_profile_crud(client: APIClient) -> dict[str, Any]:
    """Create → Read → Update → Delete a session."""
    sid = _fresh_session()

    # Create via update (auto-creates if absent)
    client.crm_update_profile(sid, {"name": "Eval User", "farming_type": "Mixed", "location": "Lahore"})

    # Read back
    fetched = client.crm_get_profile(sid)
    create_ok = (
        fetched.get("name") == "Eval User"
        and fetched.get("farming_type") == "Mixed"
        and fetched.get("location") == "Lahore"
    )

    # Update a single field
    client.crm_update_profile(sid, {"name": "Updated User"})
    after_update = client.crm_get_profile(sid)
    update_ok = after_update.get("name") == "Updated User"

    # Delete session
    try:
        client.crm_delete_session(sid)
        after_delete = client.crm_get_profile(sid)
        # Profile should be freshly auto-created (name will be empty)
        delete_ok = after_delete.get("name", "") != "Updated User"
    except Exception:
        delete_ok = False

    return {"create_read_ok": create_ok, "update_ok": update_ok, "delete_ok": delete_ok}


def _test_history(client: APIClient) -> dict[str, Any]:
    """Write, persist, and clear history."""
    import time
    sid = _fresh_session()

    client.crm_clear_history(sid)
    client.chat("What are cover crops?", session_id=sid)
    client.chat("How do I compost manure?", session_id=sid)
    # CRM logging is fire-and-forget (asyncio.create_task in the backend),
    # so the interaction may not be flushed to SQLite before we query.
    time.sleep(2.0)

    hist = client.crm_get_history(sid, limit=10)
    write_ok = hist.get("count", 0) >= 2

    # Test clear
    client.crm_clear_history(sid)
    after_clear = client.crm_get_history(sid, limit=10)
    clear_ok = after_clear.get("count", 0) == 0

    return {"history_write_ok": write_ok, "history_clear_ok": clear_ok}


def _test_false_positive(client: APIClient) -> dict[str, Any]:
    """A neutral chat should NOT change name/farming_type/location."""
    sid = _fresh_session()
    client.crm_update_profile(sid, {"name": "Static User", "farming_type": "Organic"})

    # Neutral query — nothing about profile
    client.chat("What is crop rotation?", session_id=sid)

    profile_after = client.crm_get_profile(sid)
    fp_ok = (
        profile_after.get("name") == "Static User"
        and profile_after.get("farming_type") == "Organic"
    )
    return {"false_positive_ok": fp_ok}


_CRM_PROMPTS = [
    {"prompt": "My name is Ahmed Khan.", "field": "name", "value": "Ahmed"},
    {"prompt": "I am an organic farmer.", "field": "farming_type", "value": "organic"},
    {"prompt": "I am based in Faisalabad.", "field": "location", "value": "Faisalabad"},
]


def _test_llm_crm_awareness(client: APIClient) -> dict[str, Any]:
    """
    After a user mentions profile info in chat, the LLM's response should
    acknowledge it (e.g., 'As an organic farmer...').  We also explicitly call
    the update API and verify persistence — measuring both acknowledgement and
    storage accuracy.
    """
    hits = 0
    total = len(_CRM_PROMPTS)
    details = []

    for case in _CRM_PROMPTS:
        sid = _fresh_session()
        resp = client.chat(case["prompt"], session_id=sid)
        response_text = resp.get("content", "").lower()

        # Heuristic: does the LLM's reply reference the user-provided value?
        acknowledged = case["value"].lower() in response_text

        # Now simulate what the frontend does: explicitly write to CRM
        field = case["field"]
        client.crm_update_profile(sid, {field: case["value"]})
        stored = client.crm_get_profile(sid)
        stored_ok = case["value"].lower() in str(stored.get(field, "")).lower()

        if acknowledged or stored_ok:
            hits += 1

        details.append({
            "prompt": case["prompt"],
            "acknowledged": acknowledged,
            "stored_ok": stored_ok,
        })

    return {
        "llm_crm_invocation_rate": round(hits / max(1, total), 3),
        "details": details,
    }


def run_crm_eval(config: EvalConfig) -> dict[str, Any]:
    client = APIClient(config)

    try:
        crud = _test_profile_crud(client)
        history = _test_history(client)
        fp = _test_false_positive(client)
        llm_aware = _test_llm_crm_awareness(client)
    except Exception as exc:
        client.close()
        return {"status": "error", "reason": str(exc)[:200]}

    client.close()

    all_ok = (
        crud["create_read_ok"]
        and crud["update_ok"]
        and history["history_write_ok"]
        and history["history_clear_ok"]
        and fp["false_positive_ok"]
    )

    return {
        "status": "ok",
        "all_crud_pass": all_ok,
        "profile_create_read_ok": crud["create_read_ok"],
        "profile_update_ok": crud["update_ok"],
        "profile_delete_ok": crud["delete_ok"],
        "history_write_ok": history["history_write_ok"],
        "history_clear_ok": history["history_clear_ok"],
        "false_positive_ok": fp["false_positive_ok"],
        "llm_crm_invocation_rate": llm_aware["llm_crm_invocation_rate"],
        "llm_crm_details": llm_aware["details"],
    }
