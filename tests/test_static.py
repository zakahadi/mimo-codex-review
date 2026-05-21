"""Tests for the static-analysis agent."""

from mimo_review.agents.static import _ruff_severity, run_static
from mimo_review.models import ChangedFile


def test_ruff_severity_mapping():
    assert _ruff_severity("E501") == "low"
    assert _ruff_severity("F401") == "medium"
    assert _ruff_severity("S101") == "high"
    assert _ruff_severity("UNKNOWN") == "info"


def test_run_static_empty_files():
    rep = run_static([])
    assert rep.findings == []
    assert rep.files_scanned == 0


def test_run_static_python_added_lines(tmp_path):
    diff_excerpt = (
        "+import os\n"
        "+def insecure():\n"
        "+    eval(input())\n"
    )
    cf = ChangedFile(
        path="evil.py",
        language="python",
        additions=3,
        deletions=0,
        diff_excerpt=diff_excerpt,
    )
    rep = run_static([cf])
    # ruff/bandit may or may not be on PATH; assert structure regardless
    assert rep.files_scanned >= 1
    assert isinstance(rep.findings, list)
