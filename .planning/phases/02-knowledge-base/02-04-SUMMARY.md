---
phase: 02-knowledge-base
plan: 04
subsystem: database
tags: [sqlite, json, artist-profiles, dataclasses, tdd]

requires:
  - phase: 02-knowledge-base
    plan: 01
    provides: "ArtistProfile dataclass, ArtistNotFoundError, test_artists.py Wave 0 stubs"

provides:
  - "src/qcai/data/artists.json: 15 authored artist profiles covering all 5 tone categories"
  - "src/qcai/data/__init__.py: package marker"
  - "src/qcai/artists.py: ArtistProfiles stateful manager — open(), close(), lookup(), search_by_name(), list_all()"

affects:
  - "02-05-session-integration (uses ArtistProfiles for catalog + profiles integration)"
  - "03-ai-layer (uses ArtistProfiles.lookup() for tone vocabulary in preset generation)"

tech-stack:
  added: []
  patterns:
    - "Built-in data loaded at module import time via json.loads(_DATA_FILE.read_text()) — no runtime I/O on lookup"
    - "INSERT OR IGNORE seeding pattern — open() is fully idempotent; second call seeds 0 new rows"
    - "Parameterized LIKE query for search_by_name: cursor.execute(sql, (f'%{partial}%',)) — SQL keyword injection impossible"
    - "style_json column stores full ArtistProfile dict as JSON blob; ArtistProfile(**json.loads(row['style_json'])) reconstructs on read"

key-files:
  created:
    - src/qcai/data/__init__.py
    - src/qcai/data/artists.json
    - src/qcai/artists.py
  modified:
    - tests/test_artists.py

key-decisions:
  - "02-04: Built-in artist data loaded at import time (not lazily) — avoids file I/O on every lookup; 15-entry JSON is small enough that import-time cost is negligible"
  - "02-04: style_json stores full profile dict as JSON blob — preserves all ArtistProfile fields including lists and optional fields without schema migration costs"
  - "02-04: ArtistProfiles uses same SQLite connection lifecycle as BlockCatalog (open/close pattern from session.py) — consistent resource management across Knowledge layer"

patterns-established:
  - "Module-level data load: _DATA_FILE = Path(__file__).parent / 'data' / 'artists.json'; _BUILT_IN_ARTISTS = json.loads(_DATA_FILE.read_text()) — load authored data at import time"
  - "Idempotent seed: INSERT OR IGNORE with parameterized tuple — safe to call open() multiple times on the same db path"

requirements-completed:
  - KB-06

duration: 8min
completed: 2026-11-30
---

# Phase 2 Plan 04: ArtistProfiles Summary

**SQLite-backed ArtistProfiles manager with 15 authored profiles in artists.json covering all 5 tone categories (clean, crunch, high-gain, ambient, funk-rb); INSERT OR IGNORE idempotent seeding; lookup raises ArtistNotFoundError on miss**

## Performance

- **Duration:** ~8 min
- **Started:** 2026-11-30T13:07:00Z
- **Completed:** 2026-11-30T13:15:29Z
- **Tasks:** 2
- **Files modified:** 4 (3 created, 1 modified)

## Accomplishments

- Authored src/qcai/data/artists.json with 15 artist profiles covering all 5 required tone categories; 4 Archetype owners (cory-wong, tim-henson, plini, john-mayer) have preferred_archetype linked; all profiles have the full 10-field ArtistProfile schema
- Implemented src/qcai/artists.py: ArtistProfiles manager with open/close lifecycle, INSERT OR IGNORE idempotent seeding from built-in JSON loaded at import time, typed-error lookup, LIKE search, and list_all
- Expanded test_artists.py from 2 placeholder skip stubs to 7 behavioral tests covering coverage, lookup, idempotency, search, field completeness, and Archetype owner linking; all 7 pass

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): tests for ArtistProfiles** - `b017d7c` (test)
2. **Task 1 (GREEN): artists.json + __init__.py** - `943a7ef` (feat)
3. **Task 2 (GREEN): artists.py implementation** - `33a25b3` (feat)

**Plan metadata:** *(this commit)*

## Files Created/Modified

- `src/qcai/data/__init__.py` - Empty package marker for the data package
- `src/qcai/data/artists.json` - 15 authored artist profiles, all 5 tone categories, 10-field schema
- `src/qcai/artists.py` - ArtistProfiles stateful SQLite manager with open/close/lookup/search_by_name/list_all
- `tests/test_artists.py` - 7 behavioral tests (expanded from 2 placeholder skips)

## Decisions Made

- Built-in artist data loaded at module import time via `json.loads(_DATA_FILE.read_text())` — no runtime file I/O on every lookup; 15-entry JSON is small
- style_json column stores full ArtistProfile dict as a JSON blob — avoids column-per-field schema; ArtistProfile is reconstructed via `ArtistProfile(**json.loads(row["style_json"]))` on each read
- ArtistProfiles follows the same SQLite open/close lifecycle as BlockCatalog (from session.py pattern) — consistent Knowledge layer resource management

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- ArtistProfiles.lookup() and list_all() are ready for Phase 3 (AI layer) to use as tone vocabulary
- artists.json and artists.py are entirely offline — no device dependency; ready for Phase 3 planning immediately
- Plan 02-05 (session integration / hardware gate) can proceed; it uses both BlockCatalog (plan 02-03) and ArtistProfiles (this plan)

## Self-Check

- [x] src/qcai/data/artists.json exists and has 15 profiles with all 5 tone categories
- [x] src/qcai/data/__init__.py exists
- [x] src/qcai/artists.py imports cleanly: `uv run python -c "from qcai.artists import ArtistProfiles"` exits 0
- [x] No f-string SQL: grep returns 0
- [x] INSERT OR IGNORE present: grep returns >= 1
- [x] uv run pytest tests/test_artists.py -x — 7 passed
- [x] uv run pytest tests/ -x -q --ignore=tests/hardware — 103 passed, 7 skipped
- [x] Commits b017d7c, 943a7ef, 33a25b3 exist in git log

---
*Phase: 02-knowledge-base*
*Completed: 2026-11-30*
