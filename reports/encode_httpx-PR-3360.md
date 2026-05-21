# Code review · encode/httpx · PR-3360

**Band:** risky · **Score:** 38/100 · **Issues:** 3

**Verdict** — risky. The intent of cleaning up mounts on close is correct, but the implementation introduces a silent-failure pattern that will hide real resource leaks. Block merge until error handling is tightened.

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
