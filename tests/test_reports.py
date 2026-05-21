"""Tests for the report renderer."""

from mimo_review.reports import render_daily
from mimo_review.tracker import Tracker


def test_render_daily_empty(tmp_path):
    t = Tracker(tmp_path / "t.sqlite")
    body = render_daily(t)
    assert "daily report" in body
    assert "LLM calls: **0**" in body
    assert "Total tokens: **0**" in body


def test_render_daily_with_data(tmp_path):
    t = Tracker(tmp_path / "t.sqlite")
    t.record_call("review", "m", 50, 100, 150, 1000)
    t.record_call("synthesis", "m", 30, 50, 80, 700)
    t.record_run("x@y", "x", "y", 5, 3, "moderate", 60, 230, 1500)
    body = render_daily(t)
    assert "**2**" in body  # llm calls
    assert "230" in body  # tokens
    assert "moderate" in body
    assert "x" in body  # repo
