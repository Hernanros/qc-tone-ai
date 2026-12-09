# Roadmap: QC Tone AI

## Overview

Five phases, each delivering a vertical slice of the system. Phase 1 owns the USB session. Phase 2 seeds the block catalog — nothing AI-related can run without it. Phase 3 builds constrained generation on top of that catalog. Phase 4 delivers Cortex Cloud browsing independently of USB. Phase 5 wires the CLI surface and hardens the end-to-end flow.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Protocol Foundation** - Establish and maintain an exclusive USB-HID session; round-trip a preset off the device and back unchanged
- [x] **Phase 2: Knowledge Base** - Seed the SQLite block catalog from a live device; register all four Archetype plugins as first-class block types
- [ ] **Phase 3: AI Generation** - Translate natural language descriptions into validated, pushable QC presets
- [x] **Phase 4: Cortex Cloud** - Search, browse, and download presets and captures from Cortex Cloud via browser automation
- [x] **Phase 5: CLI & Integration** - Expose all capabilities through a consistent CLI; wire graceful teardown; harden the end-to-end flow (completed 2026-12-09)

## Phase Details

### Phase 1: Protocol Foundation

**Goal**: The system owns the USB session, keeps it alive, and can read and write presets on the Quad Cortex
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: PROT-01, PROT-02, PROT-03, PROT-04, PROT-05
**Success Criteria** (what must be TRUE):

  1. Running the tool while Cortex Control is open prints "Quit Cortex Control first" and exits cleanly — no crash, no wedged handle
  2. The tool connects to the QC (VID 0x152A / PID 0x880A, interface 5) without Cortex Control running and holds the session for at least 30 seconds without drop
  3. The 200ms KeepAlive heartbeat fires continuously — a session left idle for 60 seconds does not drop
  4. `qc read` dumps the currently loaded preset as a decoded PresetGraph (block names, parameter values visible)
  5. A PresetGraph read from the device can be re-encoded to binary and written back without corrupting the preset

**Plans**: 6 plans
Plans:

- [x] 01-01-PLAN.md — Bootstrap: pyproject.toml, src/qcai layout, proto vendoring, _pb2.py codegen
- [x] 01-02-PLAN.md — Walking Skeleton: ctypes IOKit open, 4-step handshake, codec skeleton, one-line qc read
- [x] 01-03-PLAN.md — Full Transport: write-lock, RX daemon thread, multi-report framing, framing+transport tests
- [x] 01-04-PLAN.md — Session Management: 5-step handshake, KeepAlive thread, alive() probe, D-03 disconnect
- [x] 01-05-PLAN.md — Codec: full BinaryPreset↔PresetGraph encode/decode, None-safe field handling
- [x] 01-06-PLAN.md — CLI + Tests: human-readable block summary (D-05), write_preset, round-trip gate test

### Phase 2: Knowledge Base

**Goal**: The system has a queryable SQLite catalog of every factory block and all four Archetype plugins, plus an artist tone vocabulary
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: KB-01, KB-02, KB-03, KB-04, KB-05, KB-06
**Success Criteria** (what must be TRUE):

  1. First run after a fresh device connection seeds the SQLite catalog — subsequent runs skip seeding and load instantly
  2. `catalog.lookup_by_category("amp")` returns results that include Archetype: Cory Wong, Tim Henson, Plini, and John Mayer blocks with their full parameter schemas
  3. Each Archetype plugin entry exposes preamp, power amp, cab, and effects parameters with correct names and value ranges
  4. The artist profile vocabulary covers at least 15 guitarists spanning clean, crunch, high-gain, ambient, and funk/R&B categories
  5. Catalog queries for a block ID that does not exist return a typed error — there is no silent None return

**Plans**: 5 plans
Plans:
**Wave 1**

- [x] 02-01-PLAN.md — Scaffold: errors.py, models.py dataclasses (ParamSpec, CatalogEntry, ArtistProfile), test stubs, fixture XML, hardware test skeleton
- [x] 02-02-PLAN.md — Parser: catalog_parser.py pure XML transform with two-pass clone resolution and symbolic bound handling *(blocked on 02-01)*

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02-03-PLAN.md — Catalog + Session: BlockCatalog SQLite manager + SessionManager ModelRepo payload capture *(blocked on 02-01, 02-02)*
- [x] 02-04-PLAN.md — Artists: ArtistProfiles manager + 15-entry artists.json covering all 5 tone categories *(blocked on 02-01)*

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 02-05-PLAN.md — Hardware gate: live device seed verification, Archetype presence, XML dump + wire-index confirmation *(blocked on 02-03, 02-04)*

**Cross-cutting constraints:**

- All SQL must use parameterized queries — no f-string formatting (enforced in 02-03, 02-04 acceptance criteria)
- catalog_parser.py is pure — no I/O, no state, no side effects (02-02)
- Idempotency key is `fw_version`, not payload hash (02-03)

### Phase 3: AI Generation

**Goal**: Natural language descriptions produce valid, fully-configured QC presets that can be pushed to the device
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: AIGEN-01, AIGEN-02, AIGEN-03, AIGEN-04, AIGEN-05, AIGEN-06
**Success Criteria** (what must be TRUE):

  1. A prompt like "Fender-style clean with spring reverb and slight breakup" produces a preset that can be pushed to the device without protobuf errors
  2. Every block ID in a generated preset exists in the catalog — no hallucinated model names reach the USB write path
  3. Generated presets include an expression pedal assignment with a min/max sweep range appropriate to the tone (volume or wah)
  4. Generated presets include all 8 scenes with meaningful names and per-scene bypass states (Verse, Chorus, Lead, Heavy Lead, Ambient, Rhythm, Boost, Bypass)
  5. Generated presets include stomp footswitch assignments with logical block groupings (boost/OD, delay, reverb)
  6. Generated presets include global settings: input impedance, noise gate threshold, and output routing

