---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: in_progress
stopped_at: checkpoint:human-verify — Phase 1 gate (qc read + QCAI_HW_TEST=1 round-trip test)
last_updated: "2026-11-30T11:00:00.000Z"
last_activity: 2026-11-30 — Plan 01-06 complete (pending hw verify); _format_preset D-05, write_preset, round-trip test; 81 offline tests passing
progress:
  total_phases: 5
  completed_phases: 0
  total_plans: 1
  completed_plans: 6
  percent: 10
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-11-29)

**Core value:** You describe a sound or name an artist, and the system builds a complete, playable Quad Cortex preset — no manual dialing required.
**Current focus:** Phase 1 — Protocol Foundation

## Current Position

Phase: 1 of 5 (Protocol Foundation)
Plan: 6 of 6 in current phase (01-06 automated tasks complete — awaiting hardware verification checkpoint)
Status: checkpoint:human-verify — Phase 1 acceptance gate
Last activity: 2026-11-30 — Plan 01-06 complete (automated tasks); _format_preset (D-05), write_preset (D-04 alive() probe), hardware round-trip test; 81 offline tests passing

Progress: [█░░░░░░░░░] 10%

## Performance Metrics

**Velocity:**

- Total plans completed: 6
- Average duration: 11 min
- Total execution time: 68 min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1. Protocol Foundation | 6 | 68 min | 11 min |

**Recent Trend:**

- Last 6 plans: 01-01 (25 min), 01-02 (7 min), 01-03 (10 min), 01-04 (6 min), 01-05 (8 min), 01-06 (12 min)
- Trend: stable

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- Init: Build own USB-HID layer (ctypes IOKit, no third-party HID lib) — full control, no external community dependency
- Init: Playwright for Cortex Cloud (only viable path — no REST API)
- Init: Archetype plugins as first-class block types — AI must know their full parameter spaces
- 01-01: ctypes IOKit mandated — hid package excluded from pyproject.toml entirely (zero brew deps)
- 01-01: sys.path injection in proto/__init__.py — grpcio-tools generates bare imports; this is the standard fix
- 01-01: protobuf>=5.0,<8 ceiling confirmed with grpcio-tools 1.85.4 + protobuf 7.36.2
- 01-02: IOHIDManagerRegisterDeviceMatchingCallback replaces CopyMatchingDevices — macOS 15 Sequoia does not expose CopyMatchingDevices in the IOKit stub; callback-based enumeration is the correct modern approach
- 01-02: MessageAction.READ=3 (not 0) — plan interfaces section had incorrect enum value; symbolic constants used throughout
- 01-02: ProtobufCodec.encode raises NotImplementedError — gate preventing premature round-trip test use; full encode in Plan 05
- 01-03: DeviceLostError as queue sentinel pattern — RX thread puts error into queue; surfaced at recv_queue_get call site (not raised in RX thread)
- 01-03: queue.Queue replaces bare list for _recv_queue — thread-safe put/get without explicit locking; Queue.Empty on timeout is the natural protocol
- 01-03: ctypes mock test scaffolding — ctypes.c_void_p(0) required (not MagicMock) for globals used with ctypes.addressof()
- 01-04: SessionManager(transport=None) injection — optional transport for testability; real HIDTransport created if None
- 01-04: _MSG_CLASS_MAP dispatch dict — maps CortexMessageType → proto class; unknown types skipped (T-04-02)
- 01-04: threading.Event.wait(0.200) for KeepAlive — interruptible; stop_event.set() wakes it immediately (unlike time.sleep)
- 01-04: close() stop_event.set() before join — threading contract from RESEARCH.md; event signals loop exit cleanly
- 01-05: encode sets scalar fields only when non-default — round-trip-stable minimal wire bytes; no defaults injection (CLAUDE.md ProtobufCodec-is-pure)
- 01-05: decode_bytes as separate static method — separates I/O-adjacent bytes parsing from pure proto-to-graph decode(); decode() remains testable with synthetic BinaryPreset objects
- 01-05: scope=module for fake_binary_preset fixture — immutable proto object; avoids rebuilding per test
- 01-06: _format_preset as module-level pure function — no session/transport state; testable in isolation
- 01-06: write_preset wraps BinaryPreset in GridMessage — device expects proto field not raw bytes in GridMessage.preset
- 01-06: CortexMessageType.Grid = 1 confirmed from ProductionAutomation.proto — used as pa.CortexMessageType.Grid in _send_message
- 01-06: autouse module-level fixture for HW skip — pytest.skip(allow_module_level=True) in scope=module fixture is idiomatic for env-var gating

### Pending Todos

None yet.

### Blockers/Concerns

- Phase 2 readiness: Archetype parameter schemas (exact names/ranges for Cory Wong, Tim Henson, Plini, John Mayer as QC blocks) must be resolved via live device inspection during Phase 2
- Phase 4 readiness: Cortex Cloud Playwright selectors are fragile — plan for semantic selectors only (`data-testid`, `aria-label`) and adapter isolation

## Deferred Items

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| *(none)* | | | |

## Session Continuity

Last session: 2026-11-30T11:00:00.000Z
Stopped at: checkpoint:human-verify — Phase 1 gate (run qc read with QC connected; run QCAI_HW_TEST=1 pytest tests/hardware/test_round_trip.py -v)
Resume file: .planning/phases/01-protocol-foundation/01-06-PLAN.md (checkpoint — resume after hardware verification)
