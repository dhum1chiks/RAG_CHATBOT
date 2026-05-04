"""Locust load test for AgriRAG API.

Simulates realistic concurrent users with varied task mixes:
- RAG-heavy queries (60%)
- Weather queries (20%)
- Web-search queries (20%)

Each simulated user maintains a unique session_id so CRM history
accumulates per user (mirroring real usage).

Run:
    locust -f eval/load/locustfile.py \
           --host http://localhost:8001 \
           --users 10 --spawn-rate 2 \
           --run-time 60s --headless

Interpret results:
- "Maximum sustainable concurrency": highest user count where
  p50 TTFT < 2s and p50 e2e < 10s (Locust's response_time is e2e).
- "Breakpoint": concurrency where failures first appear or p99 spikes.
- Throughput: "Requests/s" column in Locust's summary.
"""
from __future__ import annotations

import random
import uuid

from locust import HttpUser, between, task


_RAG_QUERIES = [
    "How to manage wheat rust disease?",
    "What are the best cover crops for soil health?",
    "Explain integrated pest management for tomatoes.",
    "What fertilizer NPK ratio suits corn in alkaline soil?",
    "How do I reduce nitrogen leaching in rice paddies?",
    "What is the ideal soil pH for wheat cultivation?",
    "How does crop rotation improve yield sustainability?",
    "Describe drip irrigation benefits for water-scarce farms.",
    "What causes yellowing leaves in rice plants?",
    "How to control locusts organically?",
]

_WEATHER_LOCATIONS = ["Lahore", "Islamabad", "Faisalabad", "Karachi", "Multan"]

_WEB_QUERIES = [
    "Latest wheat prices in Pakistan today.",
    "Current fertilizer import rates 2025.",
    "Recent pest outbreak news Punjab.",
    "New government agricultural subsidies this month.",
    "Current maize market rate Lahore.",
]


class AgriRagUser(HttpUser):
    """Simulated farmer user with a persistent session."""

    wait_time = between(1, 4)

    def on_start(self) -> None:
        self.session_id = f"load_{uuid.uuid4().hex[:10]}"
        self._auth = {"Authorization": "Bearer test-key"}

    @task(6)
    def rag_query(self) -> None:
        """RAG-only query — most common user action."""
        payload = {
            "text": random.choice(_RAG_QUERIES),
            "session_id": self.session_id,
            "force_web_search": False,
        }
        with self.client.post(
            "/api/chat", json=payload, headers=self._auth,
            name="/api/chat [rag]", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
            else:
                resp.success()

    @task(2)
    def weather_query(self) -> None:
        """Weather tool query."""
        loc = random.choice(_WEATHER_LOCATIONS)
        payload = {
            "text": f"Give me weather advice for my farm in {loc}.",
            "session_id": self.session_id,
            "location": loc,
            "force_web_search": False,
        }
        with self.client.post(
            "/api/chat", json=payload, headers=self._auth,
            name="/api/chat [weather]", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
            else:
                resp.success()

    @task(2)
    def web_search_query(self) -> None:
        """Web-search query for real-time data."""
        payload = {
            "text": random.choice(_WEB_QUERIES),
            "session_id": self.session_id,
            "force_web_search": True,
        }
        with self.client.post(
            "/api/chat", json=payload, headers=self._auth,
            name="/api/chat [web]", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
            else:
                resp.success()

    @task(1)
    def crm_profile_read(self) -> None:
        """Read own CRM profile — lightweight operation."""
        with self.client.get(
            f"/api/crm/profile/{self.session_id}", headers=self._auth,
            name="/api/crm/profile [read]", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
            else:
                resp.success()

    @task(1)
    def health_check(self) -> None:
        """Backend health check — should always be fast."""
        with self.client.get(
            "/api/health", headers=self._auth,
            name="/api/health", catch_response=True
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
            else:
                resp.success()
