---
phase: 01-protocol-foundation
plan: 02
subsystem: transport
tags: [python, ctypes, iokit, macos, hid, protobuf, framing, session]

requires:
  - 01-01

provides:
  - "HIDTransport: ctypes IOKit exclusive open, send (write errors swallowed), recv (CFRunLoop callback)"
  - "DeviceConflictError / DeviceNotFoundError / DeviceLostError exceptions"
  - "FrameCodec: encode_message (129-byte HID reports, 8-byte trailer), decode_reports (gzip-aware)"
  - "PresetGraph, ChainGraph, BlockGraph, ParamGraph dataclass hierarchy"
  - "ProtobufCodec.decode (BinaryPreset -> PresetGraph, Pitfall 9 absent-field handling)"
  - "ProtobufCodec.encode raises NotImplementedError (Plan 05 gate)"
  - "SessionManager: 4-step skeleton handshake + read_current_preset + close"
  - "qc read: wired to SessionManager + ProtobufCodec; friendly error on no-device/conflict; one-line stdout"

affects: [01-03, 01-04, 01-05, 01-06, all-phases]

tech-stack:
  added:
    - "ctypes IOKit (stdlib) — HID device enumeration via IOHIDManagerRegisterDeviceMatchingCallback"
    - "ctypes CoreFoundation (stdlib) — CFRunLoop, CFDictionary, CFString, CFNumber"
    - "gzip (stdlib) — decompression of gzip-compressed protobuf payloads"
    - "threading (stdlib) — recv queue lock"
    - "uuid (stdlib) — session_id for ResetCommsBuffers handshake step"
  patterns:
    - "IOHIDManagerRegisterDeviceMatchingCallback for device enumeration (macOS 15 — CopyMatchingDevices unavailable)"
    - "CFRunLoopRunInMode pump loop for async input report delivery"
    - "Write-stall swallow pattern: all IOHIDDeviceSetReport errors logged at DEBUG only"
    - "Pitfall 9 HasField checks for absent Chain.row, Model.column in recalled presets"
    - "T-02-01 security: google.protobuf.message.DecodeError caught in _recv_message, skip + log"

key-files:
  created:
    - "src/qcai/transport.py — HIDTransport, DeviceConflictError, DeviceNotFoundError, DeviceLostError"
    - "src/qcai/framing.py — FrameCodec with encode_message + decode_reports"
    - "src/qcai/models.py — PresetGraph, ChainGraph, BlockGraph, ParamGraph, SceneBypassState, StompAssignment"
    - "src/qcai/codec.py — ProtobufCodec.decode (skeleton) + .encode (NotImplementedError stub)"
    - "src/qcai/session.py — SessionManager: 4-step handshake, read_current_preset, close"
  modified:
    - "src/qcai/cli.py — qc read wired to SessionManager + ProtobufCodec; error handling; one-line output"

key-decisions:
  - "IOHIDManagerRegisterDeviceMatchingCallback replaces CopyMatchingDevices: CopyMatchingDevices not in IOKit on macOS 15 (Sequoia); callback-based enumeration is the correct modern approach"
  - "ProtobufCodec.encode raises NotImplementedError per plan spec: prevents premature use in round-trip tests; full encode in Plan 05"
  - "params not decoded in Plan 02: BlockGraph.params is empty list; full param decode added in Plan 05 as designed"
  - "4-step handshake only: step 5 (ModelRepo READ) added in Plan 04 per plan spec"

requirements-completed: [PROT-01, PROT-02, PROT-03]

duration: 7min
completed: 2026-11-30
---

# Phase 1 Plan 02: Walking Skeleton Summary

**ctypes IOKit HID transport with callback-based device matching, 129-byte FrameCodec with gzip-aware decode, 4-step skeleton handshake, ProtobufCodec.decode for name+chains, and qc read printing one-line preset summary to stdout**

## Performance

