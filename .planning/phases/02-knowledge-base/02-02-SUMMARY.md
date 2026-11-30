---
phase: 02-knowledge-base
plan: 02
subsystem: database
tags: [xml, gzip, tarfile, catalog, sqlite, python, TDD]

requires:
  - phase: 02-knowledge-base
    plan: 01
    provides: "CatalogEntry, ParamSpec dataclasses; CatalogParseError; model_repo_mini.xml fixture; test_catalog_parser.py stubs"

provides:
  - "parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry] in src/qcai/catalog_parser.py (pure, no I/O)"
  - "Two-pass clone resolution: child models inherit parent params before applying overrides"
  - "Symbolic bounds: _parse_float_or_none returns (None, symbolic_name) on ValueError"
  - "Payload size guard: > 2 MB raises CatalogParseError before decompression"
  - "Archetype detection: names containing 'Cory Wong', 'Tim Henson', 'Plini', 'John Mayer' produce is_archetype=True"
  - "15 test cases covering clone resolution, symbolic bounds, archetype detection, error handling, full parse"

affects:
  - "02-03-catalog (BlockCatalog.seed_if_needed calls parse_model_repo_payload)"
  - "02-05-session-integration (session captures payload; catalog seeder calls parser)"

tech-stack:
  added: []
  patterns:
    - "Pure module-level function pattern (no class): mirrors codec.py's ProtobufCodec static methods"
    - "Two-pass XML parse: Pass 1 builds model_map[id -> ET.Element]; Pass 2 resolves inheritance"
    - "Clone resolution via recursion: _resolve_params walks clones chain before _apply_replaces overlays child overrides"
    - "_parse_float_or_none(val) -> (float|None, str|None): try float(); except ValueError -> symbolic name"
    - "CatalogParseError wrapping: gzip/tarfile/ET.ParseError all surface as CatalogParseError"

key-files:
  created:
    - src/qcai/catalog_parser.py
  modified:
    - tests/test_catalog_parser.py

key-decisions:
  - "02-02: _apply_replaces builds a param dict from parent params keyed on param_index; child params override by index — handles ModelRepo.xml child elements that only list overridden params"
  - "02-02: gzip.decompress try/except OSError fallback — mirrors codec.py gzip magic bytes pattern; supports both gzip-compressed and already-decompressed payloads"
  - "02-02: tarfile extraction wrapped in try/except Exception -> CatalogParseError — prevents any tarfile failure from propagating as unhandled exception"
  - "02-02: Archetype detection by artist name substring (not category or id) — consistent with RESEARCH.md Pattern 5 Assumption A5; confirmed by model_repo_mini.xml fixture"
  - "02-02: enum_values parsed from comma-separated 'values' attribute (comboBox/switch types) — forward-compatible with pyquadcortex PR #74 rotarySwitch/comboBox types"

patterns-established:
  - "Pure transform module: imports from qcai.models + qcai.errors only; zero I/O at module level"
  - "TDD gate: RED commit (test stub -> real assertions) -> GREEN commit (implementation) pattern followed"

requirements-completed:
  - KB-01

duration: 8min
completed: 2026-11-30
---

# Phase 2 Plan 02: catalog_parser.py Summary

**Pure gzip+tar+XML transform with two-pass clone resolution, symbolic bound handling, and archetype detection — 15 tests green, zero new dependencies**

## Performance

- **Duration:** ~8 min
- **Started:** 2026-11-30T13:04:00Z
- **Completed:** 2026-11-30T13:10:48Z
- **Tasks:** 1 (TDD: RED + GREEN)
- **Files modified:** 2 (1 created, 1 modified)

## Accomplishments

- Created `src/qcai/catalog_parser.py` with `parse_model_repo_payload()` as a pure function (no I/O, no SQLite) that decompresses gzip+tar payload, parses ModelRepo.xml, resolves clone inheritance, and returns `list[CatalogEntry]`
- Implemented full two-pass algorithm: Pass 1 builds `model_map[id -> Element]`; Pass 2 calls `_resolve_params()` recursively for each model, then `_build_entry()` — fixing the ~169-model clone resolution bug documented in pyquadcortex PR #45
- All threat mitigations from plan threat model active: T-02-01 (ET.ParseError wrap), T-02-03 (2 MB payload guard before decompression), T-02-04 (ValueError guard on model_id int conversion)
- 15 test cases written and passing: `TestCloneResolution` (3), `TestSymbolicBounds` (2), `TestArchetypeDetection` (5), `TestErrorHandling` (2), `TestFullParse` (3)

## Task Commits

Each task was committed atomically following TDD RED/GREEN:

1. **RED: test(02-02): add failing tests for catalog_parser** - `e272e31` (test)
2. **GREEN: feat(02-02): implement catalog_parser.py** - `39d3a62` (feat)

**Plan metadata:** *(this commit)*

## Files Created/Modified

- `src/qcai/catalog_parser.py` — Pure XML transform: `parse_model_repo_payload`, `_extract_xml`, `_resolve_params`, `_apply_replaces`, `_parse_own_params`, `_build_entry`, `_parse_float_or_none`
- `tests/test_catalog_parser.py` — Upgraded from Wave 0 stubs to 15 real test cases; removed module-level skip guard (parser is now implemented)

## Decisions Made

- `_apply_replaces` uses a dict keyed on `param_index` from parent params; child params update by index — this handles ModelRepo.xml child elements that only list overridden params (not all inherited ones)
- `gzip.decompress` try/except OSError fallback: mirrors codec.py's gzip magic bytes pattern; needed because some intermediate states may pass already-decompressed bytes
- `tarfile.open` wrapped in try/except Exception to prevent any extraction failure from propagating as an unhandled exception outside CatalogParseError
- Archetype detection by artist name substring (not category or XML id) — matches RESEARCH.md Pattern 5 assumption A5 and confirmed by fixture XML

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None.

## Known Stubs

None — all test assertions exercise real functionality. No hardcoded/empty values in the parser output.

## Threat Flags

None — `catalog_parser.py` is a pure transform with no new network endpoints, auth paths, file I/O, or schema changes. All trust boundary mitigations from the plan's threat model are implemented.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- `parse_model_repo_payload` is ready for `BlockCatalog.seed_if_needed()` in plan 02-03
- The function is pure and testable offline; plan 02-03 can call it from `seed_if_needed(payload, fw_version)` without any import changes
- All 96 offline tests green (15 new parser tests + 81 prior, 9 skipped stubs for future plans)

## Self-Check

- [x] `src/qcai/catalog_parser.py` exists: `uv run python -c "from qcai.catalog_parser import parse_model_repo_payload; print('OK')"` exits 0
- [x] `tests/test_catalog_parser.py` has 15 real test cases; no `pytest.skip` calls remaining
- [x] RED commit e272e31 exists in git log
- [x] GREEN commit 39d3a62 exists in git log
- [x] Full offline suite: 96 passed, 9 skipped (0 failed)

---
*Phase: 02-knowledge-base*
*Completed: 2026-11-30*
