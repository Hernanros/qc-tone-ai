# Phase 1: Protocol Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 01-CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 1-Protocol Foundation
**Areas discussed:** Protobuf schema source, Session drop behavior, qc read output format

---

## Protobuf Schema Source

| Option | Description | Selected |
|--------|-------------|----------|
| Copy pyquadcortex's .proto files | Vendor into repo, no runtime dependency, can annotate freely | ✓ |
| Write our own from scratch | Full understanding, weeks of reverse-engineering work | |
| Import pyquadcortex as a library | Faster start, adds community dependency we decided against | |

**User's choice:** Copy pyquadcortex's .proto files

| Option | Description | Selected |
|--------|-------------|----------|
| One schema, current CorOS only | Start simple, add versioning only if firmware breaks it | ✓ |
| Versioned schemas from day one | Directory per CorOS version, more upfront work | |

**User's choice:** One schema, current CorOS only
**Notes:** Personal tool — don't over-engineer for firmware versioning before it's needed.

---

## Session Drop Behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Surface error and exit cleanly | Print message, exit non-zero, simple and honest | ✓ |
| Auto-reconnect once then retry | One reconnect attempt, adds complexity | |
| Queue and wait | Hold operation, wait for reconnect, most resilient | |

**User's choice:** Surface error and exit cleanly

| Option | Description | Selected |
|--------|-------------|----------|
| Before every write (150ms probe) | Catches wedge before silent corruption | ✓ |
| Periodic only (every 5s) | Lighter, but wedge can go undetected between probes | |

**User's choice:** alive() probe before every write

---

## qc read Output Format

| Option | Description | Selected |
|--------|-------------|----------|
| Human-readable block summary | Signal chain in slot order, block name, key params | ✓ |
| Raw JSON PresetGraph | Full decoded struct, machine-parseable | |
| Both — summary + --json flag | Best UX, slightly more scope | |

**User's choice:** Human-readable block summary

| Option | Description | Selected |
|--------|-------------|----------|
| Print only, no file by default | Simple; round-trip testing in tests not CLI | ✓ |
| Print + save to .qcpreset file | Useful for backups before pushing generated presets | |

**User's choice:** Print only

---

## Claude's Discretion

- KeepAlive timer frequency: 200ms (documented protocol spec)
- KeepAlive implementation: background thread (simplest for synchronous CLI)
- Error routing: stderr for errors, stdout for data (`qc read` output pipeable)
- Project layout: `src/qcai/` package with `uv` + `pyproject.toml`, `qc` entry point

## Deferred Ideas

- `qc read --json` flag — raw PresetGraph output, deferred to Phase 5 CLI polish
- Schema versioning per CorOS version — deferred; add only if firmware update actually breaks schema
- Auto-reconnect on session drop — deferred; simplicity preferred for personal tool
