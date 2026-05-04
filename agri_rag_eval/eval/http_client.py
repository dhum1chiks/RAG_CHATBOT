from __future__ import annotations

import json
import time
from typing import Iterable
import httpx

from .config import EvalConfig


class APIClient:
    def __init__(self, config: EvalConfig) -> None:
        self._config = config
        self._client = httpx.Client(
            base_url=config.api_base_url,
            timeout=config.request_timeout_s,
            headers={"Authorization": f"Bearer {config.api_key}"},
        )

    def close(self) -> None:
        self._client.close()

    def health(self) -> dict:
        resp = self._client.get("/api/health")
        resp.raise_for_status()
        return resp.json()

    def chat(
        self,
        text: str,
        session_id: str,
        location: str | None = None,
        force_web_search: bool = False,
    ) -> dict:
        payload = {
            "text": text,
            "session_id": session_id,
            "location": location,
            "force_web_search": force_web_search,
        }
        resp = self._client.post("/api/chat", json=payload)
        resp.raise_for_status()
        return resp.json()

    def chat_stream(
        self,
        text: str,
        session_id: str,
        location: str | None = None,
        force_web_search: bool = False,
    ) -> Iterable[dict]:
        payload = {
            "text": text,
            "session_id": session_id,
            "location": location,
            "force_web_search": force_web_search,
        }
        with self._client.stream("POST", "/api/chat/stream", json=payload) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                if not line.startswith("data: "):
                    continue
                raw = line.replace("data: ", "", 1)
                try:
                    yield json.loads(raw)
                except json.JSONDecodeError:
                    continue

    # ------------------------------------------------------------------ #
    # CRM endpoints
    # ------------------------------------------------------------------ #

    def crm_get_profile(self, session_id: str) -> dict:
        resp = self._client.get(f"/api/crm/profile/{session_id}")
        resp.raise_for_status()
        return resp.json()

    def crm_update_profile(self, session_id: str, updates: dict) -> dict:
        resp = self._client.post(f"/api/crm/profile/{session_id}", json=updates)
        resp.raise_for_status()
        return resp.json()

    def crm_get_history(self, session_id: str, limit: int = 10) -> dict:
        resp = self._client.get(
            f"/api/crm/history/{session_id}", params={"limit": limit}
        )
        resp.raise_for_status()
        return resp.json()

    def crm_clear_history(self, session_id: str) -> dict:
        resp = self._client.delete(f"/api/crm/history/{session_id}")
        resp.raise_for_status()
        return resp.json()

    def crm_delete_session(self, session_id: str) -> dict:
        resp = self._client.delete(f"/api/crm/session/{session_id}")
        resp.raise_for_status()
        return resp.json()

    def crm_list_sessions(self) -> dict:
        resp = self._client.get("/api/crm/sessions")
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------ #
    # Other endpoints
    # ------------------------------------------------------------------ #

    def weather(self, location: str) -> dict:
        resp = self._client.get("/api/weather", params={"location": location})
        resp.raise_for_status()
        return resp.json()

    def documents_list(self) -> dict:
        resp = self._client.get("/api/documents")
        resp.raise_for_status()
        return resp.json()


class StreamingTimer:
    def __init__(self) -> None:
        self.start = time.time()
        self.first_token_ts: float | None = None
        self.last_token_ts: float | None = None
        self.token_ts: list[float] = []
        self.done_ts: float | None = None

    def mark_token(self) -> None:
        now = time.time()
        if self.first_token_ts is None:
            self.first_token_ts = now
        self.last_token_ts = now
        self.token_ts.append(now)

    def mark_done(self) -> None:
        self.done_ts = time.time()

    def stats(self) -> dict:
        if self.first_token_ts is None:
            return {"ttft_s": None, "inter_token_s": None, "end_to_end_s": None, "token_count": 0}
        ttft = self.first_token_ts - self.start
        end_to_end = (self.done_ts or self.last_token_ts or self.first_token_ts) - self.start
        inter_token = None
        if len(self.token_ts) >= 2:
            gaps = [b - a for a, b in zip(self.token_ts, self.token_ts[1:])]
            inter_token = sum(gaps) / len(gaps)
        return {
            "ttft_s": ttft,
            "inter_token_s": inter_token,
            "end_to_end_s": end_to_end,
            "token_count": len(self.token_ts),
        }
