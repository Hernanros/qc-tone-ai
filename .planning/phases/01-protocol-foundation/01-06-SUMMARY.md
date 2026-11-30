---
phase: 01-protocol-foundation
plan: 06
subsystem: cli+session+hardware-test
tags: [python, cli, formatter, write-preset, hardware-test, phase-gate, d-05, prot-04, prot-05]

requires:
  - 01-05

provides:
  - "_format_preset(): pure function, PresetGraph → human-readable block summary (D-05)"
  - "cli.py read(): full multi-line formatted output replacing one-line skeleton"
  - "SessionManager.write_preset(): alive() probe + encode + GridMessage UPDATE send"
  - "tests/hardware/test_round_trip.py: phase-gate round-trip test (QCAI_HW_TEST=1 gate)"
  - "Phase 1 offline suite: 81 tests passing"

affects: [all-phases]

tech-stack:
  added: []
  patterns:
    - "_format_preset pure function: no transport, no I/O, no session — takes PresetGraph, returns str (D-05 + CLAUDE.md ProtobufCodec-is-pure analogue for CLI)"
    - "write_preset alive() probe first (D-04 / T-06-01): raises DeviceLostError if device gone"
    - "GridMessage(action=UPDATE, preset=bp) pattern: wraps re-parsed BinaryPreset for write"
    - "Hardware test module-level autouse fixture: skip entire module without QCAI_HW_TEST=1"
    - "No read-back after write_preset (Pitfall 4 / T-06-02 mitigation)"
    - "try/finally in hardware test: session.close() always called (T-06-03)"

key-files:
  modified:
    - "src/qcai/cli.py — added _format_preset() pure formatter; read() now uses full output"
    - "src/qcai/session.py — added write_preset() method with alive() probe + GridMessage send"
  created:
    - "tests/hardware/test_round_trip.py — phase gate round-trip integration test"

key-decisions:
  - "_format_preset as module-level private function (not method): pure function with no session/transport state; testable in isolation with uv run python -c"
  - "write_preset wraps re-parsed BinaryPreset (not raw bytes) in GridMessage: device expects BinaryPreset proto field, not raw bytes payload"
  - "CortexMessageType.Grid = 1 confirmed from ProductionAutomation.proto: used as integer literal in _send_message call (consistent with other _MSG_* constants)"
  - "Hardware test module-level autouse fixture for skip: pytest.skip(allow_module_level=True) in fixture is cleaner than pytest.importorskip for env-var gating"

requirements-completed: [PROT-01, PROT-02, PROT-03, PROT-04, PROT-05]

duration: 12min
completed: 2026-11-30
---

# Phase 1 Plan 06: CLI Formatter + Write Preset + Round-Trip Test Summary

**Full qc read human-readable block summary (D-05) with pure _format_preset(), write_preset() on SessionManager with alive() probe, and hardware phase-gate round-trip integration test; Phase 1 complete pending hardware verification**

## Performance

- **Duration:** ~12 min
- **Completed:** 2026-11-30
- **Tasks:** 2 auto + 1 checkpoint
- **Files modified:** 2 (cli.py, session.py), 1 created (test_round_trip.py)

## Accomplishments

- cli.py: `_format_preset(graph: PresetGraph) -> str` — pure function building multi-line block summary: header line (preset name), metadata line (tempo/vol/default scene label), horizontal rule (─×50), per-chain Row/Col block table with 1-based row numbers and `0x{hash:08X}` format, blank line, Scenes A–H footer with "—" for empty labels, optional Stomps line
- cli.py: `read()` command updated to call `_format_preset(graph)` and `click.echo()` the result — replaces one-line skeleton from Plan 02
- session.py: `write_preset(graph)` — calls `self.alive()` first (D-04/T-06-01); raises `DeviceLostError` if False; encodes via `ProtobufCodec.encode(graph)`; wraps in `GridMessage(action=UPDATE, preset=bp)`; calls `self._send_message(CortexMessageType.Grid, grid_msg)`; no read-back (Pitfall 4/T-06-02)
- tests/hardware/test_round_trip.py: `test_round_trip_no_corruption` — connect → read_current_preset → record original name/chain/block counts → decode → encode → FromString (must not raise) → assert name/chains/blocks preserved → write_preset (no read-back) → close in try/finally

