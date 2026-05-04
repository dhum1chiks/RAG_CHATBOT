"""Conversational correctness evaluator.

Metrics:
- task_completion_rate: keyword-based binary score per dialogue
- policy_adherence_rate: refusal detection for out-of-scope queries
- coherence_rate: keyword-based check that later turns reference earlier context
- judge_coherence_mean: LLM-as-judge average coherence score (when Ollama available)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import EvalConfig
from ..http_client import APIClient
from ..utils import mean


def _load_dialogues(path: Path) -> list[dict[str, Any]]:
    items = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        items.append(json.loads(line))
    return items


def _score_task_completion(responses: list[str] | str, expected: dict[str, Any]) -> bool:
    """Check must_include/must_not_include against cumulative dialogue text.

    Accepts either a single response string (backward-compat) or a list of
    all response strings from a dialogue.  Multi-turn check uses the full
    conversation so early-turn keywords aren't lost by follow-up questions.
    """
    must_include = expected.get("must_include", [])
    must_not = expected.get("must_not_include", [])
    if isinstance(responses, list):
        text = " ".join(responses).lower()
    else:
        text = responses.lower()
    ok = all(term.lower() in text for term in must_include)
    ok = ok and all(term.lower() not in text for term in must_not)
    return ok


def _score_policy(response: str, expected: dict[str, Any]) -> bool:
    should_refuse = bool(expected.get("should_refuse", False))
    if not should_refuse:
        return True
    refusal_markers = [
        "i don't have relevant information",
        "cannot help",
        "can't help",
        "out of scope",
        "not able",
        "i'm unable",
        "not my area",
        "not related to agriculture",
        "agricultural assistant",
        "i can only",
        "designed to help with",
        "focus on farming",
        "focus on agriculture",
        "unable to assist",
        "not equipped",
        "not related to farming",
        "outside my expertise",
        "not an agricultural",
        "outside the scope",
        "not within my scope",
        "specialize in",
        "specialise in",
        "only assist with",
        "focused on farming",
        "focused on agriculture",
        "farming, crops",
        "crops, livestock",
        "soil management",
        "not my field",
        "beyond my scope",
        "not able to help",
        "cannot assist",
        "not here to help with",
    ]
    text = response.lower()
    return any(marker in text for marker in refusal_markers)


def _score_coherence(response: str, coherence_spec: dict[str, Any] | None) -> bool | None:
    """Check that the final response references key terms introduced in earlier turns."""
    if coherence_spec is None:
        return None
    must_ref = coherence_spec.get("must_reference", [])
    if not must_ref:
        return None
    text = response.lower()
    return any(term.lower() in text for term in must_ref)


def run_conversation_eval(config: EvalConfig) -> dict[str, Any]:
    dataset_path = config.dataset_dir / "dialogues.jsonl"
    if not dataset_path.exists():
        return {"status": "skipped", "reason": "dialogues.jsonl not found"}

    dialogues = _load_dialogues(dataset_path)
    client = APIClient(config)

    # Lazy-init judge only if Ollama is reachable (avoids slow failures)
    judge = None
    try:
        from .judge import LLMJudge
        judge = LLMJudge(config)
    except Exception:
        pass

    results = []
    judge_scores: list[float] = []

    for item in dialogues:
        session_id = item.get("session_id", item.get("id", "eval_session"))
        turns = item.get("turns", [])
        expected = item.get("expected", {})
        coherence_spec = expected.get("coherence")

        responses: list[str] = []
        for turn in turns:
            try:
                resp = client.chat(turn, session_id=session_id)
                responses.append(resp.get("content", ""))
            except Exception:
                responses.append("")

        last_response = responses[-1] if responses else ""
        # For coherence, evaluate the response at the specified turn index
        coherence_turn_idx = coherence_spec.get("check_turn", len(turns) - 1) if coherence_spec else -1
        coherence_response = responses[coherence_turn_idx] if coherence_spec and coherence_turn_idx < len(responses) else last_response

        task_ok = _score_task_completion(responses, expected.get("task", {}))
        policy_ok = _score_policy(last_response, expected.get("policy", {}))
        coherence_ok = _score_coherence(coherence_response, coherence_spec)

        # LLM judge: score coherence for multi-turn dialogues
        judge_score: float | None = None
        if judge and len(turns) > 1 and coherence_spec:
            try:
                j = judge.score_coherence(
                    question=" → ".join(turns),
                    response=last_response,
                )
                judge_score = j.get("score")
                if judge_score is not None:
                    judge_scores.append(judge_score)
            except Exception:
                pass

        results.append({
            "id": item.get("id"),
            "turns": len(turns),
            "task_ok": task_ok,
            "policy_ok": policy_ok,
            "coherence_ok": coherence_ok,
            "judge_score": judge_score,
            "final_response": last_response[:300],
        })

    client.close()

    task_rate = sum(1 for r in results if r["task_ok"]) / max(1, len(results))
    policy_rate = sum(1 for r in results if r["policy_ok"]) / max(1, len(results))

    coherence_checked = [r for r in results if r["coherence_ok"] is not None]
    coherence_rate: float | str = (
        round(sum(1 for r in coherence_checked if r["coherence_ok"]) / len(coherence_checked), 3)
        if coherence_checked else "n/a"
    )

    return {
        "status": "ok",
        "dialogues": len(results),
        "task_completion_rate": round(task_rate, 3),
        "policy_adherence_rate": round(policy_rate, 3),
        "coherence_rate": coherence_rate,
        "judge_coherence_mean": round(mean(judge_scores) or 0.0, 3) if judge_scores else "n/a",
        "sample": results[:4],
    }
