---
phase: 01-protocol-foundation
plan: 03
subsystem: transport
tags: [python, ctypes, iokit, macos, hid, threading, queue, gzip, tdd]

requires:
  - 01-02

provides:
  - "FrameCodec.decode_reports: mid-stream FLAG_FIRST reset detection (ValueError)"
  - "FrameCodec.decode_single_report: single-report incremental parser returning named field dict"
  - "HIDTransport._write_lock (threading.Lock): atomic multi-report send serialization"
  - "HIDTransport._recv_queue (queue.Queue): thread-safe inbound report queue"
  - "HIDTransport._rx_loop: RX daemon thread with two-failure device-loss detection"
  - "HIDTransport.recv_queue_get(timeout): queue drain + DeviceLostError re-raise"
  - "DeviceLostError sentinel placed in queue after 2 consecutive recv timeouts"
  - "tests/test_framing.py: 18 offline framing round-trip and boundary tests"
  - "tests/test_transport.py: 11 offline transport unit tests (mocked IOKit)"

affects: [01-04, 01-05, 01-06, all-phases]

tech-stack:
  added:
    - "queue (stdlib) — HIDTransport._recv_queue replaces bare list; thread-safe"
  patterns:
    - "TDD RED/GREEN: failing tests committed before implementation"
    - "RX daemon thread pattern: pump CFRunLoop, count failures, put sentinel on death"
    - "DeviceLostError as queue sentinel: not raised in RX thread, surfaced at recv_queue_get call site"
    - "write-lock context manager: with self._write_lock around IOHIDDeviceSetReport"
    - "FLAG_FIRST mid-stream detection: is_first_report flag tracks report index in decode_reports"

key-files:
  modified:
    - "src/qcai/framing.py — FLAG_FIRST reset detection in decode_reports; decode_single_report added"
    - "src/qcai/transport.py — _write_lock, _recv_queue (Queue), _rx_loop thread, recv_queue_get"
  created:
    - "tests/test_framing.py — 18 offline framing tests covering multi-report, gzip, round-trips"
    - "tests/test_transport.py — 11 unit tests for DeviceConflictError, write-stall, DeviceLostError"

key-decisions:
  - "DeviceLostError as queue sentinel (not thread exception): allows clean per-call-site handling; RX thread never crashes unexpectedly (T-03-02)"
  - "write-lock in send() not in _rx_loop: RX thread only reads; write-lock prevents concurrent send callers from interleaving reports (T-03-03)"
  - "queue.Queue replaces list for _recv_queue: thread-safe put/get without explicit locking; Queue.Empty on timeout is the natural protocol"
  - "recv_queue_get() raises DeviceLostError not returns None: forces caller to handle device loss; None would be silently ignored (D-03 requirement)"
  - "Test scaffolding for ctypes.addressof: mock globals must be ctypes.c_void_p(0) not MagicMock() for addressof to succeed"

requirements-completed: [PROT-01, PROT-02, PROT-03]

duration: 10min
completed: 2026-11-30
---

# Phase 1 Plan 03: Transport Hardening Summary

**Write-lock + RX daemon thread + DeviceLostError sentinel in HIDTransport; FLAG_FIRST mid-stream reset detection + decode_single_report in FrameCodec; 29 offline tests all passing**

## Performance

- **Duration:** ~10 min
- **Started:** 2026-11-30T09:34:00Z
- **Completed:** 2026-11-30T09:44:44Z
- **Tasks:** 2 (both TDD)
- **Files modified:** 4

## Accomplishments

- FrameCodec.decode_reports now raises ValueError on mid-stream FLAG_FIRST (T-03-01 threat mitigation)
- FrameCodec.decode_single_report added: parses a single 129-byte report into named fields dict for incremental RX thread use
- HIDTransport gains `_write_lock` (threading.Lock): acquired by `send()` to prevent KeepAlive and main-thread sends from interleaving (T-03-03)
- `_recv_queue` upgraded from bare list to `queue.Queue`: thread-safe; no explicit locking needed at put/get sites
- `_rx_loop` daemon thread started after `open()` succeeds: pumps CFRunLoop in 100ms windows, counts consecutive timeouts, places `DeviceLostError` sentinel in queue after 2 failures and exits
- `recv_queue_get(timeout)` replaces `recv()`: dequeues next item, re-raises `DeviceLostError` if sentinel, raises `queue.Empty` on timeout
- All 18 framing tests pass; all 11 transport tests pass; full suite 32 tests all pass

## Task Commits

1. **Task 1 RED** — `ad34038` — `test(01-03): add failing framing tests for FLAG_FIRST reset + decode_single_report`
2. **Task 1 GREEN** — `663ba80` — `feat(01-03): implement FLAG_FIRST reset detection and decode_single_report`
3. **Task 2 RED** — `e6a61ad` — `test(01-03): add failing transport tests for write-lock, RX queue, DeviceLostError`
4. **Task 2 GREEN** — `a59308f` — `feat(01-03): add write-lock, RX queue, recv_queue_get, DeviceLostError sentinel`

## Files Created/Modified

