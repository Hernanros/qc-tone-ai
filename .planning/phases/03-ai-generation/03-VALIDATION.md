---
phase: 3
slug: ai-generation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-11-30
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/ -x -q --ignore=tests/hardware` |
| **Full suite command** | `pytest tests/ -q --ignore=tests/hardware` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q --ignore=tests/hardware`
- **After every plan wave:** Run `pytest tests/ -q --ignore=tests/hardware`
- **Before `/gsd:verify-work`:** Full suite + `HW_TESTS=1 pytest tests/hardware/test_generation_hw.py`
- **Max feedback latency:** ~15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 03-xx-01 | scaffold | 0 | AIGEN-01 | — | N/A | unit (mock) | `pytest tests/test_tone_director.py::test_generate_returns_tone_spec -x` | ❌ W0 | ⬜ pending |
| 03-xx-02 | scaffold | 0 | AIGEN-02 | T-hallucinated-hash | Catalog hash validated before USB write | unit | `pytest tests/test_block_planner.py::test_invalid_hash_raises -x` | ❌ W0 | ⬜ pending |
| 03-xx-03 | scaffold | 0 | AIGEN-02 | T-hallucinated-hash | Retry loop fires with structured error message | unit (mock) | `pytest tests/test_tone_director.py::test_retry_on_invalid_hash -x` | ❌ W0 | ⬜ pending |
| 03-xx-04 | scaffold | 0 | AIGEN-02 | T-hallucinated-hash | GenerationError raised after 3 retries | unit (mock) | `pytest tests/test_tone_director.py::test_hard_fail_after_3_retries -x` | ❌ W0 | ⬜ pending |
| 03-xx-05 | scaffold | 0 | AIGEN-03 | — | N/A | unit (mock) | `pytest tests/test_tone_director.py::test_expression_pedal_assigned -x` | ❌ W0 | ⬜ pending |
| 03-xx-06 | scaffold | 0 | AIGEN-04 | — | N/A | unit | `pytest tests/test_tone_spec.py::test_scene_config_exactly_8 -x` | ❌ W0 | ⬜ pending |
| 03-xx-07 | scaffold | 0 | AIGEN-05 | — | N/A | unit | `pytest tests/test_block_planner.py::test_stomp_assignments_created -x` | ❌ W0 | ⬜ pending |
| 03-xx-08 | scaffold | 0 | AIGEN-06 | — | N/A | unit | `pytest tests/test_tone_spec.py::test_global_settings_complete -x` | ❌ W0 | ⬜ pending |
| 03-xx-09 | integration | 1 | AIGEN-01 | T-hallucinated-hash | mock API + real catalog → ProtobufCodec.encode() succeeds | integration | `pytest tests/test_generation_integration.py::test_full_pipeline_no_device -x` | ❌ W0 | ⬜ pending |
| 03-xx-hw | hw gate | final | AIGEN-01 | — | preset pushed to device without protobuf error | hw integration | `HW_TESTS=1 pytest tests/hardware/test_generation_hw.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `src/qcai/tone_spec.py` — `ToneSpec`, `EffectSpec`, `SceneSpec`, `StompGroup`, `ExpressionSpec`, `GlobalSettings` dataclasses
- [ ] `src/qcai/tone_director.py` — stub class `ToneDirector` (import-safe, raises `NotImplementedError`)
- [ ] `src/qcai/block_planner.py` — stub class `BlockPlanner` (import-safe, raises `NotImplementedError`)
- [ ] `src/qcai/ai_banks.py` — stub class `AIBankManager` (import-safe)
- [ ] `src/qcai/errors.py` — add `GenerationError`, `ValidationError` (extend existing module)
- [ ] `tests/test_tone_director.py` — stubs for AIGEN-01, AIGEN-02 (retry/hard-fail), AIGEN-03
- [ ] `tests/test_block_planner.py` — stubs for AIGEN-02 (validation), AIGEN-05
- [ ] `tests/test_tone_spec.py` — stubs for AIGEN-04, AIGEN-06
- [ ] `tests/test_generation_integration.py` — full pipeline stub (mock API + real catalog)
- [ ] `tests/hardware/test_generation_hw.py` — hardware push gate stub

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Generated preset sounds reasonable in Cortex Control | AIGEN-01 | Subjective audio quality; no programmatic measure | Connect QC, run `qc build "Fender-style clean"`, open Cortex Control, compare signal chain to description |
| AI bank slot appears in correct bank (G or H) in Cortex Control | D-09 | Requires visual inspection of device preset list | After `qc build`, open Cortex Control, verify preset lands in bank G or H slot 0 (first run) |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
