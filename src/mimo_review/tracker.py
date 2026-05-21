"""SQLite token + run tracker.

Records every LLM call (agent, model, prompt/completion tokens, duration)
plus a high-level row for every reviewed PR. Used by `mimo-review stats`
and the daily report renderer to produce auditable usage numbers.
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           REAL    NOT NULL,
    agent        TEXT    NOT NULL,
    model        TEXT    NOT NULL,
    prompt_tokens     INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    total_tokens      INTEGER DEFAULT 0,
    duration_ms       INTEGER DEFAULT 0,
    seed         TEXT,
    note         TEXT
);

CREATE TABLE IF NOT EXISTS runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           REAL    NOT NULL,
    seed         TEXT    NOT NULL,
    repo         TEXT,
    ref          TEXT,
    files        INTEGER DEFAULT 0,
    issues       INTEGER DEFAULT 0,
    band         TEXT,
    score        INTEGER,
    total_tokens INTEGER DEFAULT 0,
    duration_ms  INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_calls_ts ON llm_calls(ts);
CREATE INDEX IF NOT EXISTS idx_runs_ts  ON runs(ts);
"""


class Tracker:
    """Lightweight wrapper around the tracker SQLite DB."""

    def __init__(self, path: str | Path = "data/tracker.sqlite") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # ---- writers --------------------------------------------------------

    def record_call(
        self,
        agent: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        duration_ms: int,
        seed: str = "",
        note: str = "",
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO llm_calls(ts, agent, model, prompt_tokens, completion_tokens,"
                " total_tokens, duration_ms, seed, note) VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    time.time(),
                    agent,
                    model,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    duration_ms,
                    seed,
                    note,
                ),
            )

    def record_run(
        self,
        seed: str,
        repo: str,
        ref: str,
        files: int,
        issues: int,
        band: str,
        score: int,
        total_tokens: int,
        duration_ms: int,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO runs(ts, seed, repo, ref, files, issues, band, score, total_tokens,"
                " duration_ms) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    time.time(),
                    seed,
                    repo,
                    ref,
                    files,
                    issues,
                    band,
                    score,
                    total_tokens,
                    duration_ms,
                ),
            )

    # ---- readers --------------------------------------------------------

    def totals(self) -> dict[str, int]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS calls, COALESCE(SUM(total_tokens),0) AS tokens,"
                " COALESCE(SUM(prompt_tokens),0) AS prompt, COALESCE(SUM(completion_tokens),0) AS completion"
                " FROM llm_calls"
            ).fetchone()
            run_row = conn.execute("SELECT COUNT(*) AS runs FROM runs").fetchone()
            return {
                "calls": int(row["calls"]),
                "total_tokens": int(row["tokens"]),
                "prompt_tokens": int(row["prompt"]),
                "completion_tokens": int(row["completion"]),
                "runs": int(run_row["runs"]),
            }

    def per_agent(self) -> list[dict]:
        with self._conn() as conn:
            cur = conn.execute(
                "SELECT agent, COUNT(*) AS n, COALESCE(SUM(total_tokens),0) AS tokens,"
                " COALESCE(AVG(duration_ms),0) AS avg_ms FROM llm_calls GROUP BY agent ORDER BY tokens DESC"
            )
            return [dict(r) for r in cur.fetchall()]

    def recent_runs(self, limit: int = 20) -> list[dict]:
        with self._conn() as conn:
            cur = conn.execute(
                "SELECT * FROM runs ORDER BY ts DESC LIMIT ?",
                (limit,),
            )
            return [dict(r) for r in cur.fetchall()]