**Plans**:

- [x] 03-01-PLAN.md — Wave 0 Scaffold: ToneSpec dataclasses + schema builder, source/test stubs, errors.py additions *(no deps)*
- [x] 03-02-PLAN.md — Wave 1 Core Generation: ToneDirector.generate() (Anthropic tool_use) + BlockPlanner.assemble() hash validation + expression pedal/stomp wiring *(blocked on 03-01)*
- [x] 03-03-PLAN.md — Wave 2 Validation & Bank Management: validate_structure() retry loop, AIBankManager slot tracking, session.write_preset slot param *(blocked on 03-02)*
- [x] 03-04-PLAN.md — Wave 3 CLI Integration: `qc build` command + block summary output, integration test, hardware gate *(blocked on 03-03, autonomous: false)*

**Pitfalls**:

- `tool_choice={"type":"tool","name":"generate_tone_spec"}` returns 400 on claude-sonnet-5-5 and claude-opus-5-5 — MUST use `claude-haiku-4-5-20251001`
- `tool_use.input` is already a dict — never call `json.loads()` on it
- 633-block catalog enum goes in system prompt text, NOT in JSON Schema enum array (token explosion)

**UI hint**: no

### Phase 4: Cortex Cloud

**Goal**: Users can search Cortex Cloud, browse results, and download presets or captures to a local library for later use
**Mode:** mvp
**Depends on**: Phase 3
**Requirements**: CLOUD-01, CLOUD-02, CLOUD-03, CLOUD-04
**Success Criteria** (what must be TRUE):

  1. `qc search "plexi crunch"` returns a list of matching presets with name, author, rating, and block count — no USB device required
  2. A specific search result can be downloaded to a local library directory
  3. A downloaded cloud preset can be pushed to the device in a single command without manual file handling
  4. When Neural DSP's frontend selectors change and Cloud automation breaks, only the adapter layer needs updating — no changes to business logic

**Plans**: 4 plans
Plans:
**Wave 0**

- [x] 04-01-PLAN.md — Wave 0 foundation: install playwright+chromium+httpx, add CloudError/SelectorDriftError, scaffold cloud_models + test stubs, MANDATORY manual DevTools investigation on cloud.neuraldsp.com *(no deps; autonomous: false — httpx legitimacy gate + DevTools checkpoint)*

**Wave 1** *(blocked on Wave 0)*

- [x] 04-02-PLAN.md — qc search vertical slice: CloudBrowser (context manager, _ensure_authenticated with 0o600 session file, XHR-interception search), qc search CLI command *(blocked on 04-01, autonomous)*

**Wave 2** *(blocked on Wave 1)*

- [x] 04-03-PLAN.md — qc download vertical slice: CloudLibrary file I/O, CloudBrowser.download (XHR + httpx for preset binary; metadata-only for captures per Research Critical Finding 2), qc download CLI command *(blocked on 04-02, autonomous)*

**Wave 3** *(blocked on Wave 2)*

- [x] 04-04-PLAN.md — qc push vertical slice: cli.push dispatches by file extension (.pb → ProtobufCodec.decode_bytes → SessionManager.write_preset; .json → reject with WiFi-sync hint), end-to-end hardware gate *(blocked on 04-03, autonomous: false — hardware checkpoint)*

### Phase 5: CLI & Integration

**Goal**: All capabilities are accessible through a consistent, documented CLI surface with graceful teardown and reliable end-to-end operation
**Mode:** mvp
**Depends on**: Phase 4
**Requirements**: CLI-01, CLI-02, CLI-03, CLI-04, CLI-05
**Success Criteria** (what must be TRUE):

  1. `qc build "Plini ambient clean"` generates a preset and pushes it to the device in a single command with visible progress output
  2. `qc search "<query>"` displays Cloud results in a readable terminal format
  3. `qc push <file>` pushes a local preset file to the device
  4. `qc read` dumps the currently loaded device preset to stdout
  5. Pressing Ctrl+C at any point during any command releases the USB session cleanly — the device is never left in a wedged state

**Plans**: 3 plans
Plans:

**Wave 1**

- [x] 05-01-PLAN.md — qc build end-to-end: read_live_grid fix, Rich progress, SIGINT-safe build lifecycle (CLI-01, CLI-05)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 05-02-PLAN.md — SIGINT-safe read/push, Ctrl+C for search/download, search display test (CLI-02..05)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 05-03-PLAN.md — Hardware gate: real-SIGINT subprocess tests + live-device human verification (CLI-01..05)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Protocol Foundation | 6/6 | Complete ✓ | 2026-11-30 — qc read ✓, round-trip ✓, 81 tests green |
| 2. Knowledge Base | 5/5 | Complete ✓ | 2026-11-30 — 633-block catalog seeded from live QC; Archetype blocks confirmed; wire-index order documented; 119 offline + 3 HW tests green |
| 3. AI Generation | 3/4 | In Progress|  |
| 4. Cortex Cloud | 3/4 | In Progress | - |
| 5. CLI & Integration | 3/3 | Complete   | 2026-12-09 |
