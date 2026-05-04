"""CRM integration smoke test — requires a live backend."""
from __future__ import annotations

from pathlib import Path

import pytest

from eval.config import load_config
from eval.harnesses.crm_eval import run_crm_eval


@pytest.mark.integration
def test_crm_eval_smoke():
    config = load_config(Path("eval_config.yaml"))
    result = run_crm_eval(config)
    assert result["status"] == "ok", f"CRM eval failed: {result.get('reason')}"


@pytest.mark.integration
def test_crm_profile_crud(client):
    import uuid
    sid = f"pytest_{uuid.uuid4().hex[:8]}"

    client.crm_update_profile(sid, {"name": "Pytest User", "farming_type": "Organic"})
    profile = client.crm_get_profile(sid)
    assert profile["name"] == "Pytest User"
    assert profile["farming_type"] == "Organic"

    client.crm_update_profile(sid, {"name": "Updated"})
    assert client.crm_get_profile(sid)["name"] == "Updated"

    client.crm_clear_history(sid)
    hist = client.crm_get_history(sid, limit=5)
    assert hist.get("count", 0) == 0

    client.crm_delete_session(sid)
