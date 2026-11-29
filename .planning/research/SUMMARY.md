# Research Summary: QC Tone AI

## Executive Summary

QC Tone AI is a macOS CLI tool that generates Quad Cortex presets from natural language and pushes them over USB-HID. The critical finding: the hard parts are largely solved. Two production Python projects (`lexalex123/qc-mcp` and `stokes-audio/pyquadcortex`) have fully reverse-engineered the USB-HID framing, protobuf schema, gzip compression, and CorOS session handshake. Building in Python means inheriting all of this directly. Python is not a preference — it is a requirement imposed by the ecosystem.

The genuine differentiator is the AI knowledge layer: a constrained generation system that knows the exact QC block catalog (including the four Archetype plugins as first-class building blocks) and uses that catalog as an enum to prevent hallucinated block IDs — a documented failure mode of every existing AI tone tool.

---

## Recommended Stack

| Technology | Version | Role |
|---|---|---|
| Python | 3.12 | Primary language |
| uv | latest | Package + venv management |
| ctypes IOKit | stdlib | USB-HID transport — zero deps, exclusive device seize |
| protobuf (Google) | >=5.0,<8 | Preset encode/decode — .proto files from pyquadcortex |
| anthropic | >=1.0 | Claude API — structured tool use for preset JSON |
| SQLite | stdlib | Knowledge base — block catalog, artist profiles, FTS5 search |
| Playwright (Python) | >=1.40 | Cortex Cloud automation — session persistence via storage_state() |
| click + rich | >=8.0 / >=13.0 | CLI interface and terminal output |

**Do not use:** Node.js/TypeScript for HID, local LLMs, Puppeteer, Electron, protobuf v8+.

---

## Table Stakes Features (v1 must-haves)

1. USB-HID connection with Cortex Control conflict detection (human-readable error)
2. Read current preset from device
3. Push generated preset to device
4. QC block catalog as constrained knowledge base (eliminates hallucination)
5. Archetype plugin blocks as first-class (Cory Wong, Tim Henson, Plini, John Mayer)
6. Natural language → valid QC preset → push to device

**Should have (differentiators):** Artist style vocabulary → concrete QC signal chain; Cortex Cloud browse and download.

**Defer to v2+:** Scene scaffolding, setlist normalization/LUFS, audio-to-tone matching.

**Explicit anti-features:** Full preset editor UI, Capture recording workflow, Windows/iOS support, DAW integration.

---

## Key Architectural Decisions (non-negotiable)

Strict four-layer stack with downward data flow: **Protocol → Knowledge → AI → Interface**

1. `HIDTransport + SessionManager` — raw USB framing, exclusive session, KeepAlive heartbeat, firmware version gate
2. `ProtobufCodec` — pure `PresetGraph ↔ BinaryPreset`; no I/O, no business logic
3. `BlockCatalog (SQLite)` — seeded from live device at first connection; versioned per CorOS; must exist before any LLM call
4. `ToneDirector` — LLM structured output → `ToneSpec` intent object; never touches protobuf
5. `BlockPlanner` — `ToneSpec` → `PresetGraph`; validates all block IDs against catalog; deterministic
6. `CloudBrowser (Playwright)` — behind a thin adapter; when selectors break, only adapter needs updating

**Central contract:** `PresetGraph` in display units (dB, Hz, %); `ProtobufCodec` normalizes to 0–1 wire values.

---

## Top 5 Pitfalls

1. **HID handle wedge** — Wedged handle never throws; writes appear to succeed silently. Probe with `alive()` before every write (150ms timeout). KeeepAlive on same event loop as HID write path.

2. **Exclusive session conflict** — Detect "device already open" on startup; surface friendly error: "Quit Cortex Control first." Never use `nonExclusive: true`.

3. **Firmware update schema drift** — Read CorOS version at connect; refuse unknown firmware; maintain versioned block catalogs per release (pyquadcortex pattern).

4. **LLM hallucinated block IDs** — Full valid model ID list as enum in system prompt; validate every `PresetGraph` against catalog before USB write; schema-constrained output (not plain JSON mode).

5. **Read-after-write staleness** — Device takes 2–11ms to reflect writes. Never use immediate read-back as write confirmation. Use write ACK as success signal.

---

## Build Order

Dependencies are strict gating — each phase is a hard prerequisite for the next:

| Phase | What | Gate |
|-------|------|------|
| 1 | Protocol Foundation: HIDTransport → ProtobufCodec (decode-only) → SessionManager | Round-trip a preset off device and back unchanged |
| 2 | Knowledge Foundation: SQLite + BlockCatalog seeded from device + ArtistProfiles | `lookupByCategory("amp")` returns Archetype blocks correctly |
| 3 | AI Generation: BlockPlanner → ToneDirector → ArtistStyler → end-to-end to device | Natural language produces playable preset on device |
| 4 | Cortex Cloud (parallel to Phase 3): CloudBrowser → CloudScraper → persist metadata | Search and display Cloud results without USB |
| 5 | CLI Polish: subcommands, SIGINT cleanup, macOS Keychain, config | Full flow works end-to-end reliably |

---

## Open Questions

1. **Archetype parameter schemas** (highest priority gap) — exact parameter names/ranges for Cory Wong, Tim Henson, Plini, John Mayer as QC blocks; must be resolved in Phase 2 via live device inspection
2. **CorOS 4.1.1 catalog completeness** — 633-device catalog in qc-mcp needs verification against current firmware
3. **Cortex Cloud selector stability** — plan for weekly smoke test; semantic selectors only (`data-testid`, `aria-label`)
4. **Scene vs. parameter snapshot rules** — which params are per-scene vs. global; needed before v2 scene work
5. **AI tone quality gap** — build anchor preset library as few-shot examples; frame output as "starting point"

---

*Research conducted: 2026-11-29*
