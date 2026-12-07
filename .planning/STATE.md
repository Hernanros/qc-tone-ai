---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: executing
stopped_at: Completed 04-03-PLAN.md
last_updated: "2026-12-07T13:41:19Z"
last_activity: 2026-12-07 -- Phase 4 Plan 03 complete (qc download vertical slice)
progress:
  total_phases: 5
  completed_phases: 3
  total_plans: 19
  completed_plans: 16
  percent: 65
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-11-29)

**Core value:** You describe a sound or name an artist, and the system builds a complete, playable Quad Cortex preset — no manual dialing required.
**Current focus:** Phase 2 — Knowledge Base

## Current Position

Phase: 4 of 5 (Cortex Cloud) — IN PROGRESS
Plan: 04-03 complete (qc download vertical slice); 04-04 (qc push) next
Status: Executing Phase 4
Last activity: 2026-12-07 -- Phase 4 Plan 03 complete (qc download vertical slice)

Progress: [█████████░] 93%

## Performance Metrics

**Velocity:**

- Total plans completed: 6
- Average duration: 11 min
- Total execution time: 68 min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1. Protocol Foundation | 6 | 68 min | 11 min |
| 2. Knowledge Base | 1 | 10 min | 10 min |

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
- 02-01: BlockNotFoundError and ArtistNotFoundError inherit KeyError (not RuntimeError) — consistent with Python mapping/dict convention; allows callers to use except KeyError generically
- 02-01: CatalogEntry.from_row casts block_hash via int(row["block_hash"]) — protobuf uint32 safety per RESEARCH.md Pitfall 6
- 02-01: Wave 0 test stubs use module-level pytestmark skipif guard (not per-test) — cleaner collection output; stubs skip as a unit
- 02-01: mini_payload fixture in test_catalog.py uses gzip+tar wrapping matching parse_model_repo_payload expected format — ready for plan 02-02 green phase
- 02-01: test_catalog_hw.py imports BlockCatalog with try/except fallback to None — allows hardware skeleton to be collected and skipped before plan 02-03 ships
- 02-02: _apply_replaces builds a param dict from parent params keyed on param_index; child params override by index — handles ModelRepo.xml child elements that only list overridden params
- 02-02: gzip.decompress try/except OSError fallback — mirrors codec.py gzip magic bytes pattern; supports both gzip-compressed and already-decompressed payloads
- 02-02: Archetype detection by artist name substring (not category or id) — matches RESEARCH.md Pattern 5 Assumption A5; confirmed by model_repo_mini.xml fixture
- 02-04: Built-in artist data loaded at import time via json.loads(_DATA_FILE.read_text()) — no runtime I/O on lookup; 15-entry JSON is small enough that import-time cost is negligible
- 02-04: style_json column stores full ArtistProfile dict as JSON blob — preserves all fields including lists/optionals without schema migration costs
- 02-04: ArtistProfiles INSERT OR IGNORE seeding — open() fully idempotent; second call seeds 0 new rows on same db path
- 02-03: BlockCatalog._write_entries uses a single transaction with INSERT OR REPLACE — all entries committed atomically
- 02-03: _rebuild_fts() called after every seed — FTS5 content=blocks tables require manual rebuild (not auto-trigger)
- 02-03: _capture_model_repo_payload uses deadline loop returning None on timeout — payload is optional; session connect must not fail if device omits it
- 02-03: Idempotency key is fw_version string in catalog_meta — not a hash of payload bytes (bytes rotate per read per pyquadcortex PR #80)
- 02-05: Wire index = XML element position (0-based); displayPos is UI ordering only — confirmed from live ModelRepo.xml dump 2026-11-30
- 02-05: Category comes from parent <Category name="Guitar Amplifier"> element (NOT a Model attribute); _normalize_category() maps to slug "amp"
- 02-05: Real XML uses <Parameter defaultValue="..."> (not <Param default="...">); clone overrides use replaces="N" for target wire index
- 02-05: lookup_by_hash/lookup_by_category/search return CatalogEntry with params populated via _load_params() — from_row alone gives empty params
- 03-01: ToneSpec is layer-neutral — no anthropic/codec/_pb2 imports; safe to import from any layer
- 03-01: build_tone_spec_schema() uses amp_hash/cab_hash as integer type (D-01/D-02); 633-block catalog injected via system prompt, not schema
- 03-01: scene_config enforces minItems=8/maxItems=8 in schema (always 8 scenes A-H)
- 03-01: NoAvailableSlotError default message text fixed per D-10 for verbatim CLI display
- 03-01: BANK_G_SLOTS=range(48,56) / BANK_H_SLOTS=range(56,64) assumed — verify on hardware in Wave 1
- 03-01: QCToneAIError added as root exception class (was missing from prior errors.py)
- 03-02: iter_all() added to BlockCatalog — full block iteration for system prompt injection without params (system prompt path)
- 03-02: BlockPlanner uses try/except BlockNotFoundError — catalog.lookup_by_hash raises on miss; ValidationError wraps it
- 03-02: All blocks assembled into single ChainGraph at row 0 — PresetGraph.chains structure (not flat .blocks)
- 03-02: BlockGraph.model_hash field (not .hash) — matches actual models.py field name
- 03-02: _slot_to_column() helper maps 'amp'/'cab'/int/str to column index for expression pedal and stomp wiring
- 03-03: generate() signature changed to (prompt, catalog, planner, artist_profile=None) — planner required so validate_structure() runs inside retry loop
- 03-03: MAX_RETRIES=3 constant in tone_director.py — hard cap (T-03-08); loop uses range(MAX_RETRIES)
- 03-03: GenerationError.last_attempt_errors contains all violations from all 3 attempts (flattened) — full error trajectory for debugging
- 03-03: AIBankManager state_file_path stored as str; atomic write via os.replace; malformed-JSON fallback to empty state (T-03-12)
- 03-03: write_preset slot bounds 0-255 (full QC device range) — bank restriction is AIBankManager's concern, not transport layer (T-03-11)
- 04-02: Stars not rating in search display — CloudSearchResult.stars (int) exists; no float rating field in Cortex Cloud API; display reads "Stars: N" per item
- 04-02: _SEARCH_RESULT_SELECTOR = "main" fallback — WAVE0 §5 did not capture data-testid for search results; 'main' HTML landmark used until Wave 1 dev run verification
- 04-02: SelectorDriftError raised from both _ensure_authenticated (120s timeout) and search() (5s timeout) for consistent error surface to CLI
- 04-02: Playwright context manager __enter__/__exit__ (not connect/close) — Playwright lifecycle is inherently context-managed; mirrors session.py analog
- 04-03: download() dispatches on "neural_capture" (not "capture") per WAVE0 §8 verified API field value
- 04-03: Binary URL key search order: downloadUrl→fileUrl→binaryUrl→presignedUrl→url (WAVE0 §6 not captured; assumption)
- 04-03: last_search.json persisted atomically after qc search display using tmp+os.replace; non-fatal on write failure
- 04-03: Capture download saves metadata only (id/name/author/hash); WiFi sync message printed per Critical Finding 2
- 02-05: CONFIRMED Archetype wire-index order (from live QC 2026-11-30):
  - cory-wong / D.I. Funk Console: [0]COMP [1]ATTACK [2]TUBE SAT [3]HIGH PASS [4]LOW PASS [5]LOWS [6]LOWS FREQ [7]MIDS [8]MIDS FREQ [9]HIGHS [10]HIGHS FREQ [11]OUTPUT
  - cory-wong / The Clean Machine: [0]BRIGHT [1]VOLUME [2]BASS [3]MIDDLE [4]TREBLE [5]OUTPUT [6]PRESENCE
  - tim-henson / Acoustic: [0]GAIN [1]BASS [2]MID [3]TREBLE [4]PRESENCE [5]BLEND [6]OUTPUT
  - plini / Clean: [0]BRIGHT [1]GAIN [2]BASS [3]MID [4]TREBLE [5]BLEND [6]MASTER [7]PRESENCE [8]OUTPUT
  - john-mayer / Headroom Hero: [0]INPUT [1]BRIGHT [2]MID [3]GAIN [4]BASS [5]MIDDLE [6]TREBLE [7]MASTER [8]OUTPUT

### Pending Todos

None yet.

### Blockers/Concerns

- Phase 4 readiness: Cortex Cloud Playwright selectors are fragile — plan for semantic selectors only (`data-testid`, `aria-label`) and adapter isolation

## Deferred Items

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| *(none)* | | | |

## Session Continuity

Last session: 2026-12-06T21:24:22.013Z
Stopped at: context exhaustion at 76% (2026-12-06)
Resume file: None
