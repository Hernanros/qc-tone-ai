---
phase: 01-protocol-foundation
plan: 04
subsystem: session
tags: [python, session, keepalive, threading, alive, handshake, protobuf, tdd]

requires:
  - 01-03

provides:
  - "SessionManager: full 5-step handshake including ModelRepo READ (step 5)"
  - "KeepAlive daemon thread: 200ms Event.wait interval, fire-and-forget (PROT-02)"
  - "alive() probe: Version{READ} with 150ms timeout, never raises (D-04)"
  - "DeviceLostError caught in CLI: D-03 message + sys.exit(1)"
  - "session.close() in try/finally: always called in CLI read()"
  - "tests/test_session.py: 17 offline session tests passing"

affects: [01-05, 01-06, all-phases]

tech-stack:
  added:
    - "threading.Event (stdlib) — KeepAlive interval mechanism (interruptible, not time.sleep)"
    - "threading.Thread daemon=True — KeepAlive background thread"
  patterns:
    - "5-step handshake: ResetCommsBuffers → Version READ → Version UPDATE → Connection → ModelRepo READ"
    - "KeepAlive fire-and-forget: _send_message only in _keepalive_loop, never _recv_message"
    - "DeviceLostError as exit signal in _keepalive_loop: return immediately on device loss"
    - "alive() probe contract: catches all exceptions, returns bool (T-04-04)"
    - "close() ordering: stop_event.set() FIRST, join thread (1.0s), transport.close()"
    - "recv_queue_get() based _recv_message: replaces old polling recv() (Plan 03 transport)"
    - "_MSG_CLASS_MAP lookup dict: maps CortexMessageType → proto class (T-04-02)"
    - "SessionManager(transport=) injection: optional transport for testability"
    - "TDD RED/GREEN: failing tests committed before implementation"

key-files:
  modified:
    - "src/qcai/session.py — full 5-step handshake, KeepAlive thread, alive() probe, close() ordering"
    - "src/qcai/cli.py — DeviceLostError import + catch (D-03), try/finally session.close()"
  created:
    - "tests/test_session.py — 17 offline session tests"

key-decisions:
  - "SessionManager(transport=None) injection: accepts optional transport for testability; real HIDTransport created if None — avoids test coupling to IOKit"
  - "_recv_message uses recv_queue_get() not old recv() polling: aligns with Plan 03 hardened transport (queue-based RX thread)"
  - "_MSG_CLASS_MAP keyed by CortexMessageType: T-04-02 mitigation — unknown message types are skipped silently, not decoded as wrong type"
  - "close() stop_event.set() before join: threading contract from RESEARCH.md Pattern 3 — event signals loop exit, join waits for clean exit"
  - "KeepAlive uses threading.Event.wait(0.200) not time.sleep(0.200): Event.wait is interruptible by stop_event.set(); time.sleep is not"
  - "alive() catches all exceptions (not just TimeoutError/DeviceLostError): T-04-04 — probe contract is 'never raise under any condition'"

requirements-completed: [PROT-01, PROT-02, PROT-03]

duration: 6min
completed: 2026-11-30
---

# Phase 1 Plan 04: SessionManager Complete Summary

**Full 5-step handshake with ModelRepo READ subscription, 200ms KeepAlive daemon thread via threading.Event, alive() probe that never raises, DeviceLostError wired to CLI D-03 exit path; 17 offline session tests all passing**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-11-30T09:44:44Z
- **Completed:** 2026-11-30T09:50:51Z
- **Tasks:** 2 (Task 1 TDD, Task 2 auto)
- **Files modified:** 3

## Accomplishments

- session.py: full 5-step handshake — step 5 (ModelRepo READ) added, which is the step that triggers device state push per RESEARCH.md; _handshake() now sends [52, 10, 10, 49, 51] in order
- session.py: _recv_message rewritten to use recv_queue_get() (Plan 03 transport queue-based RX) with _MSG_CLASS_MAP proto dispatch (T-04-02); DecodeError protection retained
- session.py: alive() probe — sends Version{READ}, catches all exceptions, returns bool (T-04-04 — probe contract); 150ms default timeout per D-04
- session.py: _keepalive_loop — 200ms threading.Event.wait interval (interruptible); fire-and-forget _send_message only (T-04-05 — no correlated request); broad try/except Exception: continue (T-04-01 — thread never dies); DeviceLostError → return immediately
- session.py: close() ordering — stop_event.set() FIRST, then join KeepAlive thread (timeout=1.0), then transport.close() (RESEARCH.md threading contract)
- session.py: SessionManager(transport=None) — accepts injected transport for testability
- cli.py: DeviceLostError imported and caught in both connect() and read_current_preset() paths; D-03 message "Device disconnected — reconnect your QC and retry." to stderr + sys.exit(1)
- cli.py: session.close() in try/finally block wrapping the entire post-connect section
- tests/test_session.py: 17 offline tests using FakeSyncTransport — handshake sequence, alive() True/False/no-raise, KeepAlive interval, stop_event ordering, _recv_message skip non-matching