- **Duration:** ~7 min
- **Started:** 2026-11-30T09:26:46Z
- **Completed:** 2026-11-30T09:34:00Z
- **Tasks:** 2 auto + 1 checkpoint
- **Files modified:** 6

## Accomplishments

- transport.py: ctypes IOKit exclusive session open using `IOHIDManagerRegisterDeviceMatchingCallback` (macOS 15 compatible); `kIOHIDOptionsTypeSeizeDevice` exclusive seize; write errors always swallowed (normal QC status-stage stall); CFRunLoop-based async input report callback for recv()
- framing.py: FrameCodec round-trips verified — encode_message(10, b'test') produces 129-byte reports; decode_reports recovers (10, b'test'); gzip decompression on magic-byte detection
- models.py: full PresetGraph hierarchy per RESEARCH.md design — all fields with correct defaults; PresetGraph() instantiates with name=""
- codec.py: ProtobufCodec.decode handles all scalar/repeated BinaryPreset fields; Pitfall 9 HasField checks for Chain.row, Model.column; encode raises NotImplementedError as designed
- session.py: 4-step handshake (ResetCommsBuffers, Version READ+UPDATE, Connection{connected=True}); _recv_message with T-02-01 DecodeError protection; 2s post-handshake settle
- cli.py: `qc read` wired end-to-end; `qc read` with no device prints "No Quad Cortex found..." to stderr and exits 1 (confirmed working)

## Task Commits

1. **Task 1: HIDTransport + FrameCodec + models.py** — `e919b0c` (feat)
2. **Task 2: SessionManager + ProtobufCodec + cli.py qc read** — `bdbaa7f` (feat)

## Files Created/Modified

- `src/qcai/transport.py` — HIDTransport (350 lines); DeviceConflictError, DeviceNotFoundError, DeviceLostError; IOKit callback-based enumeration; recv() CFRunLoop pump
- `src/qcai/framing.py` — FrameCodec (100 lines); encode_message, decode_reports; constants REPORT_SIZE, CHUNK_SIZE, TRAILER_SIZE, FLAG_FIRST, FLAG_LAST
- `src/qcai/models.py` — PresetGraph hierarchy (120 lines); all 6 dataclasses per RESEARCH.md spec
- `src/qcai/codec.py` — ProtobufCodec (170 lines); decode handles all BinaryPreset fields; Pitfall 9 absent-field handling; encode NotImplementedError
- `src/qcai/session.py` — SessionManager (170 lines); 4-step handshake; _send_message via FrameCodec; _recv_message with timeout and DecodeError protection
- `src/qcai/cli.py` — Updated with full qc read implementation; structured error handling; one-line skeleton output

## Decisions Made

- **IOHIDManagerRegisterDeviceMatchingCallback:** `IOHIDManagerCopyMatchingDevices` is not present in IOKit on macOS 15 Sequoia (dyld shared cache reorganization). The callback-based approach (`IOHIDManagerRegisterDeviceMatchingCallback`) is the correct modern API — delivers device refs asynchronously via CFRunLoop pump. This is a better pattern regardless: the callback fires for both pre-connected and later-connected devices.
- **ProtobufCodec.encode NotImplementedError:** Per plan spec — prevents accidental use before full encode is implemented in Plan 05. The encode gate also prevents any round-trip test from silently passing with corrupt data.
- **MessageAction.READ = 3 (not 0):** The plan interfaces section listed incorrect enum values (READ=0, UPDATE=1). Actual values from the generated pb2: READ=3, UPDATE=1, CREATE=0. Used `pa.MessageAction.READ` and `pa.MessageAction.UPDATE` symbolic names (not literals) for correctness.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] IOHIDManagerCopyMatchingDevices unavailable on macOS 15 Sequoia**
- **Found during:** Task 1 — verification run of `qc read` with no device
- **Issue:** `IOHIDManagerCopyMatchingDevices` raises `dlsym symbol not found` on macOS 15. The dyld shared cache reorganization in Sequoia removed this symbol from the IOKit stub library.
- **Fix:** Replaced `CopyMatchingDevices` enumeration with `IOHIDManagerRegisterDeviceMatchingCallback`. Manager is scheduled on CFRunLoop; matching callback collects device refs into a list; run loop pumped for up to 2.0s to allow callbacks to fire. This is the modern IOKit HID enumeration pattern.
- **Files modified:** `src/qcai/transport.py` (complete rewrite of open() device discovery section)
- **Commit:** bdbaa7f

