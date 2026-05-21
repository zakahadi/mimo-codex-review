"""Review agent — long-chain reasoning over typed Scout + Static facts.

Produces a typed ReviewAssessment (band, score, issue list, rationale).
The model never sees raw API output, only the typed contracts produced by
the deterministic agents — so it reasons over facts rather than inventing.
"""

from __future__ import annotations

from textwrap import dedent

from ..llm import LLMClient
from ..models import ChangedFile, PRTarget, ReviewAssessment, ReviewIssue, StaticReport

SYSTEM = dedent(
    """\
    You are a senior code reviewer. Your job is to surface concrete bugs,
    security issues, performance problems, and design smells in a code
    change. You think step-by-step about each changed file before deciding.

    Hard rules:
      - Reason ONLY over the facts you are given. Do NOT invent functions,
        APIs, or behavior that is not visible in the diff.
      - Group issues by category: bug, security, performance, style, logic, design.
      - Severity scale: info, low, medium, high, critical. Reserve "critical"
        for issues that would corrupt data, expose secrets, or break in
        production with high probability.
      - Output STRICT JSON. No prose outside the JSON object.

    JSON schema:
    {
      "overall_band": "clean | minor | moderate | risky | block",
      "overall_score": 0-100,
      "rationale": "one paragraph explaining the band/score",
      "flags": ["short tags, e.g. 'sql-injection', 'race-condition'"],
      "issues": [
        {
          "category": "bug|security|performance|style|logic|design",
          "severity": "info|low|medium|high|critical",
          "file": "path/to/file.py",
          "line": 0,
          "title": "short summary",
          "rationale": "why this matters",
          "suggestion": "concrete fix"
        }
      ]
    }
    """
).strip()


def _format_facts(target: PRTarget, files: list[ChangedFile], static: StaticReport) -> str:
    out: list[str] = []
    out.append(f"# PR target\nrepo: {target.repo}\nref: {target.ref}\ntitle: {target.title}\n"
               f"author: {target.author or 'unknown'}\nfiles_changed: {target.files_changed}\n"
               f"+{target.total_additions} / -{target.total_deletions}\n")
    out.append("# Files (diff excerpts, max 120 lines each)")
    for cf in files[:25]:  # cap so the prompt stays bounded
        out.append(
            f"\n## {cf.path}  ({cf.language}, +{cf.additions}/-{cf.deletions}, "
            f"is_test={cf.is_test}, is_config={cf.is_config})\n```diff\n{cf.diff_excerpt}\n```"
        )
    if files[25:]:
        out.append(f"\n…and {len(files) - 25} more files (omitted).")
    out.append("\n# Static analysis findings")
    if not static.findings:
        out.append("(no findings; or scanners unavailable)")
    else:
        for f in static.findings[:80]:
            out.append(
                f"- [{f.tool}/{f.severity}] {f.rule} {f.file}:{f.line} — {f.message}"
            )
    return "\n".join(out)


def review(
    target: PRTarget,
    files: list[ChangedFile],
    static: StaticReport,
    *,
    client: LLMClient | None = None,
) -> ReviewAssessment:
    client = client or LLMClient()
    facts = _format_facts(target, files, static)
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": facts},
    ]
    resp = client.chat(
        agent="review",
        messages=messages,
        seed=f"{target.repo}@{target.ref}",
        json_mode=True,
        temperature=0.1,
        max_tokens=2200,
    )
    data = LLMClient.parse_json(resp["content"])
    issues = [ReviewIssue(**i) for i in data.get("issues", [])]
    return ReviewAssessment(
        overall_band=data.get("overall_band", "moderate"),
        overall_score=int(data.get("overall_score", 50)),
        rationale=data.get("rationale", ""),
        flags=list(data.get("flags", []) or []),
        issues=issues,
    )
