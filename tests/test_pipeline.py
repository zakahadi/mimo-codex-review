"""End-to-end pipeline test using a fake LLM client.

Verifies the four agents wire together correctly and produce a typed
PipelineResult — without making any real LLM calls.
"""

from __future__ import annotations

import json
from typing import Any

from mimo_review import pipeline
from mimo_review.llm import LLMClient
from mimo_review.tracker import Tracker


SAMPLE_DIFF = """diff --git a/src/foo.py b/src/foo.py
index 1234..5678 100644
--- a/src/foo.py
+++ b/src/foo.py
@@ -1,3 +1,7 @@
 def login(user, password):
-    return db.query("SELECT * FROM users WHERE name='" + user + "'")
+    # Vulnerable: still SQL-injection prone
+    q = "SELECT * FROM users WHERE name='%s'" % user
+    return db.query(q)
"""


class FakeLLM(LLMClient):
    """Drop-in replacement for the LLMClient that returns scripted JSON
    responses keyed by agent. No network, no real tokens."""

    def __init__(self, tracker: Tracker) -> None:  # noqa: D401 — same signature shape
        self.tracker = tracker
        self.cfg = type("X", (), {"llm_model": "fake-model"})()
        self.calls: list[tuple[str, list[dict]]] = []

    def chat(
        self,
        agent: str,
        messages: list[dict[str, str]],
        seed: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 1500,
    ) -> dict[str, Any]:
        self.calls.append((agent, messages))
        if agent == "review":
            payload = {
                "overall_band": "risky",
                "overall_score": 35,
                "rationale": "SQL injection still present after the rewrite.",
                "flags": ["sql-injection"],
                "issues": [
                    {
                        "category": "security",
                        "severity": "high",
                        "file": "src/foo.py",
                        "line": 5,
                        "title": "SQL injection via string formatting",
                        "rationale": "User input is interpolated directly.",
                        "suggestion": "Use parameterized queries.",
                    }
                ],
            }
            content = json.dumps(payload)
        else:  # synthesis
            content = (
                "**Verdict** — risky. SQL-injection vulnerability persists.\n\n"
                "**Issues to address**\n- src/foo.py:5 — SQL injection. _Fix:_ parameterize.\n"
            )
        self.tracker.record_call(
            agent=agent, model="fake-model",
            prompt_tokens=100, completion_tokens=200, total_tokens=300,
            duration_ms=10, seed=seed,
        )
        return {
            "content": content,
            "prompt_tokens": 100,
            "completion_tokens": 200,
            "total_tokens": 300,
            "duration_ms": 10,
        }


def test_pipeline_e2e_with_fake_llm(tmp_path):
    tracker = Tracker(tmp_path / "t.sqlite")
    client = FakeLLM(tracker)
    result = pipeline.review_diff_text(
        SAMPLE_DIFF,
        repo="x/y",
        ref="PR#42",
        client=client,
        tracker=tracker,
    )
    assert result.target.files_changed == 1
    assert result.review.overall_band == "risky"
    assert result.review.overall_score == 35
    assert len(result.review.issues) == 1
    assert result.review.issues[0].category == "security"
    assert "SQL" in result.brief.body_markdown
    # both LLM agents called
    assert {c[0] for c in client.calls} == {"review", "synthesis"}
    # tracker accumulated
    totals = tracker.totals()
    assert totals["calls"] == 2
    assert totals["total_tokens"] == 600
    assert totals["runs"] == 1
