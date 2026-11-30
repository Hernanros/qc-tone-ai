---
phase: 3
plan: "03-01"
subsystem: ai-generation
tags: [scaffold, dataclasses, stubs, test-skeleton]
dependency_graph:
  requires: []
  provides:
    - ToneSpec dataclasses (tone_spec.py)
    - ToneDirector stub (tone_director.py)
    - BlockPlanner stub (block_planner.py)
    - AIBankManager stub (ai_banks.py)
    - Phase 3 error types (GenerationError, ValidationError, NoAvailableSlotError)
  affects:
    - plans 03-02, 03-03, 03-04 (all import from these stubs)
tech_stack:
  added:
    - anthropic>=0.117.0 (declared in pyproject.toml; installed by uv)
  patterns:
    - Layer-neutral dataclasses (no anthropic/codec/_pb2 imports in tone_spec.py)
    - Stub pattern: methods raise NotImplementedError with wave/plan reference
    - T-03-01: API key never logged/printed; SDK reads env internally
    - T-03-02: block_planner.py import grep gate; codec/protobuf strictly excluded
key_files:
  created:
    - src/qcai/tone_spec.py
    - src/qcai/tone_director.py
    - src/qcai/block_planner.py
    - src/qcai/ai_banks.py
    - tests/test_tone_spec.py
    - tests/test_tone_director.py
    - tests/test_block_planner.py
    - tests/test_generation_integration.py
    - tests/hardware/test_generation_hw.py
  modified:
    - src/qcai/errors.py (added QCToneAIError root + 3 Phase 3 error types)
    - pyproject.toml (added anthropic>=0.117.0)
decisions:
  - "ToneSpec is layer-neutral: no anthropic/codec/_pb2 imports; safe to import from any layer"
  - "build_tone_spec_schema() uses amp_hash/cab_hash as integer type (D-01/D-02); 633-block catalog injected via system prompt, not schema"
  - "scene_config enforces minItems=8/maxItems=8 in schema (always 8 scenes A-H)"
  - "NoAvailableSlotError default message text fixed per D-10 for verbatim CLI display"
  - "BANK_G_SLOTS=range(48,56) / BANK_H_SLOTS=range(56,64): assumed, verify on hardware in Wave 1"
  - "QCToneAIError added as root exception class (was missing from prior errors.py)"
metrics:
  duration: "approx 15 min"
  completed: "2026-11-30T16:58:00Z"
  tasks_completed: 3
  files_created: 9
  files_modified: 2
---

# Phase 3 Plan 01: AI Generation Scaffold Summary

Wave 0 scaffold: 7 ToneSpec dataclasses + JSON Schema builder, 3 source stubs, 3 new error types, anthropic dependency, and 5 test file skeletons — all Phase 3 modules importable without error.

## Tasks Completed

| Task | Description | Commit | Files |
|------|-------------|--------|-------|
| 03-01-01 | ToneSpec dataclasses + schema builder | ec56685 | tone_spec.py, test_tone_spec.py |
| 03-01-02 | Error types, source stubs, anthropic dep | 1f4bdbf | errors.py, tone_director.py, block_planner.py, ai_banks.py, pyproject.toml |
| 03-01-03 | 5 test file skeletons | 6a7381d | test_tone_director.py, test_block_planner.py, test_generation_integration.py, hardware/test_generation_hw.py |

## Verification Gates

All four gates pass:

1. **Import gate**: `from qcai.tone_spec import ToneSpec` and all Phase 3 imports succeed without error.
2. **Collect gate**: `pytest tests/ --collect-only -q` — 146 tests collected, 0 collection errors.
3. **Layer-separation gate**: `grep -v '^#' src/qcai/block_planner.py | grep -E "(import codec|from qcai.codec|_pb2)"` — no matches (exit 1).
4. **API-key-leak gate**: `grep -v '^#' src/qcai/tone_director.py | grep -E "(print.*ANTHROPIC|log.*ANTHROPIC)"` — no matches (exit 1).

Non-hardware tests: 22 passed, 0 failed.
Hardware test gated: `HW_TESTS=1 pytest tests/hardware/test_generation_hw.py` — 1 passed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Layer-separation grep gate matched docstring text**
- **Found during:** Task 03-01-03 test run
- **Issue:** `grep -E "...codec..._pb2..."` on block_planner.py matched the module docstring phrase "codec layer" and the test's naive full-source scan also matched docstring text
- **Fix 1:** Rewrote block_planner.py docstring to avoid "codec" and "_pb2" terms while preserving intent
- **Fix 2:** Rewrote `test_no_codec_imports` to scan only `import`/`from` lines (regex match), not entire file source
- **Files modified:** src/qcai/block_planner.py, tests/test_block_planner.py

**2. [Rule 2 - Missing Critical] QCToneAIError root class absent from errors.py**
- **Found during:** Task 03-01-02 implementation
- **Issue:** Plan interfaces section references `QCToneAIError` as the root exception class, but Phase 1/2 errors.py did not define it (BlockNotFoundError etc. inherited directly from stdlib)
- **Fix:** Added `class QCToneAIError(Exception)` as root; GenerationError/ValidationError/NoAvailableSlotError inherit from it. Prior error classes unchanged.
- **Files modified:** src/qcai/errors.py

## Known Stubs

The following stubs are intentional Wave 0 placeholders — behavior implemented in later waves:

| File | Stub | Reason |
|------|------|--------|
| src/qcai/tone_director.py | `generate()` raises NotImplementedError | Wave 1 (plan 03-02) adds Anthropic client + retry loop |
| src/qcai/block_planner.py | `assemble()` raises NotImplementedError | Wave 1/2 (plans 03-02, 03-03) |
| src/qcai/block_planner.py | `validate_structure()` raises NotImplementedError | Wave 2 (plan 03-03) |
| src/qcai/ai_banks.py | `next_available_slot()` raises NotImplementedError | Wave 2 (plan 03-03) |
| src/qcai/ai_banks.py | `mark_used()` raises NotImplementedError | Wave 2 (plan 03-03) |
| BANK_G_SLOTS / BANK_H_SLOTS | range(48,56) / range(56,64) assumed | Verify on hardware in Wave 1 |

## Self-Check: PASSED

Files created:
- src/qcai/tone_spec.py: FOUND
- src/qcai/tone_director.py: FOUND
- src/qcai/block_planner.py: FOUND
- src/qcai/ai_banks.py: FOUND
- tests/test_tone_spec.py: FOUND
- tests/test_tone_director.py: FOUND
- tests/test_block_planner.py: FOUND
- tests/test_generation_integration.py: FOUND
- tests/hardware/test_generation_hw.py: FOUND

Commits:
- ec56685: feat(03-01): add ToneSpec dataclasses and JSON Schema builder
- 1f4bdbf: feat(03-01): add Phase 3 error types, source stubs, and anthropic dependency
- 6a7381d: feat(03-01): add Phase 3 test file skeletons