## Task Commits

1. **Task 1** — `5ea1be9` — `feat(01-06): add _format_preset (D-05) + write_preset on SessionManager`
2. **Task 2** — `7bfb9aa` — `feat(01-06): add hardware round-trip integration test (phase gate)`

## Files Created/Modified

- `src/qcai/cli.py` — _format_preset() pure formatter + read() uses full output
- `src/qcai/session.py` — write_preset() with alive() probe, GridMessage send
- `tests/hardware/test_round_trip.py` — phase gate round-trip test (new file)

## Decisions Made

- **_format_preset as module-level private function:** Pure function with no session or transport state. Testable directly via `uv run python -c "from qcai.cli import _format_preset; ..."`. Consistent with CLAUDE.md's layer separation principle.
- **write_preset wraps BinaryPreset in GridMessage:** Device expects `GridMessage.preset` to be a `BinaryPreset` proto field. The encode() output (raw bytes) must be ParseFromString'd into a BinaryPreset first, then placed in the GridMessage.
- **CortexMessageType.Grid = 1:** Confirmed from ProductionAutomation.proto enum. Passed as `pa.CortexMessageType.Grid` integer to `_send_message`, consistent with the other `_MSG_*` constants in session.py.
- **autouse module-level fixture for HW skip:** `pytest.skip(allow_module_level=True)` inside a `scope="module", autouse=True` fixture is the idiomatic pytest pattern for env-var-gated test modules. Cleaner than a module-level `if` guard.

## Deviations from Plan

None — plan executed exactly as written.

## Threat Mitigations Implemented

| ID | Mitigation |
|----|-----------|
| T-06-01 | alive() called first in write_preset; raises DeviceLostError if device unresponsive |
| T-06-02 | test_round_trip_no_corruption does NOT call read_current_preset after write_preset; uses re-encoding verification instead |
| T-06-03 | try/finally in test_round_trip_no_corruption ensures session.close() called even on assertion failure |

## Checkpoint: Human Verify Required

This plan ends at a `checkpoint:human-verify` (Phase 1 acceptance gate). The automated tasks are complete. The user must run the following checks with a connected Quad Cortex:

1. `uv run qc read` — verify multi-line formatted output (preset name, Row/Col blocks, Scenes footer)
2. Cortex Control open → `uv run qc read` — verify "Quit Cortex Control first" on stderr, non-zero exit
3. Session hold — verify no drop during read + close cycle (KeepAlive fires)
4. `QCAI_HW_TEST=1 uv run pytest tests/hardware/test_round_trip.py -v` — verify PASSED

Minimum to pass: Check 1 (formatted output) + Check 4 (round-trip test passes).

## Known Stubs

None — all Phase 1 deliverables implemented. Block names still show as `0x{hash:08X}` hex (BlockCatalog lookup is Phase 2, as documented throughout).

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes at trust boundaries.

## Self-Check: PASSED

- src/qcai/cli.py _format_preset exists: FOUND
- src/qcai/session.py write_preset exists: FOUND
- tests/hardware/test_round_trip.py exists: FOUND
- Commit 5ea1be9 exists: FOUND
- Commit 7bfb9aa exists: FOUND
- `uv run python -c "from qcai.cli import _format_preset; ..." formatter test: PASS (formatter OK printed, all 4 assertions passed)
- `uv run pytest tests/hardware/test_round_trip.py -v` without QCAI_HW_TEST=1: SKIPPED (not ERROR)
- `uv run pytest tests/ -x -q --ignore=tests/hardware` exits 0: PASS (81 tests)
- write_preset calls alive() before writing: PASS (code inspection confirmed)
- _format_preset is pure (no imports of session/transport): PASS

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
