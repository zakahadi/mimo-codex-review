"""Pipeline wiring: Scout → Static → Review → Synthesis."""

from __future__ import annotations

import time
from pathlib import Path

from .agents import review as review_agent
from .agents import scout as scout_agent
from .agents import static as static_agent
from .agents import synthesis as synthesis_agent
from .config import Config
from .llm import LLMClient
from .models import PipelineResult
from .tracker import Tracker


def review_diff_text(
    diff_text: str,
    *,
    repo: str = "",
    ref: str = "",
    src_root: str | None = None,
    client: LLMClient | None = None,
    tracker: Tracker | None = None,
) -> PipelineResult:
    cfg = Config.load()
    tracker = tracker or Tracker(cfg.tracker_db)
    client = client or LLMClient(cfg=cfg, tracker=tracker)

    t0 = time.time()
    target, files = scout_agent.scout_from_diff_text(diff_text, repo=repo, ref=ref)
    static = static_agent.run_static(files, src_root=src_root)
    review = review_agent.review(target, files, static, client=client)
    brief = synthesis_agent.synthesize(target, files, static, review, client=client)

    duration_ms = int((time.time() - t0) * 1000)
    tracker.record_run(
        seed=f"{repo}@{ref}" if repo else (ref or "diff"),
        repo=repo,
        ref=ref,
        files=len(files),
        issues=len(review.issues),
        band=review.overall_band,
        score=review.overall_score,
        total_tokens=tracker.totals()["total_tokens"],
        duration_ms=duration_ms,
    )
    return PipelineResult(target=target, files=files, static=static, review=review, brief=brief)


def review_local_git(
    repo_path: str,
    base: str = "HEAD~1",
    head: str = "HEAD",
    *,
    client: LLMClient | None = None,
    tracker: Tracker | None = None,
) -> PipelineResult:
    target, files = scout_agent.scout_from_local_git(repo_path, base, head)
    return review_diff_text(
        "\n".join(f.diff_excerpt for f in files) or "diff --git a/x b/x",
        repo=Path(repo_path).name,
        ref=f"{base}..{head}",
        src_root=repo_path,
        client=client,
        tracker=tracker,
    ) if False else _from_target(target, files, repo_path, client=client, tracker=tracker)


def _from_target(target, files, repo_path: str, *, client, tracker):
    cfg = Config.load()
    tracker = tracker or Tracker(cfg.tracker_db)
    client = client or LLMClient(cfg=cfg, tracker=tracker)
    t0 = time.time()
    static = static_agent.run_static(files, src_root=repo_path)
    review = review_agent.review(target, files, static, client=client)
    brief = synthesis_agent.synthesize(target, files, static, review, client=client)
    duration_ms = int((time.time() - t0) * 1000)
    tracker.record_run(
        seed=f"{target.repo}@{target.ref}",
        repo=target.repo,
        ref=target.ref,
        files=len(files),
        issues=len(review.issues),
        band=review.overall_band,
        score=review.overall_score,
        total_tokens=tracker.totals()["total_tokens"],
        duration_ms=duration_ms,
    )
    return PipelineResult(target=target, files=files, static=static, review=review, brief=brief)


def review_github_pr(
    repo: str,
    pr_number: int,
    *,
    client: LLMClient | None = None,
    tracker: Tracker | None = None,
) -> PipelineResult:
    cfg = Config.load()
    target, files = scout_agent.scout_from_github_pr(repo, pr_number, token=cfg.github_token)
    return _from_target(target, files, repo_path=".", client=client, tracker=tracker)
