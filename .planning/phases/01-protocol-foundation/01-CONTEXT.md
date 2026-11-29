# Phase 1: Protocol Foundation - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 delivers a working USB-HID session layer: connect to the Quad Cortex, maintain the KeepAlive heartbeat, detect session conflicts, read the current preset as a decoded PresetGraph, and write a PresetGraph back to the device as valid binary protobuf. No AI, no knowledge base, no cloud. The gate is a successful round-trip: read a preset → decode → re-encode → write back without corruption.

</domain>

<decisions>
## Implementation Decisions

### Protobuf Schema Source
- **D-01:** Copy `stokes-audio/pyquadcortex`'s `.proto` files into our repo — vendor them under `src/qcai/proto/`. We own the schema, can annotate freely, no runtime dependency on the community project.
- **D-02:** Single schema version targeting the user's current CorOS. No versioned schema directories for now. Add versioning only if a firmware update actually breaks the schema — don't engineer upfront for a problem we may never hit.

### Session Drop Behavior
- **D-03:** On device disconnect (detected via wedged handle or KeepAlive miss): surface a clean error message ("Device disconnected — reconnect your QC and retry.") and exit with non-zero code. No auto-reconnect, no queueing. Simple and honest.
- **D-04:** Probe with `alive()` (150ms timeout) **before every substantive write** — not just periodic. The HID handle silently wedges; writes appear to succeed but commit nothing. This probe is the only way to catch the wedge before silent corruption.

### qc read Output Format
- **D-05:** `qc read` prints a human-readable block summary to stdout: signal chain in slot order, block name, key parameters. Dense but scannable — good enough to eyeball whether the codec decoded correctly.
- **D-06:** `qc read` prints only — no automatic file save. Round-trip test coverage handles validation; file export can be added later (Phase 5 CLI polish or via `--out` flag).

### Claude's Discretion
- KeepAlive timer frequency: 200ms as documented in the protocol. Use a background thread for the heartbeat (simplest approach for a synchronous CLI).
- Error output: stderr for errors, stdout for data output (`qc read` block summary goes to stdout so it can be piped).
- Project layout: standard Python package (`src/qcai/`) with `uv` and `pyproject.toml`. Entry point: `qc` command via `[project.scripts]`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Protocol — USB-HID Transport
- `.planning/notes/technical-constraints.md` — Full USB-HID session constraints: VID/PID, interface 5, 128-byte HID reports, 8-byte trailer, gzip-compressed protobuf payloads, exclusive session, KeepAlive requirement
- External: `https://github.com/lexalex123/qc-mcp/blob/main/PROTOCOL.md` — The most complete reverse-engineered protocol documentation; covers command-type enum, payload hash, session handshake
- External: `https://github.com/stokes-audio/pyquadcortex` — Python reference implementation; `.proto` schema files are in `protocol/proto/`; `iohid.py` shows the correct macOS ctypes IOKit approach (zero deps, `IOHIDOptionsTypeSeizeDevice` for exclusive seize)

### Protobuf Schema
- External: `stokes-audio/pyquadcortex/protocol/proto/` — The `.proto` schema files to vendor into our repo. These define the `BinaryPreset` message type encoding chains, blocks, parameters, scenes, routing, and metadata.
- Note: protobuf version pinned to `>=5.0,<8` — the ceiling is deliberate (see pyquadcortex `pyproject.toml` for the documented reason)

### Pitfalls to Watch
- `.planning/research/PITFALLS.md` — Sections 1–4 are directly relevant to Phase 1: HID handle wedge behavior, exclusive session conflict, firmware schema drift (not in scope but good to understand), and read-after-write staleness (device takes 2–11ms to reflect writes — never use immediate read-back as write confirmation)

### Requirements
- `.planning/REQUIREMENTS.md` §Protocol — PROT-01 through PROT-05 are the requirements for this phase

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None yet — greenfield project

### Established Patterns
- None yet — this phase establishes the patterns others will follow

### Integration Points
- `HIDTransport` and `SessionManager` built in this phase become the foundation all subsequent phases depend on
- `ProtobufCodec` built here is consumed by Phase 3 (AI generation) as the serialization contract

</code_context>

<specifics>
## Specific Ideas

- The user explicitly chose to build the own USB-HID layer (not depend on qc-mcp) for full control and no community dependency — respect this in all planning decisions
- Use `iohid.py` from qc-mcp as a reference for the ctypes IOKit approach, not as a dependency
- `qc read` output should be "dense but scannable" — not a wall of JSON, not a simplified summary that hides useful info

</specifics>

<deferred>
## Deferred Ideas

- `qc read --json` flag for raw JSON PresetGraph output — good idea, deferred to Phase 5 CLI polish
- Schema versioning per CorOS version — deferred; add only if a firmware update actually breaks something
- Auto-reconnect on session drop — deferred; a personal tool benefits from simplicity over resilience here

</deferred>

---

*Phase: 1-Protocol Foundation*
*Context gathered: 2026-11-30*
