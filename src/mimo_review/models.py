"""Pydantic typed contracts that flow between agents.

Deterministic agents (Scout, Static) populate the snapshot with verified
facts pulled from git + linters. LLM agents (Review, Synthesis) reason over
those typed facts — they never see the raw diff or tool output, so the
model is constrained to reason, not invent.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# ---------- Scout ----------------------------------------------------------


class ChangedFile(BaseModel):
    """Per-file summary produced by ScoutAgent from a git diff."""

    path: str
    language: str = "unknown"
    additions: int = 0
    deletions: int = 0
    is_test: bool = False
    is_config: bool = False
    diff_excerpt: str = Field("", description="first ~120 lines of the unified diff")


class PRTarget(BaseModel):
    """Top-level descriptor of what is being reviewed."""

    source: Literal["pr", "diff", "branch", "commit", "file"] = "diff"
    repo: str = ""
    ref: str = ""  # PR number, commit sha, or branch name
    title: str = ""
    author: str = ""
    files_changed: int = 0
    total_additions: int = 0
    total_deletions: int = 0


# ---------- Static analysis -----------------------------------------------


class StaticFinding(BaseModel):
    """One finding from ruff / bandit / a custom linter."""

    tool: Literal["ruff", "bandit", "semgrep", "custom"]
    severity: Literal["info", "low", "medium", "high", "critical"] = "info"
    file: str
    line: int = 0
    rule: str = ""
    message: str = ""


class StaticReport(BaseModel):
    """Aggregated deterministic-tool output for a PR."""

    findings: list[StaticFinding] = Field(default_factory=list)
    files_scanned: int = 0
    rules_triggered: int = 0
    has_security_findings: bool = False


# ---------- LLM reasoning --------------------------------------------------


RiskBand = Literal["clean", "minor", "moderate", "risky", "block"]


class ReviewIssue(BaseModel):
    """One issue surfaced by the RiskAgent."""

    category: Literal["bug", "security", "performance", "style", "logic", "design"]
    severity: Literal["info", "low", "medium", "high", "critical"]
    file: str = ""
    line: int = 0
    title: str
    rationale: str
    suggestion: str = ""


class ReviewAssessment(BaseModel):
    """Output of RiskAgent — the model reasons over typed facts."""

    overall_band: RiskBand
    overall_score: int = Field(..., ge=0, le=100)
    issues: list[ReviewIssue] = Field(default_factory=list)
    rationale: str
    flags: list[str] = Field(default_factory=list)


class CodeReviewBrief(BaseModel):
    """Markdown brief produced by SynthesisAgent."""

    title: str
    body_markdown: str
    word_count: int = 0
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ---------- Pipeline result -----------------------------------------------


class PipelineResult(BaseModel):
    target: PRTarget
    files: list[ChangedFile]
    static: StaticReport
    review: ReviewAssessment
    brief: CodeReviewBrief
