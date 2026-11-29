# QC Tone AI — Project Guide

## Project

AI-powered tone building system for the Neural DSP Quad Cortex. Connects over USB-HID, generates presets from natural language using the Claude API, and automates Cortex Cloud via Playwright.

Planning files: `.planning/`
Current state: `.planning/STATE.md`
Roadmap: `.planning/ROADMAP.md`
Requirements: `.planning/REQUIREMENTS.md`

## GSD Workflow

This project uses the GSD (Get Shit Done) workflow. Always follow these steps:

1. **Discuss** — `/gsd:discuss-phase N` before planning any phase
2. **Plan** — `/gsd:plan-phase N` to create PLAN.md
3. **Execute** — `/gsd:execute-phase N` to implement
4. **Verify** — `/gsd:verify-work N` to confirm requirements met

Do not skip phases. Do not implement without a PLAN.md.

## Stack

- Python 3.12, managed with `uv`
- USB-HID: ctypes IOKit (macOS, zero deps — no `brew install hidapi`)
- Protobuf: `>=5.0,<8` (ceiling is deliberate — see pyquadcortex pyproject.toml)
- LLM: `anthropic>=1.0` with structured tool use (`tool_choice` enforced)
- Knowledge base: SQLite with FTS5 (stdlib)
- Cloud automation: `playwright>=1.40` (Python)
- CLI: `click>=8.0` + `rich>=13.0`

## Critical Constraints

**USB session exclusivity:** The QC allows only one controller at a time. Cortex Control must be quit before connecting. Always detect "device already open" on startup and surface a friendly error. Never use `nonExclusive: true`.

**KeepAlive heartbeat:** Send every 200ms on the same event loop as HID writes. A wedged handle never throws — probe with `alive()` (150ms timeout) before every substantive write.

**Read-after-write staleness:** Device takes 2–11ms to reflect writes. Never use immediate read-back as write confirmation. Use write ACK.

**LLM block ID constraint:** Never let the LLM write block IDs as free-form strings. The full valid model ID list must be an enum in the system prompt. Validate every generated `PresetGraph` against the catalog before any USB write.

**ProtobufCodec is pure:** `ProtobufCodec` takes a `PresetGraph` and returns bytes. No I/O, no defaults, no business logic. This is mandatory for testability.

**Layer separation:** Protocol → Knowledge → AI → Interface. Downward data flow only. The LLM never sees protobuf. The codec never knows about artists.

## Architecture

```
HIDTransport + SessionManager   ← USB-HID framing, heartbeat, firmware gate
ProtobufCodec                   ← Pure PresetGraph ↔ BinaryPreset
BlockCatalog (SQLite)           ← Seeded from live device; versioned per CorOS
ToneDirector (Claude API)       ← LLM → ToneSpec intent; never touches protobuf
BlockPlanner                    ← ToneSpec → PresetGraph; validates all IDs
CloudBrowser (Playwright)       ← Behind thin adapter; selectors break, only adapter updates
```

`PresetGraph` is the central contract. Parameters in display units (dB, Hz, %); codec normalizes to 0–1 wire values.

## Owned Archetype Plugins (first-class blocks)

These are licensed and installed on the user's QC. Treat as first-class block types — full parameter schemas required:

- Archetype: Cory Wong (funk/clean)
- Archetype: Tim Henson (modern polyphonic)
- Archetype: Plini (ambient/progressive)
- Archetype: John Mayer (blues/SRV)

## Protocol Reference

The `.proto` schema files are in `stokes-audio/pyquadcortex/protocol/proto/`. The HID framing and session protocol are documented in `lexalex123/qc-mcp/PROTOCOL.md`. Use these as references — do not build the protocol layer from scratch without reading them.

## Pitfalls to Avoid

See `.planning/research/PITFALLS.md` for the full list. Top 5:

1. HID handle wedge — always `alive()` probe before writes
2. Exclusive session conflict — detect on startup, friendly error
3. Firmware schema drift — version-gate at connect time
4. LLM hallucinated block IDs — enum constraint + catalog validation
5. Read-after-write staleness — use write ACK, not immediate read-back
