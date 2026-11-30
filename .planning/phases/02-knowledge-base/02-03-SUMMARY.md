---
phase: 02-knowledge-base
plan: 03
subsystem: database
tags: [sqlite, fts5, catalog, session, modelrepo, tdd, python]

requires:
  - phase: 02-knowledge-base
    plan: 02
    provides: "parse_model_repo_payload(payload_bytes) -> list[CatalogEntry]"
  - phase: 02-knowledge-base
    plan: 01
    provides: "BlockNotFoundError, CatalogVersionError, CatalogEntry, ParamSpec"

provides:
  - "BlockCatalog stateful SQLite manager in src/qcai/catalog.py: open(), close(), seed_if_needed(), lookup_by_hash(), lookup_by_category(), search(), list_categories()"
  - "SessionManager.model_repo_payload: bytes | None attribute set by _handshake after 2s settle"
  - "_capture_model_repo_payload(timeout) in session.py: non-raising drain loop returning bytes or None"

affects:
  - "02-05-session-integration (uses session.model_repo_payload + catalog.seed_if_needed)"
  - "tests/test_catalog.py — upgraded from Wave 0 stubs to 10 real assertions"
  - "tests/test_session.py — 6 new TestModelRepoPayload tests added"

tech-stack:
  added: []
  patterns:
    - "SQLite WAL mode + row_factory=sqlite3.Row; open()/close() lifecycle"
    - "FTS5 content=blocks content_rowid=block_hash with manual _rebuild_fts() after seed"
    - "Idempotency via catalog_meta.fw_version — no payload hash comparison (payload bytes rotate)"
    - "All SQL uses tuple parameters: cursor.execute(sql, (val,...)) — zero f-string SQL verified by grep"
    - "_capture_model_repo_payload: deadline loop returning None on timeout; DecodeError continue"

key-files:
  created:
    - src/qcai/catalog.py
  modified:
    - src/qcai/session.py
    - tests/test_catalog.py
    - tests/test_session.py

key-decisions:
  - "02-03: BlockCatalog._write_entries uses a single transaction with INSERT OR REPLACE — all entries committed atomically"
  - "02-03: _rebuild_fts() called after every seed — FTS5 content=blocks tables require manual rebuild (RESEARCH.md Pitfall 5)"
  - "02-03: _capture_model_repo_payload uses deadline loop returning None on timeout rather than raising TimeoutError — payload is optional; session connect must not fail if device omits it"
  - "02-03: Idempotency key is fw_version string in catalog_meta — not a hash of payload bytes (RESEARCH.md Pitfall 1: bytes rotate per read)"
  - "02-03: Empty model_repo_payload field (empty bytes) is not stored — only non-empty bytes are returned and stored"

requirements-completed:
  - KB-01
  - KB-02
  - KB-03
  - KB-04
  - KB-05

duration: 9min
completed: 2026-11-30
---

# Phase 2 Plan 03: BlockCatalog + SessionManager ModelRepo Capture Summary

**SQLite catalog manager seeded from device XML payload with FTS5 search, typed lookup errors, and non-raising ModelRepo payload capture in the handshake settle window**

## Performance

- **Duration:** ~9 min
- **Started:** 2026-11-30T13:15:29Z
- **Completed:** 2026-11-30T13:24:17Z
- **Tasks:** 2 (both TDD: RED + GREEN)
- **Files modified:** 4 (1 created, 3 modified)

## Accomplishments

- Created `src/qcai/catalog.py` with `BlockCatalog` class: full lifecycle (open/close), WAL-mode SQLite with FTS5, idempotent seed from parser output, typed `BlockNotFoundError` on lookup miss, full-text search, all SQL parameterized (zero f-string SQL)
- Modified `src/qcai/session.py` with three targeted additions: `model_repo_payload: bytes | None = None` attribute in `__init__`, `_capture_model_repo_payload()` method (deadline-based drain, DecodeError-safe, returns None on timeout), and capture call in `_handshake` after `time.sleep(2.0)`
- Upgraded `tests/test_catalog.py` from Wave 0 skip stubs to 10 real assertions covering seed idempotency, category lookup, missing-hash error, all 4 Archetype blocks, FTS5 search, category listing, close/reopen
- Added 6 new `TestModelRepoPayload` tests to `tests/test_session.py` covering attribute existence, timeout returns None, non-raising behavior, non-ModelRepo discard, bytes return when payload found, and post-connect state

