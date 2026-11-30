---
phase: 01-protocol-foundation
plan: 05
subsystem: codec
tags: [python, codec, protobuf, tdd, round-trip, encode, decode, absent-fields]

requires:
  - 01-04

provides:
  - "ProtobufCodec.decode: full decode of all PresetGraph fields including params (scene_values, scene_mode, expression)"
  - "ProtobufCodec.encode: PresetGraph → bytes, pure conversion, no I/O, no defaults injection"
  - "ProtobufCodec.decode_bytes: bytes → PresetGraph with gzip detection"
  - "Absent-field safety: Chain.row → chain index, Model.column → model index, Param.index → param position"
  - "Round-trip stability: encode(decode(X)) preserves name, chain count, block count, param count, layout codes, scene labels"
  - "tests/test_codec.py: 32 codec tests all passing; 81 offline tests total"
  - "tests/conftest.py: realistic BinaryPreset fixture (2 chains × 3 models × 2 params, intentional absent fields)"

affects: [01-06, all-phases]

tech-stack:
  added:
    - "gzip (stdlib) — decode_bytes gzip detection via magic bytes \\x1f\\x8b"
  patterns:
    - "TDD RED/GREEN: failing tests committed before implementation"
    - "ProtobufCodec static methods only: no instance state, no I/O, no side effects (CLAUDE.md constraint)"
    - "Absent-field fallback via HasField(): proto3 optional scalar fields; positional index for row/column/param.index"
    - "encode sets scalar fields only when differing from proto defaults (round-trip-stable)"
    - "encode: scene_labels extended only when any label is non-empty (avoids padding noise in wire bytes)"
    - "decode_bytes: checks raw[:2] == b'\\x1f\\x8b' for gzip magic before ParseFromString"
    - "scope=module fixture: BinaryPreset built once per test module, not per test"

key-files:
  modified:
    - "src/qcai/codec.py — full decode (all PresetGraph fields + params); encode (PresetGraph → bytes); decode_bytes (gzip-aware)"
    - "tests/conftest.py — replaced placeholder fixture with realistic BinaryPreset (scope=module)"
  created:
    - "tests/test_codec.py — 32 codec tests: decode, absent-fields, edge cases, encode, round-trip, stability"

key-decisions:
  - "scope=module for fake_binary_preset: fixture is immutable; module scope avoids rebuilding proto object per test"
  - "encode sets scene_labels only when any label is non-empty: avoids encoding 8 empty strings as noise; preserves round-trip fidelity for presets with real labels"
  - "encode sets tempo only when != 120: aligns with 'set only when non-default' policy; 120 is the QC default BPM"
  - "decode_bytes is a separate static method: separation of I/O concern (bytes parsing) from proto decoding; keeps decode() pure"
  - "None in scene_values → empty ParamValue (no oneof set): T-05-03 disposition is accept; protobuf handles gracefully"

requirements-completed: [PROT-04, PROT-05]

duration: 8min
completed: 2026-11-30
---

# Phase 1 Plan 05: ProtobufCodec Full Implementation Summary

**Full ProtobufCodec decode of all PresetGraph fields including params with Pitfall 9 absent-field safety (row/column/index → position), plus pure encode(PresetGraph) → bytes with round-trip stability; 32 new codec tests, 81 total offline tests passing**

## Performance

- **Duration:** ~8 min
- **Completed:** 2026-11-30
- **Tasks:** 2 (both TDD)
- **Files modified:** 3

## Accomplishments

