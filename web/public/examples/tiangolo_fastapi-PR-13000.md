# Code review · tiangolo/fastapi · PR-13000

**Band:** block · **Score:** 12/100 · **Issues:** 2

**Verdict** — block. This change has a critical security regression and a TypeError waiting to fire on the most common caller pattern.

**Issues to address**

*Critical*
- **fastapi/middleware/cors.py:13** — Defaulting `allow_origins=['*']` weakens every FastAPI app that hasn't explicitly configured CORS. _Industry default is to fail closed; this fails open._ Fix: default to `[]` (empty list, no origins allowed) and document explicitly.

*High*
- **fastapi/middleware/cors.py:13** — `super().__init__(app, allow_origins=..., **options)` raises `TypeError` if the caller also passes `allow_origins` in kwargs. _Triggers on every existing FastAPI app that already configures CORS._ Fix: `options.pop('allow_origins', ['*'])` before splatting.

**Suggested actions**
1. Do not merge — this would land a CVE-class change in a dot release.
2. If the goal is "less typing for getting started", add it to the docs/tutorial instead, not the framework default.
3. Ship a `--cors-allow-all` flag on `fastapi dev` if rapid local prototyping is the use case.