- `src/qcai/framing.py` — Added mid-stream FLAG_FIRST detection (ValueError) and `decode_single_report()` static method
- `src/qcai/transport.py` — `_write_lock`, `_recv_queue` as Queue, `_rx_loop` daemon thread, `recv_queue_get()`, updated `send()` to use write-lock, updated `close()` to signal RX stop
- `tests/test_framing.py` — 18 tests: encode count, flags, 129-byte size, round-trips (1B/118B/119B/300B), gzip, mid-stream FLAG_FIRST, decode_single_report
- `tests/test_transport.py` — 11 tests: DeviceConflictError with mock IOKit, "Quit Cortex Control" message, write-stall swallow, DeviceLostError message, sentinel via queue, write-lock existence, queue type

## Decisions Made

- **DeviceLostError as queue sentinel pattern:** The RX thread puts the error object into the queue rather than raising it. This keeps the RX thread alive until it cleanly exits, and surfaces the error precisely at the `recv_queue_get()` call site where the session layer can handle it cleanly (matches D-03: "exit with non-zero code").
- **queue.Queue for thread safety:** Replacing the bare list + recv_lock with `queue.Queue` simplifies the codebase — `Queue.put()` and `Queue.get(timeout=...)` are intrinsically thread-safe.
- **Test mock strategy for ctypes.addressof:** `ctypes.addressof()` requires a ctypes object; patching module globals with `MagicMock()` causes `TypeError`. Fixed by using `ctypes.c_void_p(0)` as the mock value for `_kCFTypeDictionaryKeyCallBacks` and `_kCFTypeDictionaryValueCallBacks`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test mock incompatibility with ctypes.addressof**
- **Found during:** Task 2 RED phase — DeviceConflictError tests failed with `TypeError: invalid type`
- **Issue:** `open()` calls `ctypes.addressof(_kCFTypeDictionaryKeyCallBacks)` where the global was being set to `MagicMock()` in tests. `ctypes.addressof` requires a ctypes type, not a Python object.
- **Fix:** Updated test scaffolding to use `ctypes.c_void_p(0)` for the two CF callback globals instead of `MagicMock()`.
- **Files modified:** `tests/test_transport.py`
- **Commit:** e6a61ad (amended into RED commit), a59308f

**2. [Rule 2 - Missing Critical] RX thread _rx_running flag for clean shutdown**
- **Found during:** Task 2 implementation
- **Issue:** Plan described RX thread running "forever" with no stop mechanism. `close()` needs to signal the thread to stop cleanly, otherwise daemon thread has no way to exit gracefully.
- **Fix:** Added `self._rx_running = True` in `__init__`, checked in `_rx_loop` while loop, set to `False` in `close()`.
- **Files modified:** `src/qcai/transport.py`
- **Commit:** a59308f

**3. [Rule 1 - Spec Clarification] Plan behavior says "b'x'*126 produces 1 report" but math yields 2**
- **Found during:** Task 1 RED phase analysis
- **Issue:** Plan task behavior: `encode_message(10, b"x"*126) produces exactly 1 report (payload fits in one chunk with trailer)`. Math: 126+8=134 bytes > 126 CHUNK_SIZE, requires 2 reports.
- **Fix:** Test written with 118-byte payload (118+8=126 exactly 1 chunk) which IS correct per the wire format. Added an explanatory comment in the test. The 200-byte and 300-byte tests match the plan's math exactly.
- **Impact:** Plan spec had an arithmetic error; the implementation is correct.
- **Commit:** ad34038

## Threat Mitigations Implemented

All T-03 mitigations from the plan's threat register:

| ID | Mitigation |
|----|-----------|
| T-03-01 | FLAG_FIRST reset detection: `ValueError` raised in `decode_reports` |
| T-03-02 | `_rx_loop` body wrapped in `try/except Exception`; thread never dies on decode errors |
| T-03-03 | `_write_lock` acquired in `send()` before `IOHIDDeviceSetReport` |
| T-03-04 | Accepted — queue drained at session layer by `recv_queue_get`; daemon thread dies with process |

## Known Stubs

- `src/qcai/codec.py ProtobufCodec.encode`: still raises `NotImplementedError` — Plan 05 gate
- `src/qcai/session.py _handshake`: still 4-step only; step 5 (ModelRepo READ) in Plan 04
- `src/qcai/session.py _recv_message`: still uses old `transport.recv()` polling style — Plan 04 will update to `recv_queue_get()`

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes. The RX thread is internal to the transport layer and operates on the already-established USB trust boundary.

## Self-Check: PASSED

- src/qcai/framing.py exists: FOUND (decode_reports with FLAG_FIRST check, decode_single_report)
- src/qcai/transport.py exists: FOUND (_write_lock, _recv_queue Queue, _rx_loop, recv_queue_get)
- tests/test_framing.py exists: FOUND (18 tests)
- tests/test_transport.py exists: FOUND (11 tests)
- Commit ad34038 exists: FOUND
- Commit 663ba80 exists: FOUND
- Commit e6a61ad exists: FOUND
- Commit a59308f exists: FOUND
- `uv run pytest tests/test_framing.py -x -q` exits 0: PASS (18 tests)
- `uv run pytest tests/test_transport.py -x -q` exits 0: PASS (11 tests)
- `uv run pytest tests/ --ignore=tests/hardware -q` exits 0: PASS (32 tests)
- `from qcai.transport import HIDTransport, DeviceLostError` exits 0: PASS

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
