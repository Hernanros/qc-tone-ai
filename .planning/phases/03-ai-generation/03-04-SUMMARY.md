# Plan 03-04 Summary: CLI Integration + Hardware Verification

**Status:** COMPLETE  
**Wave:** 3  
**Checkpoint:** APPROVED (human hardware verification)

## What Was Built

`qc build "<description>"` command wiring all Phase 3 components end-to-end, plus three hardware-discovered protocol fixes required to make presets actually land on the device.

## Tasks

### 03-04-01: `qc build` CLI command — DONE
- Full pipeline: ToneDirector → BlockPlanner → AIBankManager → session.write_preset → mark_used
- D-07: immediate push, no confirm gate
- D-08: stdout prints preset name, slot (Bank NX notation), signal chain, 8 scene names
- `--artist` flag for artist profile bias
- `--slot` override for explicit slot targeting
- `.env` file auto-loaded for ANTHROPIC_API_KEY

### 03-04-02: Hardware-gated integration test — DONE
- `tests/hardware/test_generation_hw.py` with HW_TESTS=1 + ANTHROPIC_API_KEY gate
- Uses tmp_path state file (never pollutes ~/.qcai/banks.json)

### 03-04-03: Human hardware checkpoint — APPROVED
- Preset appeared in My Presets → Bank 31A with full amp + cab signal chain
- Slot routing, save protocol, and block placement all confirmed working on device

## Protocol Discoveries (hardware-required fixes)

Three bugs discovered during hardware verification — none visible in unit tests:

**Bug 1 — Wrong slot routing target (fixed in 185c8ac)**  
`navigate_to_slot` was sending `SetlistPositionMessage` with empty `folder_key`.  
Fix: Use confirmed device path `"/media/p4/Presets/My Presets"` as `folder_key`.

**Bug 2 — Missing FileMessage save step (fixed in b7ab733)**  
`GridMessage(UPDATE)` only edits the in-memory grid; without a `FileMessage(CREATE)`  
the device discards the edit on preset change/disconnect. Confirmed from pyquadcortex  
source: "Save As" = `FileMessage(type=0, folder.key=..., files=[{index, name, instrument}])`.

**Bug 3 — Wholesale GridMessage only applies first block (fixed in 46802de)**  
Sending a full BinaryPreset in one `GridMessage(UPDATE)` only applied the first block  
(amp showed, cab+effects missing). pyquadcortex confirmed: device processes blocks by  
`(row, column)` key — one sparse GridMessage per block is required.

## Correct Three-Step Write Protocol

Confirmed from pyquadcortex source (484-commit hardware-validated repo):

1. `SetlistPositionMessage(UPDATE, folder_key="/media/p4/Presets/My Presets", position=N, is_factory=False)` — navigate/recall target slot
2. Per-block `GridMessage(UPDATE)` with ONLY `chain.row + model.column + model.hash` — one message per block, 100ms apart
3. `FileMessage(CREATE, type=0, folder.key=..., files=[{index=N, name=..., instrument=2}])` — persist grid to slot

## AI Bank Defaults

Changed from slots 48-63 (Banks 7-8, potentially occupied) to slots 240-255 (Banks 31-32).  
Configurable via `AIBankManager(state_file, slot_range=range(X, Y))` or `--slot N` CLI flag.

## Commits

- `65c90bf` feat(03-04): hardware-gated end-to-end generation test
- `185c8ac` fix(03-04): proper slot routing via SetlistPositionMessage + safe bank defaults
- `b7ab733` fix(03-04): three-step write protocol confirmed from pyquadcortex source
- `46802de` fix(03-04): send one sparse GridMessage per block (pyquadcortex pattern)

## Tests

186 passed, 6 skipped (hardware tests skip without HW_TESTS=1).
