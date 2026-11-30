---
phase: 02-knowledge-base
plan: 01
subsystem: database
tags: [sqlite, errors, dataclasses, xml, pytest, stubs]

requires:
  - phase: 01-protocol-foundation
    provides: "transport, session, codec, models.py dataclass style"

provides:
  - "BlockNotFoundError(KeyError), ArtistNotFoundError(KeyError), CatalogVersionError(RuntimeError), CatalogParseError(ValueError) in src/qcai/errors.py"
  - "ParamSpec, CatalogEntry (with from_row classmethod), ArtistProfile dataclasses appended to src/qcai/models.py"
  - "Wave 0 test stubs: test_catalog.py, test_catalog_parser.py, test_artists.py with module-level skip guards"
  - "tests/fixtures/model_repo_mini.xml: 10-entry synthetic ModelRepo.xml with all required categories, clones, symbolic bound, 4 Archetype entries"
  - "tests/hardware/test_catalog_hw.py: QCAI_HW_TEST-gated integration test skeleton"

affects:
  - "02-02-catalog-parser (uses CatalogEntry, ParamSpec, CatalogParseError)"
  - "02-03-catalog (uses BlockNotFoundError, CatalogEntry, CatalogVersionError)"
  - "02-04-artists (uses ArtistNotFoundError, ArtistProfile)"
  - "02-05-session-integration (uses all errors + models from this plan)"

tech-stack:
  added: []
  patterns:
    - "typed exceptions inherit KeyError for lookup failures (not RuntimeError) — consistent with Python mapping convention"
    - "CatalogEntry.from_row classmethod bridges sqlite3.Row to dataclass; always casts block_hash via int()"
    - "module-level skip guard pattern: try/except import, pytestmark = pytest.mark.skipif(!available)"
    - "gzip+tar fixture wrapper: io.BytesIO + tarfile.open(mode='w:gz') produces mini_payload bytes"
    - "QCAI_HW_TEST gate: scope=module autouse fixture with pytest.skip(allow_module_level=True)"

key-files:
  created:
    - src/qcai/errors.py
    - tests/fixtures/model_repo_mini.xml
    - tests/hardware/test_catalog_hw.py
    - tests/test_artists.py
    - tests/test_catalog.py
    - tests/test_catalog_parser.py
  modified:
    - src/qcai/models.py

key-decisions:
  - "02-01: BlockNotFoundError and ArtistNotFoundError inherit KeyError (not RuntimeError) — consistent with Python mapping/dict convention; allows callers to use except KeyError generically"
  - "02-01: CatalogEntry.from_row casts block_hash via int(row['block_hash']) — protobuf uint32 safety per RESEARCH.md Pitfall 6"
  - "02-01: Wave 0 test stubs use module-level pytestmark skipif guard (not per-test) — cleaner collection output; stubs skip as a unit, not individually erroring"
  - "02-01: mini_payload fixture in test_catalog.py uses gzip+tar wrapping matching parse_model_repo_payload expected format — ready for plan 02-02 green phase"
  - "02-01: test_catalog_hw.py imports BlockCatalog with try/except fallback to None — allows hardware skeleton to be collected and skipped even before plan 02-03 ships"

patterns-established:
  - "Module-level skip guard: wrap future imports in try/except; set pytestmark.skipif on !available flag"
  - "Fixture XML creation: tests/fixtures/ directory for static data fixtures; model_repo_mini.xml serves all offline tests"

requirements-completed:
  - KB-01
  - KB-02
  - KB-03
  - KB-04
  - KB-05
  - KB-06

duration: 10min
completed: 2026-11-30
---

# Phase 2 Plan 01: Wave 0 Foundation Summary

**Typed exception hierarchy (errors.py), three knowledge-base dataclasses (ParamSpec, CatalogEntry with from_row, ArtistProfile), failing Wave 0 test stubs, synthetic ModelRepo.xml fixture with clone/symbolic-bound/Archetype entries, and QCAI_HW_TEST-gated hardware skeleton**

## Performance

- **Duration:** ~10 min
- **Started:** 2026-11-30T13:00:00Z
- **Completed:** 2026-11-30T13:06:09Z
- **Tasks:** 2
- **Files modified:** 7 (1 modified, 6 created)

## Accomplishments

- Created src/qcai/errors.py with four typed exceptions establishing the knowledge-base error contract for plans 02-02 through 02-05
- Appended ParamSpec, CatalogEntry (with from_row classmethod), and ArtistProfile dataclasses to models.py following existing dataclass conventions; CatalogEntry.from_row handles uint32 block_hash safety
- Created 6 test/fixture files: 3 stub test files with module-level skip guards, model_repo_mini.xml with all required XML structure, and hardware test skeleton; all 81 existing tests still green, 11 new stubs skip cleanly

## Task Commits

Each task was committed atomically:

1. **Task 1: errors.py + models.py dataclasses** - `be96014` (feat)
2. **Task 2: Test stubs, fixture XML, hardware skeleton** - `058c2ca` (feat)

**Plan metadata:** *(pending — this commit)*

## Files Created/Modified

- `src/qcai/errors.py` - Four typed exception classes for knowledge-base layer
- `src/qcai/models.py` - Three new dataclasses appended: ParamSpec, CatalogEntry, ArtistProfile
- `tests/fixtures/model_repo_mini.xml` - 10-entry synthetic ModelRepo.xml for offline tests
- `tests/test_catalog.py` - Wave 0 stubs: TestCatalogSeed, TestCatalogLookup, TestArchetypeBlocks
- `tests/test_catalog_parser.py` - Wave 0 stubs: TestCloneResolution, TestSymbolicBounds
- `tests/test_artists.py` - Wave 0 stub: TestArtistProfileCoverage
- `tests/hardware/test_catalog_hw.py` - QCAI_HW_TEST-gated integration skeleton

## Decisions Made

- BlockNotFoundError and ArtistNotFoundError inherit KeyError (not RuntimeError) for Python mapping convention consistency
- Module-level skip guard uses pytestmark (not per-test) so stubs skip as a unit without cluttering collection output
- Hardware test imports BlockCatalog with try/except fallback so the file is collectable and skippable before plan 02-03 ships

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- errors.py and models.py dataclasses are the shared interface contract for all Wave 1 plans (02-02 through 02-05)
- test_catalog.py stub fixtures (mini_payload, tmp_catalog, seeded_catalog) are wired and ready for plan 02-03's GREEN phase
- test_catalog_parser.py stub fixtures (mini_payload_with_clones, mini_payload_with_symbolic_bounds) are ready for plan 02-02's GREEN phase
- model_repo_mini.xml has clone (id=2002 clones=2001), symbolic bound (MIN_EQ_DB), and all 4 Archetype entries confirmed

## Self-Check

- [x] src/qcai/errors.py exists: `uv run python -c "from qcai.errors import BlockNotFoundError"` exits 0
- [x] src/qcai/models.py has ParamSpec, CatalogEntry, ArtistProfile importable
- [x] tests/fixtures/model_repo_mini.xml is valid XML with clones, MIN_EQ_DB, 4 Archetype entries
- [x] tests/hardware/test_catalog_hw.py skips cleanly with SKIPPED (not ERROR) when QCAI_HW_TEST unset
- [x] 81 existing tests still green; 11 new stubs skip cleanly (81 passed, 11 skipped)
- [x] Commits be96014, 058c2ca exist in git log

---
*Phase: 02-knowledge-base*
*Completed: 2026-11-30*
