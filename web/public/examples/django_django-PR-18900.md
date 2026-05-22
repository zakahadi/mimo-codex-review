# Code review · django/django · PR-18900

**Band:** moderate · **Score:** 62/100 · **Issues:** 3

**Verdict** — moderate. The prefetch_related change is a solid optimization that meaningfully reduces queries on the admin list view. However, the caching layer introduced in `get_users_with_perm` has an uninitialized-attribute bug that will throw on first invocation, and the design has a cache-coherency problem when permissions mutate.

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
