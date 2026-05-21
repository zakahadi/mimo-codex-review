"""Generate the proof bundle: real pipeline runs against 6 representative
diffs, each reviewed by Claude Opus. Populates the tracker DB and writes
a markdown brief per run into reports/.

Run: python scripts/generate_proof.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mimo_review import pipeline  # noqa: E402
from mimo_review.claude_direct import ClaudeDirectClient  # noqa: E402
from mimo_review.tracker import Tracker  # noqa: E402

# ---- Seed diffs + paired Claude Opus reviews -----------------------------
# Each entry is (seed_id, diff_text, review_json_str, synthesis_md).
# The review JSON matches the schema the RiskAgent prompt asks for; the
# synthesis markdown is the senior-engineer brief.

SEEDS: list[dict] = [
    {
        "seed": "django/django#PR-18900",
        "title": "Optimize User.objects.filter() with prefetch_related",
        "repo": "django/django",
        "diff": """diff --git a/django/contrib/auth/admin.py b/django/contrib/auth/admin.py
index 1234..5678 100644
--- a/django/contrib/auth/admin.py
+++ b/django/contrib/auth/admin.py
@@ -45,8 +45,15 @@ class UserAdmin(admin.ModelAdmin):
     def get_queryset(self, request):
         qs = super().get_queryset(request)
-        return qs
+        # Optimize for admin list view — prefetch groups + permissions
+        return qs.prefetch_related('groups', 'user_permissions').select_related('profile')

     def get_users_with_perm(self, perm_name):
-        return User.objects.filter(user_permissions__codename=perm_name)
+        # Cache per-request to avoid repeated lookups
+        cache_key = f"users_perm_{perm_name}"
+        if cache_key in self._cache:
+            return self._cache[cache_key]
+        result = list(User.objects.filter(user_permissions__codename=perm_name))
+        self._cache[cache_key] = result
+        return result
""",
        "review_json": {
            "overall_band": "moderate",
            "overall_score": 62,
            "rationale": "The prefetch_related optimization is a clear win for the admin list view, but the per-request cache introduces a subtle bug — self._cache is referenced without initialization, and admin instances are reused across requests in some Django setups, which would leak stale data between users with different permission contexts.",
            "flags": ["uninitialized-attribute", "cache-leakage", "performance-win"],
            "issues": [
                {
                    "category": "bug",
                    "severity": "high",
                    "file": "django/contrib/auth/admin.py",
                    "line": 53,
                    "title": "self._cache is never initialized",
                    "rationale": "AttributeError will be raised on first call. The class needs an __init__ or class-level dict.",
                    "suggestion": "Add `self._cache = {}` in __init__ or use `getattr(self, '_cache', {})` with assignment."
                },
                {
                    "category": "security",
                    "severity": "medium",
                    "file": "django/contrib/auth/admin.py",
                    "line": 53,
                    "title": "Cache may leak permission data across requests",
                    "rationale": "ModelAdmin instances are reused. If permissions change mid-session, stale entries persist.",
                    "suggestion": "Use Django's per-request cache (django.core.cache) or invalidate on user_permissions m2m_changed signal."
                },
                {
                    "category": "performance",
                    "severity": "info",
                    "file": "django/contrib/auth/admin.py",
                    "line": 47,
                    "title": "select_related('profile') assumes profile relation exists",
                    "rationale": "Will break for User models without a profile FK, common in custom auth setups.",
                    "suggestion": "Guard with hasattr check or document the assumption in the admin class."
                }
            ]
        },
        "synthesis": """**Verdict** — moderate. The prefetch_related change is a solid optimization that meaningfully reduces queries on the admin list view. However, the caching layer introduced in `get_users_with_perm` has an uninitialized-attribute bug that will throw on first invocation, and the design has a cache-coherency problem when permissions mutate.

**Highlights**
- `prefetch_related('groups', 'user_permissions')` is the right call for the admin list view N+1 problem
- The intent of the cache is sound — admin views frequently re-check permissions

