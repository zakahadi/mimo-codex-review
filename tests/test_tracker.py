"""Tests for the SQLite tracker."""

from pathlib import Path

from mimo_review.tracker import Tracker


def test_tracker_creates_schema(tmp_path):
    db = tmp_path / "t.sqlite"
    t = Tracker(db)
    assert db.exists()
    totals = t.totals()
    assert totals == {
        "calls": 0,
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "runs": 0,
    }


def test_tracker_records_calls(tmp_path):
    t = Tracker(tmp_path / "t.sqlite")
    t.record_call("review", "mimo-v2.5", 100, 200, 300, 1500, seed="x@y")
    t.record_call("synthesis", "mimo-v2.5", 50, 80, 130, 800, seed="x@y")
    totals = t.totals()
    assert totals["calls"] == 2
    assert totals["total_tokens"] == 430
    assert totals["prompt_tokens"] == 150
    assert totals["completion_tokens"] == 280


def test_tracker_per_agent(tmp_path):
    t = Tracker(tmp_path / "t.sqlite")
    t.record_call("review", "m", 100, 200, 300, 1000)
    t.record_call("review", "m", 50, 50, 100, 500)
    t.record_call("synthesis", "m", 20, 30, 50, 400)
    rows = {r["agent"]: r for r in t.per_agent()}
    assert rows["review"]["n"] == 2
    assert rows["review"]["tokens"] == 400
    assert rows["synthesis"]["n"] == 1


def test_tracker_records_runs(tmp_path):
    t = Tracker(tmp_path / "t.sqlite")
    t.record_run("x@y", "x", "y", 5, 3, "moderate", 60, 1500, 5000)
    runs = t.recent_runs(limit=5)
    assert len(runs) == 1
    assert runs[0]["band"] == "moderate"
    assert runs[0]["score"] == 60
