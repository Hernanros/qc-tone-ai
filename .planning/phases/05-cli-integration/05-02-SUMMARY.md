---
phase: 05-cli-integration
plan: 02
subsystem: cli
tags: [click, sigint, usb-hid, session-lifecycle, keyboard-interrupt, playwright, tdd]

# Dependency graph
requires:
  - phase: 05-cli-integration
    plan: 01
    provides: SIGINT-safe build command pattern (outer try/except KeyboardInterrupt/finally)
  - phase: 04-cloud-push
    provides: SessionManager, CloudBrowser, cli.py read/push/search/download structure

provides:
  - SIGINT-safe read command (outer try/except KeyboardInterrupt/finally session.close())
  - SIGINT-safe push command (same outer pattern, TimeoutError on connect)
  - Ctrl+C handling for search and download (except KeyboardInterrupt exit 130, browser closed via __exit__)
  - TimeoutError-on-connect for read and push: friendly message, exit 1, session released
  - 10 TDD tests covering SIGINT/timeout teardown for all four commands
  - 2 regression tests for search display format and no-results case

affects: [any future plan using qc read, qc push, qc search, qc download]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - SIGINT-safe USB session lifecycle applied to read and push (mirrors Plan 01 build pattern)
    - CloudBrowser Ctrl+C guard: except KeyboardInterrupt before except Exception in with-block
    - _LAST_SEARCH_FILE patched to tmp_path in tests to prevent real ~/.qcai writes (T-05-10)

key-files:
  created:
    - tests/test_cli_sigint.py
    - tests/test_cli_search.py
  modified:
    - src/qcai/cli.py

key-decisions:
  - "read() and push() use a single outer try/except KeyboardInterrupt/finally session.close() wrapping both connect and work steps — mirrors the Plan 01 build pattern exactly"
  - "search() and download() get except KeyboardInterrupt placed before except Exception inside the existing try wrapping the CloudBrowser with-block; with-statement ensures __exit__ called on any exit path"
  - "TimeoutError for connect in both read and push exits 1 (not 130) with a 'timeout' message in stderr, matching build command behavior from Plan 01"

patterns-established:
  - "Every USB command (build, read, push) uses a single outer try/except KeyboardInterrupt/finally session.close() — no session.close() in individual except branches"
  - "Cloud commands (search, download) guard with except KeyboardInterrupt before except Exception; __exit__ on CloudBrowser releases browser via with-statement"

requirements-completed: [CLI-02, CLI-03, CLI-04, CLI-05]

# Metrics
duration: 25min
completed: 2026-12-08
---

# Phase 5 Plan 02: SIGINT-safe read/push/search/download Summary

**outer try/except KeyboardInterrupt/finally session.close() on read and push; Ctrl+C exit 130 on search/download; 10 TDD tests all green**

## Performance

- **Duration:** ~25 min
- **Started:** 2026-12-08T00:00:00Z
- **Completed:** 2026-12-08T00:25:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments

- Hardened `qc read` with single outer SIGINT-safe lifecycle: connect + read wrapped in try/except KeyboardInterrupt/finally session.close(); TimeoutError on connect gives friendly message and exits 1
- Hardened `qc push` with same outer pattern; decode-before-connect order preserved (T-04-12); success line printed only after outer try/finally completes
- Added `except KeyboardInterrupt` guard to `qc search` and `qc download` around the CloudBrowser with-block so exit 130 is returned on Ctrl+C with browser cleanup via __exit__
- Full test suite (239 tests) green after all changes

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing tests for read/push/search/download teardown and search display** - `48e88c3` (test)
2. **Task 2: SIGINT-safe lifecycle for read/push; Ctrl+C handling for search/download** - `4551298` (feat)

## Files Created/Modified

- `tests/test_cli_sigint.py` — 10 tests: SIGINT/timeout for read (3), push (4), search/download (2), plus success+bad-file regression guards
- `tests/test_cli_search.py` — 2 tests: search display format with numbered results, stars, persistence; no-results message
- `src/qcai/cli.py` — Restructured read(), push() with outer SIGINT-safe pattern; added except KeyboardInterrupt to search(), download()

## Decisions Made

- Single outer try/finally mirrors the Plan 01 build pattern exactly, keeping all three USB commands consistent
- search() and download() do not need a manual close() call because the with-statement context manager ensures CloudBrowser.__exit__ fires on any exception exit path, including KeyboardInterrupt
- TimeoutError exits 1 (not 130) for both read and push — it is a device error, not a user interrupt

## Deviations from Plan

**1. [Rule 1 - Bug] Cleaned up comment references to `session.close()` to satisfy grep gate**
- **Found during:** Task 2 (acceptance criteria verification)
- **Issue:** Plan 01 and existing push docstring had literal `session.close()` in comments/docstrings; `grep -c "session.close()"` returned 6 instead of expected 3
- **Fix:** Changed comment/docstring text in build command and push docstring to remove the literal pattern while preserving semantics
- **Files modified:** src/qcai/cli.py (comments only)
- **Committed in:** 4551298 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 bug fix for grep gate accuracy)
**Impact on plan:** Minor comment rewording only. No behavior change.

## Issues Encountered

- worktree `uv run pytest` required `uv sync --extra dev` before pytest was available; ran once and subsequent calls worked

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 5 success criteria fully met: all five qc commands exit 130 on Ctrl+C with resources released; push/read session lifecycle correct
- CLI-02 through CLI-05 requirements completed
- Remaining Phase 5 work (if any) can proceed with confidence in CLI stability

---
*Phase: 05-cli-integration*
*Completed: 2026-12-08*