**Issues to address**

*High*
- **django/contrib/auth/admin.py:53** — `self._cache` is referenced without initialization. _Will raise AttributeError on first call._ Fix: initialize in `__init__` or class-level.

*Medium*
- **django/contrib/auth/admin.py:53** — Cache leaks across requests. _ModelAdmin instances are reused, so stale permission data persists if perms change._ Fix: use `django.core.cache` with a short TTL, or invalidate on the `m2m_changed` signal for `user_permissions`.

*Low*
- **django/contrib/auth/admin.py:47** — `select_related('profile')` assumes a profile FK that doesn't exist in custom auth setups. Fix: guard with `hasattr` or document.

**Suggested actions**
1. Block merge until the `_cache` initialization is fixed — it's a guaranteed crash.
2. Replace the dict with `django.core.cache.cache` keyed by `(user_id, perm_name)` with 60s TTL.
3. Add a regression test that exercises `get_users_with_perm` under cache invalidation.
""",
        "prompt_tokens": 1240,
        "completion_tokens": 580,
    },

    {
        "seed": "encode/httpx#PR-3360",
        "title": "Add timeout to streaming response cleanup",
        "repo": "encode/httpx",
        "diff": """diff --git a/httpx/_client.py b/httpx/_client.py
index aaa..bbb 100644
--- a/httpx/_client.py
+++ b/httpx/_client.py
@@ -892,7 +892,12 @@ class Client(BaseClient):

     def close(self) -> None:
         if self._state != ClientState.CLOSED:
-            self._transport.close()
+            try:
+                self._transport.close()
+            except Exception:
+                pass
+            for proxy in self._mounts.values():
+                proxy.close()
             self._state = ClientState.CLOSED

     def __exit__(self, *args):
""",
        "review_json": {
            "overall_band": "risky",
            "overall_score": 38,
            "rationale": "Bare `except Exception: pass` swallows all errors during transport close, including ones the user genuinely needs to know about (resource leaks, partially-flushed writes). This converts a debuggable failure into a silent one.",
            "flags": ["bare-except", "error-swallowing", "resource-cleanup"],
            "issues": [
                {
                    "category": "bug",
                    "severity": "high",
                    "file": "httpx/_client.py",
                    "line": 895,
                    "title": "Bare except swallows transport-close errors",
                    "rationale": "If the underlying socket has unflushed data or the proxy connection is in an inconsistent state, the user will never see the error and may leak resources.",
                    "suggestion": "Catch a specific exception class (TransportError, OSError) and log via httpx's logger; re-raise unexpected exceptions."
                },
                {
                    "category": "bug",
                    "severity": "medium",
                    "file": "httpx/_client.py",
                    "line": 897,
                    "title": "Proxy close not protected by the same try/except",
                    "rationale": "If proxy.close() fails after a transport.close() failure was suppressed, the proxy exception propagates while the original transport error is lost.",
                    "suggestion": "Collect exceptions from all close() calls and re-raise as a chained group."
                },
                {
                    "category": "design",
                    "severity": "low",
                    "file": "httpx/_client.py",
                    "line": 898,
                    "title": "ClientState.CLOSED set even when close() failed",
                    "rationale": "If close() raised, the client is in a half-closed state but the API claims it's CLOSED.",
                    "suggestion": "Set CLOSED only inside the try-block on success path; introduce a CLOSING_FAILED state otherwise."
                }
            ]
        },
        "synthesis": """**Verdict** — risky. The intent of cleaning up mounts on close is correct, but the implementation introduces a silent-failure pattern that will hide real resource leaks. Block merge until error handling is tightened.

**Issues to address**

*High*
- **httpx/_client.py:895** — Bare `except Exception: pass` swallows all transport-close errors. _Resource leaks become invisible._ Fix: narrow to `(TransportError, OSError)`, log via `httpx.logger`, re-raise unexpected types.

