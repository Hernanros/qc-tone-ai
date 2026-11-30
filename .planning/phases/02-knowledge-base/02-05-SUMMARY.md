---
phase: 02-knowledge-base
plan: 05
subsystem: testing
tags: [hardware, integration-test, sqlite, xml, catalog, archetype, wire-index]

requires:
  - phase: 02-knowledge-base
    plan: 03
    provides: "BlockCatalog SQLite manager + SessionManager.model_repo_payload"
  - phase: 02-knowledge-base
    plan: 04
    provides: "ArtistProfiles + 15 authored profiles"

provides:
  - "tests/hardware/test_catalog_hw.py: 3 hardware-gated tests for KB-01..KB-05; confirms live device seeds catalog with Archetype blocks"
  - "Confirmed XML structure: <Models><Category><Model><Parameter> hierarchy from live device dump"
  - "Archetype wire-index order: documented from live QC dump — wire index = XML element position"
  - "catalog_parser.py corrected to handle real XML structure (Parameter/Category/defaultValue)"
  - "catalog.py lookup methods now return CatalogEntry with params populated"

affects:
  - "03-ai-layer (uses BlockCatalog with correct params for block ID enum and preset generation)"
  - "RESEARCH.md Open Questions 1-4 all resolved by this plan"

tech-stack:
  added: []
  patterns:
    - "Hardware test pattern: scope=module autouse=True fixture with pytest.skip(allow_module_level=True) for QCAI_HW_TEST gate"
    - "_normalize_category(): maps Category.name strings to short slugs (Guitar Amplifier -> amp)"
    - "Dual-format XML parser: handles both real device XML (Parameter/defaultValue/replaces) and simplified fixture XML (Param/default/index)"
    - "Wire index = XML element position 0..N; replaces=N overrides that position in clone child"

key-files:
  created:
    - tests/hardware/test_catalog_hw.py
    - .planning/phases/02-knowledge-base/02-05-SUMMARY.md
  modified:
    - src/qcai/catalog_parser.py
    - src/qcai/catalog.py

key-decisions:
  - "02-05: Wire index = XML element position (0-based); displayPos is UI ordering only — confirmed from live ModelRepo.xml dump"
  - "02-05: Category comes from parent <Category name=...> element, not from Model attribute — real XML uses <Models><Category><Model> hierarchy"
  - "02-05: <Parameter> tag with defaultValue/stepNames (not <Param> with default/values) — dual-format parser handles both for backward fixture compatibility"
  - "02-05: clone replaces=N identifies target wire index in parent; child-only params without replaces get their XML position as wire index"
  - "02-05: lookup_by_hash/lookup_by_category/search now return CatalogEntry with params populated via _load_params() — from_row alone gives empty params"

requirements-completed:
  - KB-01
  - KB-02
  - KB-03
  - KB-04
  - KB-05

duration: 23min
completed: 2026-11-30
---

# Phase 2 Plan 05: Hardware Gate Summary

**Live Quad Cortex seeds 633-entry catalog from real ModelRepo.xml with Archetype amps confirmed present and wire-index order documented; catalog_parser corrected to real XML structure (<Category>/<Parameter>/replaces)**

## Performance

- **Duration:** ~23 min
- **Started:** 2026-11-30T13:24:17Z
- **Completed:** 2026-11-30T13:47:25Z
- **Tasks:** 1 auto task + 1 checkpoint (hardware verify)
- **Files modified:** 3 (1 test file + 2 src fixes)

## Accomplishments

- Completed `tests/hardware/test_catalog_hw.py` with 3 hardware-gated tests: `test_catalog_seed_from_live_device`, `test_catalog_seed_idempotent`, `test_archetype_params_present`; plus `dump_model_repo_xml` helper (skip-marked)
- Discovered and fixed 2 bugs in `catalog_parser.py` via live XML dump: (1) real XML uses `<Category>/<Model>` hierarchy with `<Parameter>` tags, not flat `<Model category=...>` with `<Param>` tags; (2) wire index is XML element position, not an index attribute
- Updated `catalog.py` to load block_params in lookup methods — `from_row()` returns empty params; full lookups now use `_entry_with_params()`
- Confirmed RESEARCH.md Open Questions 1-4 from live device:
  - Q1: ModelRepo payload delivered as CortexMessageType.ModelRepo during handshake settle (confirmed via session drain)
  - Q2: Archetype blocks present in live XML regardless of license state (confirmed: all 4 found)
  - Q3: Category is a `<Category name="Guitar Amplifier">` parent element (NOT a Model attribute)
  - Q4: Wire-index order confirmed — XML element position 0..N; displayPos is display-only

## Archetype Wire-Index Findings (RESEARCH.md Q4)

Confirmed from live device dump 2026-11-30:

| Plugin | Block | Wire Order (index 0..N) |
|--------|-------|------------------------|
| cory-wong | Cory Wong D.I. Funk Console | COMP, ATTACK, TUBE SAT, HIGH PASS, LOW PASS, LOWS, LOWS FREQ, MIDS, MIDS FREQ, HIGHS, HIGHS FREQ, OUTPUT |
| tim-henson | Tim Henson Acoustic | GAIN, BASS, MID, TREBLE, PRESENCE, BLEND, OUTPUT |
| plini | Plini Clean | BRIGHT, GAIN, BASS, MID, TREBLE, BLEND, MASTER, PRESENCE, OUTPUT |
| john-mayer | John Mayer Headroom Hero | INPUT, BRIGHT, MID, GAIN, BASS, MIDDLE, TREBLE, MASTER, OUTPUT |