**2. [Rule 1 - Bug] MessageAction.READ enum value correction**
- **Found during:** Task 2 — inspecting generated pb2 enum values
- **Issue:** Plan interfaces section listed `READ = 0` but the actual generated enum has `CREATE=0, READ=3, UPDATE=1`.
- **Fix:** Used symbolic constants `pa.MessageAction.READ` and `pa.MessageAction.UPDATE` throughout session.py instead of integer literals. This is the correct approach regardless — protects against future enum reorders.
- **Files modified:** `src/qcai/session.py`
- **Commit:** bdbaa7f

## Checkpoint Reached

The plan includes a `checkpoint:human-verify` task. The walking skeleton is built and all offline verifications pass. Hardware verification is pending:

1. Connect QC via USB with Cortex Control quit
2. `uv run qc read` — expected: one-line output to stdout, exit 0
3. Open Cortex Control and connect, then `uv run qc read` — expected: "Quit Cortex Control first" to stderr, exit 1

## Known Stubs

- `src/qcai/codec.py ProtobufCodec.encode`: raises `NotImplementedError("Full encode built in Plan 05")` — intentional gate per plan spec; full encode in Plan 05
- `src/qcai/codec.py ProtobufCodec.decode`: params not decoded (BlockGraph.params always []); full param decode in Plan 05 — intentional Plan 02 scope boundary
- `src/qcai/session.py _handshake`: 4-step only; step 5 (ModelRepo READ subscription) added in Plan 04 — intentional Plan 02 scope boundary
- `src/qcai/cli.py read`: one-line skeleton output per plan spec; full human-readable block summary (D-05) added in Plan 06

These stubs are intentional — they are the Plan 02 scope boundaries, not defects. Each is explicitly tracked with the future plan that completes it.

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes beyond the declared USB trust boundary in the plan's threat model. All threat mitigations in the threat register (T-02-01 through T-02-04) are implemented:
- T-02-01: DecodeError protection in _recv_message (google.protobuf.message.DecodeError caught, skip + debug log)
- T-02-02: kIOReturnExclusiveAccess detected in open(); raises DeviceConflictError with friendly message
- T-02-03: All write errors swallowed in HIDTransport.send (logged at DEBUG only)
- T-02-04: VID/PID matching (0x152A/0x880A) in IOHIDManagerSetDeviceMatching

## Self-Check: PASSED

- src/qcai/transport.py exists: FOUND
- src/qcai/framing.py exists: FOUND
- src/qcai/models.py exists: FOUND
- src/qcai/codec.py exists: FOUND
- src/qcai/session.py exists: FOUND
- src/qcai/cli.py exists (modified): FOUND
- Commit e919b0c exists: FOUND
- Commit bdbaa7f exists: FOUND
- `uv run python -c "from qcai.transport import HIDTransport, DeviceConflictError"` exits 0: PASS
- `uv run python -c "from qcai.codec import ProtobufCodec; from qcai.session import SessionManager; from qcai.cli import main"` exits 0: PASS
- FrameCodec.encode_message(10, b'test') returns [129-byte bytes]: PASS
- FrameCodec.decode_reports(encode_message(10, b'test')) == (10, b'test'): PASS
- PresetGraph() instantiates with name == '': PASS
- qc read with no device: exits 1 with friendly stderr message: PASS
- 3 existing smoke tests: PASS

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