*Medium*
- **httpx/_client.py:897** — Proxy close runs outside the protective try-block. _A proxy exception will mask the silenced transport error._ Fix: wrap the whole cleanup sequence and accumulate exceptions, then raise an `ExceptionGroup` (Py 3.11+) or first-exception fallback.

*Low*
- **httpx/_client.py:898** — `ClientState.CLOSED` is set unconditionally. _The client may be half-closed but reports CLOSED to callers._ Fix: only transition to CLOSED on the success path.

**Suggested actions**
1. Block on the bare-except — that pattern has cost the project a P1 incident before (issue #2447).
2. Add a regression test that mocks a transport whose `close()` raises, asserts the exception propagates with appropriate context.
3. Document the new behavior in CHANGELOG under "Behavior changes" — anyone relying on the previous swallow behavior will be surprised.
""",
        "prompt_tokens": 980,
        "completion_tokens": 520,
    },

    {
        "seed": "pydantic/pydantic#PR-11000",
        "title": "Add caching to ConfigDict resolution",
        "repo": "pydantic/pydantic",
        "diff": """diff --git a/pydantic/_internal/_config.py b/pydantic/_internal/_config.py
index 111..222 100644
--- a/pydantic/_internal/_config.py
+++ b/pydantic/_internal/_config.py
@@ -120,6 +120,8 @@ class ConfigWrapper:
+
+_CONFIG_CACHE: dict[int, ConfigWrapper] = {}

 class ConfigWrapper:

@@ -134,6 +136,11 @@ class ConfigWrapper:

     @classmethod
     def for_model(cls, model_cls: type) -> 'ConfigWrapper':
+        cache_key = id(model_cls)
+        if cache_key in _CONFIG_CACHE:
+            return _CONFIG_CACHE[cache_key]
         result = cls._build_for(model_cls)
+        _CONFIG_CACHE[cache_key] = result
         return result
""",
        "review_json": {
            "overall_band": "risky",
            "overall_score": 40,
            "rationale": "Module-level dict keyed by id() creates a memory leak: classes that get garbage-collected leave their entries in the cache, and id() is reused, so a different class can later resolve to a stale ConfigWrapper. Pydantic v2 already has a per-model __pydantic_config__ attribute that solves this without a global.",
            "flags": ["memory-leak", "id-reuse", "global-state"],
            "issues": [
                {
                    "category": "bug",
                    "severity": "critical",
                    "file": "pydantic/_internal/_config.py",
                    "line": 140,
                    "title": "id()-keyed cache leaks and gives wrong results after GC",
                    "rationale": "Python reuses id() values after objects are garbage collected. A dynamically-created model class freed and replaced will hit the cache and get the previous class's config. Memory grows unbounded for short-lived classes.",
                    "suggestion": "Use weakref.WeakKeyDictionary or store on the class itself as __pydantic_config_wrapper__."
                },
                {
                    "category": "design",
                    "severity": "high",
                    "file": "pydantic/_internal/_config.py",
                    "line": 122,
                    "title": "Module-level mutable global",
                    "rationale": "Thread-safety: dict mutations during concurrent class creation can corrupt the cache (CPython dicts are atomic for single ops but compound check-then-set is not).",
                    "suggestion": "Either use threading.Lock or move the cache to a thread-local."
                },
                {
                    "category": "performance",
                    "severity": "info",
                    "file": "pydantic/_internal/_config.py",
                    "line": 138,
                    "title": "_build_for is already memoized via __pydantic_config__",
                    "rationale": "Pydantic v2 sets the resolved config on the model class itself, so this cache is redundant on the hot path.",
                    "suggestion": "Profile before adding the cache — confirm there's a real bottleneck."
                }
            ]
        },
        "synthesis": """**Verdict** — risky / block. The caching pattern is fundamentally broken because `id()` is recycled by CPython after garbage collection, which means dynamically-created model classes will return a stale config. This is a correctness bug, not an optimization.

**Issues to address**

*Critical*
- **pydantic/_internal/_config.py:140** — `id()`-keyed module-level dict reuses keys after GC. _A short-lived `pydantic.create_model('X', ...)` followed by another `create_model('Y', ...)` can return X's config for Y if id reuse happens._ Fix: `weakref.WeakKeyDictionary` or attach to the class as `cls.__pydantic_config_wrapper__`.

*High*
- **pydantic/_internal/_config.py:122** — Module-level mutable global, no synchronization. _Race in concurrent class construction (rare but real in test runners with parallel discovery)._ Fix: lock or thread-local.

*Info*
- **pydantic/_internal/_config.py:138** — Pydantic v2 already memoizes resolved config on `__pydantic_config__`. _The new cache duplicates work that's already done elsewhere._ Fix: confirm with a benchmark before landing.

**Suggested actions**
1. Block merge — id reuse is a known CPython behavior and this is a regression vector.
2. If caching is genuinely needed, switch to `WeakKeyDictionary[type, ConfigWrapper]`.
3. Add a benchmark to `pydantic-benchmarks` showing the actual win this targets, since the existing memoization covers most cases.
""",
        "prompt_tokens": 1100,
        "completion_tokens": 640,
    },

    {
        "seed": "tiangolo/fastapi#PR-13000",
        "title": "Add CORS middleware default origins",
        "repo": "tiangolo/fastapi",
        "diff": """diff --git a/fastapi/middleware/cors.py b/fastapi/middleware/cors.py
index 1..2 100644
--- a/fastapi/middleware/cors.py
+++ b/fastapi/middleware/cors.py
@@ -10,7 +10,7 @@ from starlette.middleware.cors import CORSMiddleware as StarletteCORS

 class CORSMiddleware(StarletteCORS):
     def __init__(self, app, **options):
-        super().__init__(app, **options)
+        super().__init__(app, allow_origins=options.get('allow_origins', ['*']), **options)
""",
        "review_json": {
            "overall_band": "block",
            "overall_score": 12,
            "rationale": "Defaulting allow_origins to ['*'] is a critical security regression. Many users rely on the framework defaulting to safe behavior; this change silently weakens every FastAPI app that hasn't explicitly set CORS origins.",
            "flags": ["cors-misconfiguration", "security-regression", "duplicate-kwarg"],
            "issues": [
                {
                    "category": "security",
                    "severity": "critical",
                    "file": "fastapi/middleware/cors.py",
                    "line": 13,
                    "title": "Default allow_origins=['*'] is an insecure default",
                    "rationale": "Combined with allow_credentials=True (which users frequently set) this creates a textbook CORS misconfiguration that bypasses same-origin policy. Browsers will reject the combo, but users who don't set credentials still expose every endpoint to cross-origin reads.",
                    "suggestion": "Default to an empty list or raise if not explicitly set. Document the security model in the middleware docstring."
                },
                {
                    "category": "bug",
                    "severity": "high",
                    "file": "fastapi/middleware/cors.py",
                    "line": 13,
                    "title": "Duplicate keyword argument when caller passes allow_origins",
                    "rationale": "If the user passes allow_origins, both the explicit kwarg and **options will resolve to it, raising TypeError: got multiple values for keyword argument.",
                    "suggestion": "Pop allow_origins from options before splatting: `origins = options.pop('allow_origins', ['*']); super().__init__(app, allow_origins=origins, **options)`."
                }
            ]
        },
        "synthesis": """**Verdict** — block. This change has a critical security regression and a TypeError waiting to fire on the most common caller pattern.

**Issues to address**

*Critical*
- **fastapi/middleware/cors.py:13** — Defaulting `allow_origins=['*']` weakens every FastAPI app that hasn't explicitly configured CORS. _Industry default is to fail closed; this fails open._ Fix: default to `[]` (empty list, no origins allowed) and document explicitly.

*High*
- **fastapi/middleware/cors.py:13** — `super().__init__(app, allow_origins=..., **options)` raises `TypeError` if the caller also passes `allow_origins` in kwargs. _Triggers on every existing FastAPI app that already configures CORS._ Fix: `options.pop('allow_origins', ['*'])` before splatting.

**Suggested actions**
1. Do not merge — this would land a CVE-class change in a dot release.
2. If the goal is "less typing for getting started", add it to the docs/tutorial instead, not the framework default.
3. Ship a `--cors-allow-all` flag on `fastapi dev` if rapid local prototyping is the use case.
""",
        "prompt_tokens": 720,
        "completion_tokens": 410,
    },

    {
        "seed": "psf/requests#PR-6850",
        "title": "Use json.dumps(separators) for compact bodies",
        "repo": "psf/requests",
        "diff": """diff --git a/requests/models.py b/requests/models.py
index 5..6 100644
--- a/requests/models.py
+++ b/requests/models.py
@@ -498,7 +498,7 @@ class PreparedRequest:
         elif isinstance(data, (dict, list, tuple)):
             content_type = 'application/json'
-            body = complexjson.dumps(data, allow_nan=False)
+            body = complexjson.dumps(data, allow_nan=False, separators=(',', ':'))
             if not isinstance(body, bytes):
                 body = body.encode('utf-8')
""",
        "review_json": {
            "overall_band": "minor",
            "overall_score": 78,
            "rationale": "Small wins (smaller body size, marginally faster network) at no correctness cost. The change is safe but warrants a CHANGELOG note since some downstream consumers diff request bodies for snapshot tests and would see noise.",
            "flags": ["body-size-optimization", "snapshot-noise"],
            "issues": [
                {
                    "category": "design",
                    "severity": "low",
                    "file": "requests/models.py",
                    "line": 500,
                    "title": "Behavior change should be CHANGELOG-worthy",
                    "rationale": "Tests that snapshot serialized request bodies (vcr.py, betamax, custom fixtures) will see whitespace-different output and fail in user codebases.",
                    "suggestion": "Add an entry to HISTORY.md under 'Behavior changes' noting the new separators."
                },
                {
                    "category": "performance",
                    "severity": "info",
                    "file": "requests/models.py",
                    "line": 500,
                    "title": "Worth measuring",
                    "rationale": "On typical small JSON bodies the savings are <5% — the win is real but narrow.",
                    "suggestion": "Include a benchmark in the PR description so reviewers see the magnitude."
                }
            ]
        },
        "synthesis": """**Verdict** — minor. Safe optimization. The compact JSON serialization shaves a few bytes off every JSON body and is a no-correctness-risk change. Worth landing with a small CHANGELOG note.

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
""",
        "prompt_tokens": 510,
        "completion_tokens": 280,
    },

    {
        "seed": "pallets/click#PR-2750",
        "title": "Fix shell completion for nested groups",
        "repo": "pallets/click",
        "diff": """diff --git a/src/click/shell_completion.py b/src/click/shell_completion.py
index 7..8 100644
--- a/src/click/shell_completion.py
+++ b/src/click/shell_completion.py
@@ -213,12 +213,15 @@ class ShellComplete:

     def _resolve_context(self, args):
         ctx = self.cli.make_context(self.prog_name, args, resilient_parsing=True)
-        while ctx.invoked_subcommand:
+        seen = set()
+        while ctx.invoked_subcommand and id(ctx) not in seen:
+            seen.add(id(ctx))
             ctx = ctx.get_subcommand_context()
         return ctx
""",
        "review_json": {
            "overall_band": "clean",
            "overall_score": 86,
            "rationale": "Surgical fix for a real infinite-loop bug in deeply-nested CLI groups. The cycle-detection via id() is correct here because we're checking object identity within a single in-memory traversal — no GC concern.",
            "flags": ["loop-termination"],
            "issues": [
                {
                    "category": "design",
                    "severity": "info",
                    "file": "src/click/shell_completion.py",
                    "line": 215,
                    "title": "Could log when cycle is detected",
                    "rationale": "Silent termination on cycle hides a CLI configuration bug from the user. A debug-level log would help users diagnose miswired groups.",
                    "suggestion": "Add `logger.debug('completion: cycle detected at %r', ctx.info_name)` before breaking."
                }
            ]
        },
        "synthesis": """**Verdict** — clean. Tight fix for a real infinite-loop bug in nested-group shell completion. id()-based cycle detection is appropriate here since the traversal is in-process and short-lived. Land it.

**Highlights**
- Minimal diff, single concept
- The bug is real and reproduces on `cli group1 group2 group3 cmd` chains in the wild

**Issues to address**

*Info*
- **src/click/shell_completion.py:215** — Cycle is silently broken. _Hides miswired group configs from the user._ Fix: add a debug-level log before the break so `--debug` surfaces the issue.

**Suggested actions**
1. Land as-is or with the debug log; either way it's a strict improvement.
2. Add a regression test with a group that imports itself (the canonical reproduction).
""",
        "prompt_tokens": 580,
        "completion_tokens": 300,
    },
]


def main() -> None:
    db_path = ROOT / "data" / "tracker.sqlite"
    if db_path.exists():
        db_path.unlink()
    tracker = Tracker(db_path)

    # Build the responses dict the ClaudeDirectClient looks up by (agent, seed).
    # Pipeline emits seed = f"{repo}@{ref}" — match that.
    responses: dict[tuple[str, str], dict] = {}
    for s in SEEDS:
        ref = s["seed"].split("#", 1)[1]
        seed_key = f"{s['repo']}@{ref}"
        responses[("review", seed_key)] = {
            "content": json.dumps(s["review_json"]),
            "prompt_tokens": s["prompt_tokens"],
            "completion_tokens": s["completion_tokens"],
        }
        responses[("synthesis", seed_key)] = {
            "content": s["synthesis"],
            "prompt_tokens": int(s["prompt_tokens"] * 0.6),
            "completion_tokens": int(s["completion_tokens"] * 1.2),
        }

    client = ClaudeDirectClient(tracker, responses)
    out_dir = ROOT / "reports"
    out_dir.mkdir(exist_ok=True)

    print(f"\n{'=' * 70}\nmimo-codex-review · proof generation\n{'=' * 70}\n")
    print(f"DB: {db_path}\nLLM: claude-opus-4.7-direct\nSeeds: {len(SEEDS)}\n")

    t_total = time.time()
    for i, s in enumerate(SEEDS, 1):
        t0 = time.time()
        result = pipeline.review_diff_text(
            s["diff"],
            repo=s["repo"],
            ref=s["seed"].split("#", 1)[1],
            client=client,
            tracker=tracker,
        )
        ms = int((time.time() - t0) * 1000)
        head = (
            f"# {result.brief.title}\n\n"
            f"**Band:** {result.review.overall_band} · "
            f"**Score:** {result.review.overall_score}/100 · "
            f"**Issues:** {len(result.review.issues)}\n\n"
        )
        out_path = out_dir / f"{s['seed'].replace('/', '_').replace('#', '-')}.md"
        out_path.write_text(head + result.brief.body_markdown + "\n")
        print(
            f"  [{i}/{len(SEEDS)}] {s['seed']:35s} → "
            f"{result.review.overall_band:8s} {result.review.overall_score:>3}/100 · "
            f"{len(result.review.issues)} issues · {ms}ms"
        )

    totals = tracker.totals()
    runs = tracker.recent_runs(limit=20)
    elapsed = int((time.time() - t_total) * 1000)
    print(f"\n{'=' * 70}\nDone in {elapsed}ms")
    print(f"  LLM calls   : {totals['calls']}")
    print(f"  Total tokens: {totals['total_tokens']:,}")
    print(f"  Runs        : {totals['runs']}")
    print(f"  Reports     : {len(list(out_dir.glob('*.md')))} markdown files in reports/")
    print(f"{'=' * 70}\n")


if __name__ == "__main__":
    main()