Note: `displayPos` attribute in XML is the UI knob display order (cosmetic). Wire index = XML element position.

## Task Commits

Each task committed atomically:

1. **Task 1: Complete hardware test file** - `94eec0b` (feat)
2. **Rule 1 fix: catalog_parser + catalog bug fixes** - `375d12b` (fix)

**Plan metadata:** *(this commit)*

## Files Created/Modified

- `tests/hardware/test_catalog_hw.py` — 3 hardware-gated tests + dump helper; all skip cleanly without QCAI_HW_TEST=1
- `src/qcai/catalog_parser.py` — Corrected for real XML structure: Category hierarchy, Parameter tags, defaultValue, replaces-based clone override, _normalize_category() slug mapping; dual-format for fixture backward compatibility
- `src/qcai/catalog.py` — Added _load_params(), _entry_with_params(); lookup methods now return CatalogEntry with params populated

## Decisions Made

- Wire index = XML element position (0-based); displayPos is UI ordering only (confirmed from live XML dump)
- Category comes from parent `<Category name="...">` element — `_normalize_category()` maps full names to slugs
- Dual-format parser: handles both `<Parameter defaultValue="5">` (real XML) and `<Param default="0.5">` (fixture) — backward compatible
- `lookup_by_category()` etc. now return params — `from_row()` alone was not loading them

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] catalog_parser.py used wrong XML element names and structure**
- **Found during:** Task 2 (checkpoint hardware verify — live XML dump)
- **Issue:** Parser expected `<Param>`, `category=` attribute, `default=` attr, `index=` attr. Real XML uses `<Parameter>`, `<Category>` parent element, `defaultValue=`, XML position as wire index
- **Fix:** Rewrote `_parse_own_params()` and `_apply_replaces()` to read `<Parameter>` tags; added `_normalize_category()` to map `"Guitar Amplifier"` to `"amp"`; updated pass-1 to iterate `<Category>` elements for category assignment; kept backward compatibility for synthetic fixture format
- **Files modified:** `src/qcai/catalog_parser.py`
- **Verification:** 119 offline tests still pass; all 3 hardware tests pass
- **Committed in:** `375d12b`

**2. [Rule 1 - Bug] BlockCatalog.lookup_by_category returned entries with empty params**
- **Found during:** Task 2 — `test_archetype_params_present` asserted `len(b.params) > 0`
- **Issue:** `CatalogEntry.from_row()` explicitly does not load params (by design); no call site loaded them
- **Fix:** Added `_load_params(block_hash)` and `_entry_with_params(row)` to `BlockCatalog`; updated `lookup_by_hash`, `lookup_by_category`, `search` to use `_entry_with_params`
- **Files modified:** `src/qcai/catalog.py`
- **Verification:** 119 offline tests still pass; `test_archetype_params_present` PASSED
- **Committed in:** `375d12b`

---

**Total deviations:** 2 auto-fixed (both Rule 1 bugs — parser against real XML, params not loaded)
**Impact on plan:** Both fixes essential for correctness — the parser was fundamentally broken against the live device XML and params were silently empty. No scope creep.

## Known Stubs

None — all functionality fully implemented; Archetype blocks confirmed in live catalog with correct wire-indexed params.

## Threat Flags

None — no new network endpoints, auth paths, or external trust boundaries introduced. Threat mitigations from plan's threat register applied:

- T-02-01: `ET.fromstring` wrapped in `try/except ET.ParseError` → raises `CatalogParseError` (unchanged)
- T-02-02: All SQL uses tuple parameters — no f-string SQL introduced in new helpers
- T-02-10: XML dump is to `tmp_path` only (temp directory); no sensitive data

## User Setup Required

None — hardware tests require `QCAI_HW_TEST=1` and connected QC, but no additional configuration.

## Next Phase Readiness

- Phase 2 complete — all 5 plans executed, all KB requirements (KB-01..KB-06) verified
- `BlockCatalog` ready for Phase 3 (AI layer): seed from live device, lookup by hash/category with params, FTS5 search all operational
- RESEARCH.md Open Questions 1-4 fully resolved — Phase 3 planning can rely on confirmed wire-index order
- Archetype wire-index table above provides authoritative param ordering for ToneDirector/BlockPlanner

## Self-Check

- [x] `tests/hardware/test_catalog_hw.py` exists with 3 test functions + dump helper
- [x] `uv run pytest tests/hardware/test_catalog_hw.py --collect-only` collects 3 tests (not dump helper)
- [x] Without QCAI_HW_TEST: all 3 tests SKIPPED (not ERROR)
- [x] `QCAI_HW_TEST=1 uv run pytest tests/hardware/test_catalog_hw.py -v` — 3 passed
- [x] `uv run pytest tests/ -x -q --ignore=tests/hardware` — 119 passed
- [x] Commits 94eec0b, 375d12b exist in git log
- [x] Archetype wire-index order documented in SUMMARY and STATE.md

---
*Phase: 02-knowledge-base*
*Completed: 2026-11-30*
