# Requirements: QC Tone AI

**Defined:** 2026-11-29
**Core Value:** You describe a sound or name an artist, and the system builds a complete, playable Quad Cortex preset — no manual dialing required.

## v1 Requirements

### Protocol

- [x] **PROT-01**: System establishes exclusive USB-HID session with the Quad Cortex (VID 0x152A / PID 0x880A, interface 5) on startup
- [x] **PROT-02**: System maintains a 200ms KeepAlive heartbeat to prevent session drop
- [x] **PROT-03**: System detects when Cortex Control is already holding the USB session and surfaces a human-readable error ("Quit Cortex Control first")
- [x] **PROT-04**: System can read the current preset from the device as a decoded PresetGraph
- [x] **PROT-05**: System can write a PresetGraph to the device as a valid binary protobuf preset

### Knowledge Base

- [x] **KB-01**: System seeds a SQLite block catalog from the live device on first run, capturing all factory amps, cabs, and effects with their parameter schemas
- [x] **KB-02**: System includes Archetype: Cory Wong as a first-class block type with full parameter schema (preamp, power amp, cab, effects)
- [x] **KB-03**: System includes Archetype: Tim Henson as a first-class block type with full parameter schema
- [x] **KB-04**: System includes Archetype: Plini as a first-class block type with full parameter schema
- [x] **KB-05**: System includes Archetype: John Mayer as a first-class block type with full parameter schema
- [x] **KB-06**: System includes an artist tone profile vocabulary of at least 15 guitarists covering clean, crunch, high-gain, ambient, and funk/R&B categories

### AI Generation

- [x] **AIGEN-01**: User can describe a tone in natural language and receive a valid, pushable QC preset ("Fender-style clean with spring reverb and slight breakup")
- [x] **AIGEN-02**: Generated presets contain only block IDs validated against the live device block catalog — no hallucinated model names
- [x] **AIGEN-03**: AI assigns expression pedal parameters with min/max sweep range for each generated preset (default: volume or wah as appropriate to tone)
- [x] **AIGEN-04**: AI scaffolds all 8 scenes per preset with meaningful names and per-scene bypass states (e.g., Verse Clean, Chorus Crunch, Lead, Heavy Lead, Ambient, Rhythm, Boost, Bypass)
- [x] **AIGEN-05**: AI assigns blocks to stomp footswitches with logical groupings (e.g., stomp 1 = boost/OD, stomp 2 = delay, stomp 3 = reverb)
- [x] **AIGEN-06**: AI configures global settings appropriate to the tone: input impedance, global noise gate threshold, output level/routing (amp vs. PA)

### Cortex Cloud

- [x] **CLOUD-01**: User can search Cortex Cloud for captures and presets by keyword using Playwright browser automation
- [x] **CLOUD-02**: User can browse search results with preset metadata (name, author, rating, block count)
- [x] **CLOUD-03**: User can download a cloud preset or capture to a local library
- [x] **CLOUD-04**: User can push a downloaded cloud preset directly to the Quad Cortex device in one command

### CLI

- [x] **CLI-01**: User can run `qc build "<description>"` to generate and push a preset
- [x] **CLI-02**: User can run `qc search "<query>"` to browse Cortex Cloud
- [x] **CLI-03**: User can run `qc push <preset-file>` to push a local preset to the device
- [x] **CLI-04**: User can run `qc read` to dump the current device preset
- [x] **CLI-05**: System handles SIGINT (Ctrl+C) gracefully — releases USB session cleanly before exit

## v2 Requirements

### AI Generation

- **AIGEN-V2-01**: Artist/song name → signal chain (e.g., "Tim Henson YVETTE tone" resolves to known gear list → QC equivalent blocks)
- **AIGEN-V2-02**: Audio file → tone match (analyze a recording and approximate the signal chain)
- **AIGEN-V2-03**: Setlist normalization — scan all presets in a setlist and normalize LUFS so volume is consistent across songs

### Protocol

- **PROT-V2-01**: Firmware version gate — refuse connection on untested CorOS versions with actionable message

### Knowledge Base

- **KB-V2-01**: IR (impulse response) library integration — user can reference named IRs in tone descriptions

### Cortex Cloud

- **CLOUD-V2-01**: User can log in to Cortex Cloud and upload generated presets to their personal library

## Out of Scope

| Feature | Reason |
|---------|--------|
| Full preset editor UI | QCPad and quad-cortex-web-editor already do this; not AI-specific value |
| Capture recording workflow | Requires separate hardware setup; out of scope for this tool |
| Windows / iOS / Android support | macOS personal tool; porting is a separate project |
| DAW / VST integration | Different category of tool; scope creep |
| Multi-user accounts | Single-user personal tool |
| Neural DSP desktop plugin preset management | The 4 Archetypes are managed as QC blocks, not standalone VST presets |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PROT-01 | Phase 1 | Pending |
| PROT-02 | Phase 1 | Pending |
| PROT-03 | Phase 1 | Pending |
| PROT-04 | Phase 1 | Complete (01-05) |
| PROT-05 | Phase 1 | Complete (01-05) |
| KB-01 | Phase 2 | Complete |
| KB-02 | Phase 2 | Complete (02-03) |
| KB-03 | Phase 2 | Complete (02-03) |
| KB-04 | Phase 2 | Complete (02-03) |
| KB-05 | Phase 2 | Complete (02-03) |
| KB-06 | Phase 2 | Pending |
| AIGEN-01 | Phase 3 | Pending |
| AIGEN-02 | Phase 3 | Pending |
| AIGEN-03 | Phase 3 | Complete (03-02) |
| AIGEN-04 | Phase 3 | Complete (03-02) |
| AIGEN-05 | Phase 3 | Complete (03-02) |
| AIGEN-06 | Phase 3 | Complete |
| CLOUD-01 | Phase 4 | Complete (04-02) |
| CLOUD-02 | Phase 4 | Complete (04-02) |
| CLOUD-03 | Phase 4 | Complete |
| CLOUD-04 | Phase 4 | Pending |
| CLI-01 | Phase 5 | Pending |
| CLI-02 | Phase 5 | Pending |
| CLI-03 | Phase 5 | Pending |
| CLI-04 | Phase 5 | Pending |
| CLI-05 | Phase 5 | Pending |

**Coverage:**

- v1 requirements: 25 total
- Mapped to phases: 25
- Unmapped: 0 ✓

---
*Requirements defined: 2026-11-29*
*Last updated: 2026-11-29 after roadmap creation — traceability confirmed, all 25 v1 requirements mapped*
