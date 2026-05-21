"""Synthesis agent — markdown PR review brief.

Converts the typed ReviewAssessment into a decision-grade markdown brief
written in the voice of a senior reviewer: direct, evidence-led, never
ambiguous about whether to merge.
"""

from __future__ import annotations

from textwrap import dedent

from ..llm import LLMClient
from ..models import (
    ChangedFile,
    CodeReviewBrief,
    PRTarget,
    ReviewAssessment,
    StaticReport,
)

SYSTEM = dedent(
    """\
    You are writing a PR review brief for a senior engineer who needs to
    decide whether to merge. You receive a typed ReviewAssessment plus the
    PR target metadata and changed-file summary.

    Output GitHub-flavored markdown, ~250-450 words. Sections (in order):

      1. **Verdict** — one short paragraph stating the band and the bottom-line.
      2. **Highlights** — bullets of what looks good (skip if nothing notable).
      3. **Issues to address** — grouped by severity (Critical/High/Medium/Low).
         Each bullet: `**file:line** — title. _Rationale._ Fix: …`.
      4. **Suggested actions** — prioritized list of follow-ups.

    Rules:
      - No buy/sell, ship/don't-ship absolutism — give the engineer the data.
      - Don't invent issues; only restate what the assessment provided.
      - No emojis, no marketing tone, no "I" statements.
    """
).strip()


def synthesize(
    target: PRTarget,
    files: list[ChangedFile],
    static: StaticReport,
    review: ReviewAssessment,
    *,
    client: LLMClient | None = None,
) -> CodeReviewBrief:
    client = client or LLMClient()
    facts = (
        f"# Target\n{target.model_dump_json(indent=2)}\n\n"
        f"# Static report\nfindings={len(static.findings)} "
        f"security={static.has_security_findings}\n\n"
        f"# Review assessment\n{review.model_dump_json(indent=2)}\n\n"
        f"# Files (paths only)\n" + "\n".join(f"- {f.path} ({f.language})" for f in files[:40])
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": facts},
    ]
    resp = client.chat(
        agent="synthesis",
        messages=messages,
        seed=f"{target.repo}@{target.ref}",
        temperature=0.2,
        max_tokens=1600,
    )
    body = resp["content"].strip()
    title = f"Code review · {target.repo or 'local'} · {target.ref or 'diff'}"
    return CodeReviewBrief(
        title=title,
        body_markdown=body,
        word_count=len(body.split()),
    )
