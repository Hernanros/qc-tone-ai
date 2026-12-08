---
phase: 05-cli-integration
plan: 01
subsystem: cli
tags: [click, rich, sigint, usb-hid, session-lifecycle, tdd]

# Dependency graph
requires:
  - phase: 03-ai-generation
    provides: ToneDirector.generate, BlockPlanner.assemble, AIBankManager
  - phase: 04-cloud-push
    provides: SessionManager, write_preset, ProtobufCodec, cli.py structure
provides:
  - SessionManager.read_live_grid() alias fixing AttributeError on all writes
  - SIGINT-safe build command (outer try/except KeyboardInterrupt/finally)
  - Rich Progress spinner during LLM generation and block assembly
  - TimeoutError handling in connect phase with friendly stderr message
  - Seven TDD tests covering roundtrip, progress, SIGINT, timeout, alias
affects: [05-cli-integration, any future plan using qc build or qc push]

# Tech tracking
tech-stack:
  added: [rich.progress.Progress, SpinnerColumn, TextColumn (first use in codebase)]
  patterns:
    - SIGINT-safe USB session lifecycle (outer try/except KeyboardInterrupt/finally)
    - Rich Progress transient spinner with error capture outside with-block (Pitfall 3)
    - read_live_grid alias pattern for side-effect-free slot occupancy guard

key-files:
  created:
    - tests/test_cli_build.py
  modified:
    - src/qcai/session.py
    - src/qcai/cli.py

key-decisions:
  - "read_live_grid() is a pure alias for read_current_preset() — no behavior difference needed; write_preset() calls it to check slot occupancy"
  - "session=None before outer try; finally: if session is not None: session.close() — prevents spurious close() when KeyboardInterrupt fires during LLM generation before USB is opened"
  - "GenerationError/ValidationError captured inside Progress with-block, echoed after block exits — sys.exit() must never fire while spinner is live (Pitfall 3)"
  - "mark_used + D-08 summary placed after outer try/finally block — only reached on clean success path, never on error or Ctrl+C (T-03-13 preserved)"
  - "Exit code 130 for SIGINT (Unix convention 128+2); exit code 1 for all device/generation errors"

patterns-established:
  - "SIGINT-safe USB command: session=None; outer try; session=SessionManager(); connect; work; except KeyboardInterrupt: sys.exit(130); finally: if session: session.close()"
  - "Rich progress: wrap only slow steps (generate+assemble) in with Progress(transient=True); capture errors to locals; handle after with-block"

requirements-completed: [CLI-01, CLI-05]

# Metrics
duration: 35min
completed: 2026-12-08
---

# Phase 5 Plan 01: qc build CLI Integration Summary

**AttributeError-free `qc build` with Rich progress spinner, SIGINT-safe USB teardown (exit 130), and TimeoutError handling — delivered as a TDD cycle with 7 tests**

## Performance

- **Duration:** ~35 min
- **Started:** 2026-12-08T00:00Z (approx)
- **Completed:** 2026-12-08
- **Tasks:** 2 (TDD RED + GREEN)
- **Files modified:** 3 (session.py, cli.py, tests/test_cli_build.py new)

## Accomplishments

- Fixed critical `AttributeError: 'SessionManager' object has no attribute 'read_live_grid'` that blocked every `qc build` and `qc push` execution
- Restructured `build` command with outer `try/except KeyboardInterrupt/finally` so USB handle is always released on Ctrl+C (exit 130); generation-phase interrupts never open the session
- Added `rich.progress.Progress` transient spinner with "Generating..." and "Assembling..." steps; spinner clears before D-08 summary output
- Caught `TimeoutError` from `session.connect()` with friendly stderr message
- All 227 tests pass; 7 new tests cover the full behavior surface

## Task Commits

1. **Task 1: Failing tests for qc build (RED phase)** - `8add715` (test)
2. **Task 2: read_live_grid + SIGINT-safe build + Rich progress (GREEN)** - `02ed1e9` (feat)

## Files Created/Modified

- `tests/test_cli_build.py` — Seven TDD tests: roundtrip, Rich progress, SIGINT during connect/write/generate, connect TimeoutError, read_live_grid alias
- `src/qcai/session.py` — Added `read_live_grid()` after `read_current_preset()`, before `navigate_to_slot()` (line 510)
- `src/qcai/cli.py` — Added `from rich.progress import Progress, SpinnerColumn, TextColumn`; restructured build command with outer SIGINT-safe lifecycle, Rich progress, TimeoutError handler

## Decisions Made

- `read_live_grid()` is a pure alias (`return self.read_current_preset()`) — no distinct implementation needed; `write_preset()` uses it only to check slot occupancy via `current.name`
- `session = None` before outer try allows the outer `finally` to safely guard `session.close()` only when USB was actually opened — prevents double-free and spurious cleanup on generation-phase SIGINT
- Error handling for `GenerationError` and `ValidationError` moved OUTSIDE the `with Progress(...)` block per Pitfall 3 (sys.exit inside a live spinner corrupts terminal output)
- `mark_used` and D-08 summary remain AFTER the outer try/finally block — they only execute on the clean success path; any error or Ctrl+C exits before reaching them (T-03-13 preserved)

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None — all tests passed on first GREEN run.

## Threat Surface Scan

No new network endpoints, auth paths, or file access patterns introduced. Changes are within the CLI command boundary (stdin/stdout/USB). The threat mitigations in the plan's STRIDE register (T-05-01, T-05-02, T-05-03, T-05-04) are all implemented and covered by tests.

## Known Stubs

None — no hardcoded empty values, placeholder text, or unconnected data sources.

## Next Phase Readiness

- `qc build` is fully functional end-to-end (modulo device availability)
- `read_live_grid()` now also unblocks `qc push` (which calls `write_preset` → `read_live_grid` internally)
- Plan 05-02 (`qc read` and `qc push` SIGINT hardening) can proceed immediately — the SIGINT pattern established here applies directly to those commands

---
*Phase: 05-cli-integration*
*Completed: 2026-12-08*