## Task Commits

1. **Task 1 RED** — `511df2e` — `test(01-04): add failing session tests for 5-step handshake, alive(), KeepAlive interval`
2. **Task 1 GREEN** — `30685c0` — `feat(01-04): implement full 5-step handshake, KeepAlive thread, alive() probe`
3. **Task 2** — `dfa0489` — `feat(01-04): wire DeviceLostError to CLI + try/finally session.close() (D-03)`

## Files Created/Modified

- `src/qcai/session.py` — full 5-step handshake; _recv_message via recv_queue_get; alive() probe; _keepalive_loop daemon thread; close() stop_event → join → transport.close
- `src/qcai/cli.py` — DeviceLostError import + catch; D-03 message; try/finally session.close()
- `tests/test_session.py` — 17 offline session tests with FakeSyncTransport

## Decisions Made

- **SessionManager(transport=None) injection:** Accepts optional transport parameter for testability. Real HIDTransport created if None. Avoids test coupling to IOKit; FakeSyncTransport used in all 17 tests.
- **_MSG_CLASS_MAP dispatch dict:** Maps CortexMessageType integer → proto class. T-04-02 mitigation — unknown message types silently skipped, not decoded as wrong type. Cleaner than chained if/elif.
- **threading.Event.wait(0.200) for KeepAlive interval:** Interruptible — stop_event.set() wakes the wait immediately, so close() doesn't block 200ms. time.sleep(0.200) would not be interrupted by the event.
- **_recv_message uses recv_queue_get():** Aligns with Plan 03 transport architecture. The old polling recv() was a placeholder; recv_queue_get() is the hardened thread-safe queue drain with DeviceLostError sentinel support.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] cli.py had double session.close() calls**
- **Found during:** Task 2 — inspecting existing cli.py structure
- **Issue:** Existing cli.py called session.close() inside except clauses AND in finally block — would call close() twice on error. Double-close on HIDTransport has undefined behavior.
- **Fix:** Removed redundant session.close() calls from except clauses; kept only the finally block close(). Added DeviceLostError handling in connect() path separately (before the try/finally).
- **Files modified:** `src/qcai/cli.py`
- **Commit:** dfa0489

## Threat Mitigations Implemented

All T-04 mitigations from the plan's threat register:

| ID | Mitigation |
|----|-----------|
| T-04-01 | Broad try/except Exception: continue in _keepalive_loop — thread never dies on write errors |
| T-04-02 | _MSG_CLASS_MAP lookup in _recv_message — unknown types skipped; ParseFromString wrapped in DecodeError handler |
| T-04-03 | Full 5-step handshake enforced — ModelRepo READ (step 5) included; without it device stays silent |
| T-04-04 | alive() catches all exceptions — returns False for any failure; probe contract never raises |
| T-04-05 | _keepalive_loop uses _send_message only — never calls _recv_message or transport.request; enforced by code structure |

## Known Stubs

- `src/qcai/codec.py ProtobufCodec.encode`: still raises NotImplementedError — Plan 05 gate
- `src/qcai/cli.py read()`: one-line skeleton output — full human-readable block summary (D-05) in Plan 06
- `src/qcai/session.py _handshake`: 60-second live device KeepAlive test not yet run — requires hardware (phase gate)

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes. The KeepAlive thread is internal to the session layer and operates on the already-established USB trust boundary. The DeviceLostError CLI path is a clean error exit, not a new attack surface.

## Self-Check: PASSED

- src/qcai/session.py exists: FOUND
- src/qcai/cli.py exists (modified): FOUND
- tests/test_session.py exists: FOUND (17 tests)
- Commit 511df2e exists: FOUND
- Commit 30685c0 exists: FOUND
- Commit dfa0489 exists: FOUND
- `uv run pytest tests/test_session.py -x -q` exits 0: PASS (17 tests)
- `uv run pytest tests/ --ignore=tests/hardware -x -q` exits 0: PASS (49 tests)
- `from qcai.session import SessionManager; s = SessionManager(); hasattr(s, '_stop_event')` → True: PASS
- SessionManager has alive(), _keepalive_loop, _stop_event attributes: PASS
- Handshake order [52, 10, 10, 49, 51] verified in mock: PASS
- KeepAlive sends >= 2 times in 500ms (test_keepalive_interval): PASS
- alive() returns True with mock reply, False on timeout, False on DeviceLostError: PASS
- alive() never raises (test_alive_never_raises): PASS
- CLI imports DeviceLostError from qcai.transport: PASS
- CLI catches DeviceLostError → D-03 stderr message + sys.exit(1): PASS

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
