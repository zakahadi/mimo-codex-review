"""Tests for typed Pydantic contracts."""

import pytest
from pydantic import ValidationError

from mimo_review.models import (
    ChangedFile,
    PRTarget,
    ReviewAssessment,
    ReviewIssue,
    StaticFinding,
    StaticReport,
)


def test_changed_file_defaults():
    cf = ChangedFile(path="x.py")
    assert cf.language == "unknown"
    assert cf.additions == 0
    assert cf.is_test is False


def test_pr_target_source_literal():
    PRTarget(source="pr")
    PRTarget(source="diff")
    with pytest.raises(ValidationError):
        PRTarget(source="banana")


def test_static_finding_severity_literal():
    StaticFinding(tool="ruff", severity="low", file="x.py", line=1, rule="E501", message="x")
    with pytest.raises(ValidationError):
        StaticFinding(tool="ruff", severity="catastrophic", file="x.py")


def test_static_report_defaults():
    rep = StaticReport()
    assert rep.findings == []
    assert rep.has_security_findings is False


def test_review_assessment_score_bounds():
    ReviewAssessment(overall_band="clean", overall_score=0, rationale="ok")
    ReviewAssessment(overall_band="block", overall_score=100, rationale="ok")
    with pytest.raises(ValidationError):
        ReviewAssessment(overall_band="clean", overall_score=101, rationale="x")


def test_review_issue_categories():
    ReviewIssue(
        category="security", severity="high", file="x.py", line=10,
        title="t", rationale="r", suggestion="s",
    )
    with pytest.raises(ValidationError):
        ReviewIssue(category="vibes", severity="high", title="t", rationale="r")
