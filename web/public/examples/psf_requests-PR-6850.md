# Code review · psf/requests · PR-6850

**Band:** minor · **Score:** 78/100 · **Issues:** 2

**Verdict** — minor. Safe optimization. The compact JSON serialization shaves a few bytes off every JSON body and is a no-correctness-risk change. Worth landing with a small CHANGELOG note.

**Highlights**
- One-line change with clear intent
- `allow_nan=False` is preserved, so the security posture is unchanged

**Issues to address**

*Low*
- **requests/models.py:500** — Behavior change deserves a CHANGELOG entry. _Snapshot-based tests in user codebases will see whitespace diffs._ Fix: add to HISTORY.md under "Behavior changes".

*Info*
- **requests/models.py:500** — PR description doesn't include a benchmark. _Reviewers can't see the magnitude of the win._ Fix: add a quick `timeit` comparison to the description.

**Suggested actions**
1. Land it with a CHANGELOG entry.
2. Add a benchmark in the PR body so future archeology shows the rationale.
