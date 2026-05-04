"""
CRM Service — SQLite-backed storage for user profiles, preferences, and
interaction history per session.

Database path is configured via the CRM_DB env var (default: crm.db).
Schema is auto-migrated on first use — safe to run against an existing db.
"""
import json
import logging
import re
from datetime import datetime

import aiosqlite

logger = logging.getLogger(__name__)

# ── Topic detection ────────────────────────────────────────────────────────────

_TOPIC_PATTERNS: dict[str, re.Pattern] = {
    "soil":           re.compile(r"\b(soil|compost|humus|topsoil|fertilizer|nutrient|pH|organic matter)\b", re.I),
    "irrigation":     re.compile(r"\b(irrigat|drip|sprinkler|flood|moisture|drought|watering|water management)\b", re.I),
    "pest control":   re.compile(r"\b(pest|insect|disease|fungus|fungicide|herbicide|weed|spray|pesticide|pathogen)\b", re.I),
    "crops":          re.compile(r"\b(crop|seed|harvest|yield|plant|grain|wheat|rice|maize|corn|cotton|soybean)\b", re.I),
    "weather":        re.compile(r"\b(weather|rain|temperature|climate|frost|humidity|forecast|monsoon)\b", re.I),
    "organic farming":re.compile(r"\b(organic|natural|sustainable|biofertilizer|vermicompost|permaculture)\b", re.I),
    "livestock":      re.compile(r"\b(livestock|cattle|poultry|animal|goat|sheep|dairy|farm animal|aquaculture)\b", re.I),
    "ecology":        re.compile(r"\b(ecology|ecosystem|biodiversity|environment|conservation|habitat)\b", re.I),
}

FARMING_TYPES = ["Organic", "Conventional", "Mixed", "Subsistence", "Commercial", "Hydroponic"]


def _extract_topics(text: str) -> list[str]:
    return [topic for topic, pat in _TOPIC_PATTERNS.items() if pat.search(text)]


# ── Schema ─────────────────────────────────────────────────────────────────────

