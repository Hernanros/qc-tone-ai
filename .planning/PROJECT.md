# QC Tone AI

## What This Is

An AI-powered tone building system for the Neural DSP Quad Cortex guitar processor. It connects directly to the hardware over USB, builds presets from text descriptions or artist/song style analysis, understands the user's four Archetype plugins as first-class preset blocks, and can browse and download captures and presets from Cortex Cloud. The goal is to turn a description like "David Gilmour's Comfortably Numb solo tone" into a plug-and-play Quad Cortex preset.

## Core Value

You describe a sound or name an artist, and the system builds a complete, playable Quad Cortex preset — no manual dialing required.

## Requirements

### Validated

- ✓ Connect to Quad Cortex over USB-HID with protobuf messaging — Phase 1
- ✓ Read and write presets/scenes directly on the device — Phase 1
- ✓ Generate presets from free-text descriptions — Phase 3
- ✓ Generate presets from artist/song style profiles — Phase 3
- ✓ Archetype plugins as first-class blocks (Cory Wong, Tim Henson, Plini, John Mayer) — Phase 3
- ✓ Browse and download from Cortex Cloud — Phase 4
- ✓ Save generated presets to device preset bank — Phase 5
- ✓ Graceful USB teardown on SIGINT (exit 130, session released) — Phase 5
- ✓ `qc push --slot N` enforced (slot 0 rejected at CLI level) — Phase 5

### Active

- [ ] Richer preset generation: pedals, signal splits, parallel paths, stacking (not just amp+cab)
- [ ] LLM-generated preset names from ToneSpec (not generic)
- [ ] At least 2–4 meaningful scenes per preset (verse/chorus, wet/dry, etc.)

### Out of Scope

### Out of Scope

- MIDI-based preset editing — MIDI only switches presets, cannot edit parameters
- Controlling Cortex Control app directly — requires quitting it; we own the USB session
- Real-time audio analysis — tone matching from audio recordings (v2 candidate)
- Multi-user / cloud sync — single-user personal tool for now

## Context

**Hardware:** Neural DSP Quad Cortex floor unit. USB connection presents as composite USB HID device (VID `0x152A` / PID `0x880A`, interface 5). Requires 200ms KeepAlive heartbeat — session drops without it. Only one controller at a time: Cortex Control must be quit before connecting.

**Preset format:** Binary protobuf on-device. Not JSON or XML. Payloads are gzip-compressed protobuf over 128-byte HID reports with 8-byte trailer.

**Archetype plugins in use:** Cory Wong (funk/clean), Tim Henson (modern polyphonic), Plini (ambient/progressive), John Mayer (blues/SRV). These run as blocks inside QC presets — the AI must know each plugin's specific parameter space.

**Cortex Cloud:** No public REST API. Only path is Puppeteer-style browser automation. Fragile — expect breakage on Neural DSP frontend deploys.

**Community protocol reference:** `lexalex123/qc-mcp` has the most complete reverse-engineered protocol documentation (PROTOCOL.md). Decision: build our own USB-HID layer rather than depend on qc-mcp. Use it as reference only.

**Research questions logged:** `.planning/research/questions.md` — Archetype parameter spaces, factory block catalog, protobuf schema.

## Constraints

- **Protocol:** No official API — USB-HID + protobuf, custom implementation required
- **Session:** Exclusive USB session — Cortex Control must be quit while this tool runs
- **Cloud:** Cortex Cloud access via browser automation only — no REST API
- **Plugins:** Only 4 Archetype plugins owned: Cory Wong, Tim Henson, Plini, John Mayer
- **Platform:** macOS (user's machine is macOS 25.5.0 Darwin)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Build own USB-HID layer, not use qc-mcp | Full control, no external dependency on community project | — Pending |
| Puppeteer for Cortex Cloud | Only viable path — no REST API exists | — Pending |
| Archetype plugins as first-class block types | User runs all 4 in live QC presets, AI must know their parameters | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-09 after Phase 5 (milestone v1.0 complete)*
