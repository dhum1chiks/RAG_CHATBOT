"""Performance evaluator: latency and throughput.

Scenarios:
  a) simple   — no RAG, no tool (greeting-style)
  b) rag_only — RAG retrieval required
  c) tool_only — weather tool (location provided)
  d) mixed    — RAG + web search

Metrics per scenario (30 trials each):
  - TTFT (time to first token): mean, median, p90, p99, CI
  - Inter-token latency: mean
  - End-to-end latency: mean, median, p90, p99, CI
  - Token throughput: tokens / second

Throughput (concurrency):
  - Estimated from single-turn token count and end-to-end latency
  - Formula: throughput_tps = token_count / end_to_end_s
"""
from __future__ import annotations

import math
import random
import time
from typing import Any

from ..config import EvalConfig
from ..http_client import APIClient, StreamingTimer
from ..utils import mean, pct


_SCENARIOS = [
    {
        "id": "simple",
        "text": "Hello! Can you briefly introduce yourself?",
        "location": None,
        "force_web": False,
        "description": "No RAG, no tool — baseline greeting",
    },
    {
        "id": "rag_only",
        "text": "How to manage wheat rust using integrated pest management?",
        "location": None,
        "force_web": False,
        "description": "RAG retrieval required, no external tool",
    },
    {
        "id": "tool_only",
        "text": "Give me current weather advice for my farm.",
        "location": "Lahore",
        "force_web": False,
        "description": "Weather tool triggered by location",
    },
    {
        "id": "mixed",
        "text": "Any recent pest outbreaks in Punjab wheat fields and how to treat them?",
        "location": None,
        "force_web": True,
        "description": "RAG + web search combined",
    },
]


def _ci_95(values: list[float]) -> tuple[float, float]:
    """Return (lower, upper) 95% confidence interval for the mean."""
    n = len(values)
    if n < 2:
        m = values[0] if values else 0.0
        return (m, m)
    m = sum(values) / n
    variance = sum((x - m) ** 2 for x in values) / (n - 1)
    stderr = math.sqrt(variance / n)
    margin = 1.96 * stderr
    return (round(m - margin, 4), round(m + margin, 4))


def _run_stream(client: APIClient, scenario: dict, session_id: str) -> dict:
    timer = StreamingTimer()
    try:
        for event in client.chat_stream(
            scenario["text"],
            session_id=session_id,
            location=scenario.get("location"),
            force_web_search=bool(scenario.get("force_web")),
        ):
            if event.get("type") == "token":
                timer.mark_token()
            elif event.get("type") == "done":
                timer.mark_done()
                break
    except Exception:
        pass
    return timer.stats()


def _summarise(entries: list[dict]) -> dict[str, Any]:
    ttft   = [e["ttft_s"]        for e in entries if e.get("ttft_s")        is not None]
    inter  = [e["inter_token_s"] for e in entries if e.get("inter_token_s") is not None]
    e2e    = [e["end_to_end_s"]  for e in entries if e.get("end_to_end_s")  is not None]
    tokens = [e["token_count"]   for e in entries if e.get("token_count",0) > 0]

    ttft_ci  = _ci_95(ttft)  if ttft  else (None, None)
    e2e_ci   = _ci_95(e2e)   if e2e   else (None, None)

    avg_tokens = mean(tokens) or 0.0
    avg_e2e    = mean(e2e)    or 0.0
    throughput_tps = round(avg_tokens / avg_e2e, 3) if avg_e2e > 0 else None

    return {
        "trials": len(entries),
        "valid_trials": len(ttft),
        # TTFT
        "ttft_mean_s":   round(mean(ttft)        or 0.0, 3),
        "ttft_median_s": round(pct(ttft, 50)     or 0.0, 3),
        "ttft_p90_s":    round(pct(ttft, 90)     or 0.0, 3),
        "ttft_p99_s":    round(pct(ttft, 99)     or 0.0, 3),
        "ttft_ci95":     ttft_ci,
        # Inter-token
        "inter_token_mean_s": round(mean(inter) or 0.0, 4),
        # End-to-end
        "e2e_mean_s":   round(mean(e2e)      or 0.0, 3),
        "e2e_median_s": round(pct(e2e, 50)   or 0.0, 3),
        "e2e_p90_s":    round(pct(e2e, 90)   or 0.0, 3),
        "e2e_p99_s":    round(pct(e2e, 99)   or 0.0, 3),
        "e2e_ci95":     e2e_ci,
        # Throughput
        "avg_tokens_per_response": round(avg_tokens, 1),
        "throughput_tokens_per_s": throughput_tps,
    }


def run_latency_eval(config: EvalConfig, trials: int = 30) -> dict[str, Any]:
    client = APIClient(config)
    raw: dict[str, list[dict]] = {s["id"]: [] for s in _SCENARIOS}

    for scenario in _SCENARIOS:
        for i in range(trials):
            sid = f"lat_{scenario['id']}_{i}_{random.randint(1000, 9999)}"
            stats = _run_stream(client, scenario, sid)
            raw[scenario["id"]].append(stats)
            # Small sleep to avoid hammering the local model
            time.sleep(0.1)

    client.close()

    summary = {s["id"]: _summarise(raw[s["id"]]) for s in _SCENARIOS}

    # Threshold compliance check (assignment target: TTFT < 2s, e2e < 10s)
    ttft_threshold = 2.0
    e2e_threshold  = 10.0
    compliance = {}
    for sid, stats in summary.items():
        compliance[sid] = {
            "ttft_within_2s":  stats["ttft_median_s"] < ttft_threshold if stats["ttft_median_s"] else None,
            "e2e_within_10s":  stats["e2e_median_s"]  < e2e_threshold  if stats["e2e_median_s"]  else None,
        }

    return {
        "status": "ok",
        "trials_per_scenario": trials,
        "latency_thresholds": {"ttft_target_s": ttft_threshold, "e2e_target_s": e2e_threshold},
        "scenarios": summary,
        "threshold_compliance": compliance,
        "note": (
            "Throughput (tokens/s) is estimated from single-turn runs. "
            "True concurrency throughput requires the Locust load test."
        ),
    }