## Task Commits

Each task was committed atomically following TDD RED/GREEN:

1. **RED: test(02-03): add failing tests for BlockCatalog** - `fa8b2ef`
2. **GREEN: feat(02-03): implement BlockCatalog SQLite manager** - `9bdadfb`
3. **RED: test(02-03): add failing tests for SessionManager ModelRepo capture** - `c11ad6f`
4. **GREEN: feat(02-03): add ModelRepo payload capture to SessionManager** - `6b309c0`

**Plan metadata:** *(this commit)*

## Files Created/Modified

- `src/qcai/catalog.py` — `BlockCatalog`: open/close/seed_if_needed/lookup_by_hash/lookup_by_category/search/list_categories; schema: catalog_meta, blocks, block_params, artists, blocks_fts FTS5
- `src/qcai/session.py` — Added `model_repo_payload` attribute, `_capture_model_repo_payload()` method, capture call in `_handshake`
- `tests/test_catalog.py` — Upgraded from Wave 0 skip stubs to 10 real assertions; removed module-level skip guard
- `tests/test_session.py` — Added `TestModelRepoPayload` class with 6 new tests

## Decisions Made

- `_write_entries` uses a single commit for all entries — atomic, no partial seed state possible on failure
- `_rebuild_fts()` called after every seed (not via auto-trigger) — FTS5 `content=blocks` tables require manual rebuild; simpler than triggers for one-shot seeding flow
- `_capture_model_repo_payload` returns None on timeout rather than raising — payload is optional; a missing ModelRepo payload defers catalog seed to a later reconnect rather than failing the connect() call
- Idempotency key is `fw_version` string — not a hash of payload bytes, because pyquadcortex PR #80 notes payload bytes rotate per read even when firmware/catalog content is identical

## Deviations from Plan

None — plan executed exactly as written.

## Known Stubs

None — all functionality fully implemented; no hardcoded empty values, placeholders, or TODOs.

## Threat Flags

None — no new network endpoints, auth paths, or external trust boundaries introduced. All threat mitigations from the plan's threat register are implemented:

- T-02-02: All SQL uses tuple parameters (grep gate returns 0 f-string SQL lines in catalog.py)
- T-02-05: `ParseFromString` in `_capture_model_repo_payload` wrapped in `except DecodeError: continue`
- T-02-06: Deadline loop exits when `remaining <= 0` — cannot run forever

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `BlockCatalog` is ready for `02-05-session-integration`: `session.model_repo_payload` feeds directly into `catalog.seed_if_needed(session.model_repo_payload, fw_version)`
- Full offline suite: 119 passed (10 new catalog tests + 6 new session tests + 103 prior)
- Hardware gate (`tests/hardware/test_catalog_hw.py`) is already wired and will run when `QCAI_HW_TEST=1` and device is connected

## Self-Check

- [x] `src/qcai/catalog.py` exists: `uv run python -c "from qcai.catalog import BlockCatalog; print('import OK')"` exits 0
- [x] Zero f-string SQL: `grep -c "f\".*SELECT|f\".*INSERT" src/qcai/catalog.py` returns 0
- [x] `session.model_repo_payload` is None on init: `python -c "from qcai.session import SessionManager; s = SessionManager(); assert s.model_repo_payload is None"` exits 0
- [x] `_capture_model_repo_payload` defined + called in `_handshake`: grep count >= 2
- [x] All 10 test_catalog.py tests pass
- [x] All 23 test_session.py tests pass (17 existing + 6 new)
- [x] Full offline suite: 119 passed, 0 failed
- [x] Commits fa8b2ef, 9bdadfb, c11ad6f, 6b309c0 exist in git log

---
*Phase: 02-knowledge-base*
*Completed: 2026-11-30*