- codec.py: Full `decode()` — all PresetGraph scalar fields, repeated fields, map fields (stomp_labels/stomp_is_momentary), and full param decode (ParamGraph with scene_values, scene_mode, expression, expression_min/max, is_led)
- codec.py: Pitfall 9 absent-field safety in decode — `chain.HasField("row")` → chain index; `model.HasField("column")` → model index; `param.HasField("index")` → param position
- codec.py: `decode_bytes(raw: bytes)` — checks `raw[:2] == b"\x1f\x8b"` for gzip, decompresses if needed, then ParseFromString
- codec.py: Full `encode(graph: PresetGraph) → bytes` — builds BinaryPreset proto, sets scalar fields only when non-default, extends repeated fields only when non-empty, serializes with SerializeToString()
- codec.py: encode sets chain.row, model.column, param.index always (preserving values decoded from absent-field fallback); encode sets param scene_values as ParamValue oneofs (float/int/str dispatch)
- conftest.py: Replaced placeholder with realistic `fake_binary_preset` fixture (scope=module) — 2 chains × 3 models × 2 params; intentionally absent Chain.row on chain 0, absent Model.column on first model per chain, absent Param.index on first param per model
- tests/test_codec.py: 32 tests covering decode basic fields, absent-field fallback, edge cases (empty preset, scene_values, gzip, plain bytes), encode validity, round-trip field preservation (name/chain/block/param/layout/scene_labels), encode-decode stability

## Task Commits

1. **Task 1 RED** — `d26e81c` — `test(01-05): add failing codec tests for decode/encode/round-trip (RED)`
2. **Task 1+2 GREEN** — `18f84f6` — `feat(01-05): implement full ProtobufCodec decode + encode with round-trip support`

## Files Created/Modified

- `src/qcai/codec.py` — full decode (all fields + params), encode (pure conversion), decode_bytes (gzip-aware); NotImplementedError removed
- `tests/conftest.py` — realistic BinaryPreset fixture replacing placeholder
- `tests/test_codec.py` — 32 codec tests (new file)

## Decisions Made

- **scope=module for fake_binary_preset:** Fixture is immutable and expensive to build relative to test overhead. Module scope builds once per test module. Session scope would be valid too, but module is more conventional for proto objects.
- **encode: set scene_labels only when any label is non-empty:** Round-trip fidelity requires not encoding 8 empty strings as wire noise. Presets with real labels have them extended; empty presets produce no scene_labels wire bytes.
- **decode_bytes as separate static method:** Separates the I/O-adjacent concern (bytes → proto parse + gzip) from the pure proto-to-graph decode(). Keeps decode() testable with synthetic BinaryPreset objects directly.

## Deviations from Plan

None — plan executed exactly as written.

## Threat Mitigations Implemented

| ID | Mitigation |
|----|-----------|
| T-05-01 | HasField() for every optional scalar in decode; row/column/index fallback to positional index (Pitfall 9) |
| T-05-02 | encode sets proto fields only when PresetGraph field differs from proto default; pure conversion (CLAUDE.md ProtobufCodec-is-pure) |
| T-05-03 | None param values emit empty ParamValue (no oneof set); accepted disposition |

## Known Stubs

None — this plan closes the last stub from Plan 04 (`ProtobufCodec.encode` NotImplementedError).

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes. The codec is a pure in-memory conversion layer with no trust boundary exposure.

## Self-Check: PASSED

- src/qcai/codec.py exists (modified): FOUND
- tests/conftest.py exists (modified): FOUND
- tests/test_codec.py exists (created): FOUND
- Commit d26e81c exists (RED): FOUND
- Commit 18f84f6 exists (GREEN): FOUND
- `uv run pytest tests/test_codec.py -x -q` exits 0: PASS (32 tests)
- `uv run pytest tests/ --ignore=tests/hardware -x -q` exits 0: PASS (81 tests)
- `from qcai.codec import ProtobufCodec; print(ProtobufCodec.encode, ProtobufCodec.decode)` works: PASS
- encode(decode(fake_binary_preset)) → ParseFromString succeeds: PASS (test_encode_valid_protobuf)
- Round-trip name/chain/block/param counts preserved: PASS
- layout_code_1/2 preserved: PASS
- scene_labels preserved: PASS
- encode → decode → encode identical bytes (stability): PASS
- None-safe: absent Chain.row → chain index: PASS (test_decode_absent_chain_row_uses_chain_index_0/1)

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
