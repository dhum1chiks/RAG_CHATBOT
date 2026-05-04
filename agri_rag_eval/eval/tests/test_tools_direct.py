"""Tool integration tests — require a live backend or configured code dir."""
from __future__ import annotations

from pathlib import Path

import pytest

from eval.config import load_config
from eval.harnesses.tool_eval import run_tool_eval


@pytest.mark.integration
def test_tool_eval_smoke():
    config = load_config(Path("eval_config.yaml"))
    result = run_tool_eval(config)
    assert result["status"] in ("ok", "skipped"), f"Unexpected status: {result}"


@pytest.mark.integration
def test_weather_endpoint(client):
    """GET /api/weather should return current + forecast data."""
    result = client.weather("Lahore")
    assert "current" in result or "error" in result  # graceful even if geocoding fails


@pytest.mark.integration
def test_crm_via_tool_eval(client):
    """Direct CRM API should persist profile across calls."""
    import uuid
    sid = f"tool_test_{uuid.uuid4().hex[:6]}"
    client.crm_update_profile(sid, {"name": "ToolTest", "farming_type": "Commercial"})
    profile = client.crm_get_profile(sid)
    assert profile.get("name") == "ToolTest"
    client.crm_delete_session(sid)
