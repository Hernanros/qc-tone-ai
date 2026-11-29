---
title: Quad Cortex Technical Constraints
date: 2026-11-29
context: Surfaced during initial exploration via gsd-explore + research agent
---

## USB Protocol

- The Quad Cortex presents as a **composite USB HID device** (VID `0x152A` / PID `0x880A`, interface 5)
- Communication uses **128-byte HID reports** with **protobuf** payloads (optionally gzip-compressed)
- Each message has an 8-byte trailer carrying a command-type enum + payload hash
- Full protocol documented at: https://github.com/lexasoft123/qc-mcp/blob/main/PROTOCOL.md
- Decision: build our own USB-HID/protobuf layer rather than depending on qc-mcp

## Session Exclusivity

- The device allows only **one controller session at a time**
- Requires a continuous **~200ms KeepAlive heartbeat** — session drops if heartbeat stops
- **Cortex Control must be quit** before any third-party tool connects
- Any automation tool must implement the heartbeat loop

## Preset Format

- On-device presets are **binary protobuf structs**, not JSON or XML
- Encode: chains, blocks, per-block parameters, scene values, routing, metadata
- The Neural DSP Archetype desktop plugins (Cory Wong, Tim Henson, Plini, John Mayer) can run as **blocks inside QC presets** — these have their own parameter spaces

## Cortex Cloud

- **No public REST API exists**
- Only path: Puppeteer-style browser automation against the Cortex Cloud web UI
- Expect breakage on Neural DSP frontend deploys — this is fragile by design
- Reference implementation: https://github.com/ilikekillnerds/preset-bridge (Puppeteer approach confirmed)

## MIDI

- Standard MIDI program change (CC#0, CC#32, PC#) works for **preset switching** only
- CC#47 switches between Preset Mode (0) and Scene Mode (1)
- **No SysEx support** — MIDI cannot edit presets, only navigate them

## Community Reference Projects

| Project | Language | Focus |
|---------|----------|-------|
| lexalex123/qc-mcp | — | MCP server + best protocol docs |
| pacharanero/cortex | Rust | CLI + GUI + crate |
| VanIseghemThomas/qc-stomp-tools | Python/C | Stomp-level tools |
| caique-lima/quad-cortex-web-editor | JS | Browser-based editor |
| VanIseghemThomas/OpenCortex | — | Homebrew platform |
