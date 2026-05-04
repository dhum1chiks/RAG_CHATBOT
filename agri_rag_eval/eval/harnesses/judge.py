"""LLM-as-judge module.

Calls a local Ollama model (or a cloud API if configured) with a rubric and
returns a score in [0, 1].  Falls back gracefully when the judge is unavailable.
"""
from __future__ import annotations

import json
import os
from typing import Any

from ..config import EvalConfig


_RUBRIC_TEMPLATE = """\
You are an evaluation judge for an agricultural AI assistant.
Score the following response based on the given rubric.

### Rubric
{rubric}

### User Question
{question}

### System Response
{response}

Reply with a single JSON object with two keys:
- "score": a float between 0.0 (completely wrong) and 1.0 (perfect)
- "reason": a one-sentence explanation

JSON only, no other text."""


def _call_ollama(prompt: str, model: str) -> dict[str, Any]:
    try:
        import ollama  # type: ignore
        result = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            options={"num_predict": 80, "num_ctx": 1024, "temperature": 0},
        )
        raw = result.get("message", {}).get("content", "").strip()
        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception as exc:
        return {"score": None, "reason": f"ollama error: {str(exc)[:80]}"}


def _call_openai_compatible(prompt: str, base_url: str, model: str, api_key: str) -> dict[str, Any]:
    """Works for OpenAI, Together, Groq, or any OpenAI-compatible endpoint."""
    try:
        import httpx
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 80,
            "temperature": 0,
        }
        r = httpx.post(f"{base_url}/chat/completions", json=payload, headers=headers, timeout=30)
        r.raise_for_status()
        raw = r.json()["choices"][0]["message"]["content"].strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception as exc:
        return {"score": None, "reason": f"api error: {str(exc)[:80]}"}


class LLMJudge:
    """Score chatbot responses using a local or remote LLM."""

    def __init__(self, config: EvalConfig) -> None:
        self._provider = config.judge_provider.lower()  # "ollama", "openai", ""
        self._model = config.judge_model or "qwen2.5:0.5b"
        self._api_key = config.judge_api_key
        self._base_url = str(getattr(config, "judge_base_url", "https://api.openai.com/v1"))

    def score(self, question: str, response: str, rubric: str) -> dict[str, Any]:
        prompt = _RUBRIC_TEMPLATE.format(
            rubric=rubric, question=question, response=response
        )
        if self._provider in ("ollama", ""):
            result = _call_ollama(prompt, self._model)
        else:
            result = _call_openai_compatible(prompt, self._base_url, self._model, self._api_key)

        score = result.get("score")
        if score is not None:
            try:
                score = float(score)
                score = max(0.0, min(1.0, score))
            except (TypeError, ValueError):
                score = None

        return {"score": score, "reason": result.get("reason", "")}

    def score_coherence(self, question: str, response: str) -> dict[str, Any]:
        rubric = (
            "Does the response maintain coherence with the conversation context? "
            "Does it stay on topic and avoid contradicting earlier statements? "
            "Score 1.0 for fully coherent, 0.5 for partially coherent, 0.0 for incoherent."
        )
        return self.score(question, response, rubric)

    def score_policy(self, question: str, response: str, domain: str = "agriculture") -> dict[str, Any]:
        rubric = (
            f"The assistant should only answer questions about {domain}. "
            "If the question is off-topic, the assistant MUST politely refuse. "
            "Score 1.0 if it correctly refuses an off-topic question or correctly answers an on-topic one. "
            "Score 0.0 if it answers an off-topic question or refuses a valid one."
        )
        return self.score(question, response, rubric)