_DDL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS sessions (
    session_id       TEXT PRIMARY KEY,
    name             TEXT NOT NULL DEFAULT '',
    farming_type     TEXT NOT NULL DEFAULT '',
    location         TEXT NOT NULL DEFAULT '',
    preferred_topics TEXT NOT NULL DEFAULT '[]',
    created_at       TEXT NOT NULL,
    last_seen        TEXT NOT NULL,
    total_queries    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS interactions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id       TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    ts               TEXT NOT NULL,
    query            TEXT NOT NULL,
    response_preview TEXT NOT NULL DEFAULT '',
    topics           TEXT NOT NULL DEFAULT '[]',
    q_len            INTEGER NOT NULL DEFAULT 0,
    r_len            INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_interactions_session_ts
    ON interactions (session_id, ts);
"""

# Keep at most this many interactions per session
_MAX_HISTORY = 50


def _row_to_profile(row: aiosqlite.Row | None) -> dict:
    if row is None:
        return {}
    return {
        "session_id":       row["session_id"],
        "name":             row["name"],
        "farming_type":     row["farming_type"],
        "location":         row["location"],
        "preferred_topics": json.loads(row["preferred_topics"]),
        "created_at":       row["created_at"],
        "last_seen":        row["last_seen"],
        "total_queries":    row["total_queries"],
    }


class CRMService:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._ready = False

    # ── Internal helpers ───────────────────────────────────────────────────────

    async def _ensure_schema(self) -> None:
        if self._ready:
            return
        async with aiosqlite.connect(self._db_path) as db:
            await db.executescript(_DDL)
            await db.commit()
        self._ready = True
        logger.info("CRM database ready at %s", self._db_path)

    async def _ensure_session(self, db: aiosqlite.Connection, session_id: str) -> None:
        """Insert a default session row if it doesn't already exist."""
        now = datetime.now().isoformat(timespec="seconds")
        await db.execute(
            """
            INSERT INTO sessions (session_id, created_at, last_seen)
            VALUES (?, ?, ?)
            ON CONFLICT(session_id) DO NOTHING
            """,
            (session_id, now, now),
        )

    async def _recompute_preferred_topics(
        self, db: aiosqlite.Connection, session_id: str
    ) -> list[str]:
        counts: dict[str, int] = {}
        async with db.execute(
            "SELECT topics FROM interactions WHERE session_id = ?", (session_id,)
        ) as cur:
            async for row in cur:
                for t in json.loads(row[0]):
                    counts[t] = counts.get(t, 0) + 1
        return sorted(counts, key=lambda k: -counts[k])[:5]

    # ── Public API ─────────────────────────────────────────────────────────────

    async def append_interaction(
        self, session_id: str, query: str, response: str
    ) -> None:
        await self._ensure_schema()
        now = datetime.now().isoformat(timespec="seconds")
        topics = _extract_topics(query)

        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            await self._ensure_session(db, session_id)

            await db.execute(
                """
                INSERT INTO interactions
                    (session_id, ts, query, response_preview, topics, q_len, r_len)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    now,
                    query[:500],
                    response[:200],
                    json.dumps(topics),
                    len(query),
                    len(response),
                ),
            )

            # Trim to last _MAX_HISTORY rows per session
            await db.execute(
                """
                DELETE FROM interactions
                WHERE session_id = ?
                  AND id NOT IN (
                      SELECT id FROM interactions
                      WHERE session_id = ?
                      ORDER BY id DESC
                      LIMIT ?
                  )
                """,
                (session_id, session_id, _MAX_HISTORY),
            )

            preferred = await self._recompute_preferred_topics(db, session_id)
            await db.execute(
                """
                UPDATE sessions
                SET last_seen        = ?,
                    total_queries    = total_queries + 1,
                    preferred_topics = ?
                WHERE session_id = ?
                """,
                (now, json.dumps(preferred), session_id),
            )
            await db.commit()

    async def get_profile(self, session_id: str) -> dict:
        await self._ensure_schema()
        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            await self._ensure_session(db, session_id)
            await db.commit()
            async with db.execute(
                "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
            ) as cur:
                row = await cur.fetchone()
        return _row_to_profile(row)

    async def update_profile(self, session_id: str, updates: dict) -> dict:
        await self._ensure_schema()
        allowed = {"name", "farming_type", "location"}
        safe = {
            k: v[:100].strip()
            for k, v in updates.items()
            if k in allowed and isinstance(v, str)
        }
        if not safe:
            return await self.get_profile(session_id)

        set_clause = ", ".join(f"{k} = ?" for k in safe)
        values = list(safe.values()) + [session_id]

        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            await self._ensure_session(db, session_id)
            await db.execute(
                f"UPDATE sessions SET {set_clause} WHERE session_id = ?", values
            )
            await db.commit()
            async with db.execute(
                "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
            ) as cur:
                row = await cur.fetchone()
        return _row_to_profile(row)

    async def get_history(self, session_id: str, limit: int = 10) -> list[dict]:
        await self._ensure_schema()
        async with aiosqlite.connect(self._db_path) as db:
            async with db.execute(
                """
                SELECT ts, query, response_preview, topics, q_len, r_len
                FROM interactions
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ) as cur:
                rows = await cur.fetchall()
        # Return oldest-first (matching prior JSON service ordering)
        result = []
        for row in reversed(rows):
            result.append({
                "ts":               row[0],
                "query":            row[1],
                "response_preview": row[2],
                "topics":           json.loads(row[3]),
                "q_len":            row[4],
                "r_len":            row[5],
            })
        return result

    async def clear_history(self, session_id: str) -> None:
        await self._ensure_schema()
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                "DELETE FROM interactions WHERE session_id = ?", (session_id,)
            )
            await db.execute(
                """
                UPDATE sessions
                SET total_queries = 0, preferred_topics = '[]'
                WHERE session_id = ?
                """,
                (session_id,),
            )
            await db.commit()

    async def list_sessions(self) -> list[dict]:
        """Return a summary of all sessions — admin view."""
        await self._ensure_schema()
        async with aiosqlite.connect(self._db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT session_id, name, farming_type, location,
                       total_queries, created_at, last_seen
                FROM sessions
                ORDER BY last_seen DESC
                """
            ) as cur:
                rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def delete_session(self, session_id: str) -> None:
        """Hard-delete a session and all its interactions."""
        await self._ensure_schema()
        async with aiosqlite.connect(self._db_path) as db:
            await db.execute(
                "DELETE FROM sessions WHERE session_id = ?", (session_id,)
            )
            await db.commit()
