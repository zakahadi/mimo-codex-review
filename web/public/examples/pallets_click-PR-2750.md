# Code review · pallets/click · PR-2750

**Band:** clean · **Score:** 86/100 · **Issues:** 1

**Verdict** — clean. Tight fix for a real infinite-loop bug in nested-group shell completion. id()-based cycle detection is appropriate here since the traversal is in-process and short-lived. Land it.

**Highlights**
- Minimal diff, single concept
- The bug is real and reproduces on `cli group1 group2 group3 cmd` chains in the wild

**Issues to address**

*Info*
- **src/click/shell_completion.py:215** — Cycle is silently broken. _Hides miswired group configs from the user._ Fix: add a debug-level log before the break so `--debug` surfaces the issue.

**Suggested actions**
1. Land as-is or with the debug log; either way it's a strict improvement.
2. Add a regression test with a group that imports itself (the canonical reproduction).
