# Code review · pydantic/pydantic · PR-11000

**Band:** risky · **Score:** 40/100 · **Issues:** 3

**Verdict** — risky / block. The caching pattern is fundamentally broken because `id()` is recycled by CPython after garbage collection, which means dynamically-created model classes will return a stale config. This is a correctness bug, not an optimization.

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
