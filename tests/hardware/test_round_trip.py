"""Round-trip integration tests for the Quad Cortex USB protocol.

These tests require a physical Quad Cortex connected via USB and Cortex Control
NOT running. Set QCAI_HW_TEST=1 to enable. These are the phase gate tests for
Phase 1.

Gate: without QCAI_HW_TEST=1 the entire module is skipped — not an error.
Run: QCAI_HW_TEST=1 uv run pytest tests/hardware/test_round_trip.py -v
"""

import os

import pytest

from qcai.codec import ProtobufCodec
from qcai.proto import Preset_pb2
from qcai.session import SessionManager


@pytest.fixture(scope="module", autouse=True)
def require_hw():
    """Skip entire module unless QCAI_HW_TEST=1 is set.

    This guard prevents hardware tests from running in CI or offline environments
    where no Quad Cortex is attached.
    """
    if not os.environ.get("QCAI_HW_TEST"):
        pytest.skip(
            "Hardware tests require QCAI_HW_TEST=1 and connected QC",
            allow_module_level=True,
        )


def test_round_trip_no_corruption():
    """Read current preset, decode, re-encode, write back — verify no field corruption.

    Phase gate for PROT-04 (ProtobufCodec decode) + PROT-05 (ProtobufCodec encode).

    Steps:
      1. Connect to device.
      2. Read current preset (RecallPreset READ).
      3. Record original name, chain count, per-chain block counts.
      4. Decode BinaryPreset → PresetGraph.
      5. Re-encode PresetGraph → bytes.
      6. Verify re-encoded bytes parse without DecodeError.
      7. Assert name, chain count, and per-chain block counts are preserved.
      8. Write re-encoded preset back to device (no immediate read-back — Pitfall 4).
      9. Close session.

    T-06-02: test does NOT read back after write_preset (Pitfall 4 mitigation).
    T-06-03: session.close() called in try/finally — USB session released even on failure.
    """
    session = SessionManager()

    try:
        # Step 1: Connect
        session.connect()

        # Step 2: Read current preset from device
        binary_preset = session.read_current_preset()

        # Step 3: Record original values for assertion
        original_name = binary_preset.name
        original_chain_count = len(binary_preset.chains)
        original_block_counts = [len(c.models) for c in binary_preset.chains]

        # Step 4: Decode BinaryPreset → PresetGraph
        graph = ProtobufCodec.decode(binary_preset)

        # Step 5: Re-encode PresetGraph → bytes
        re_encoded_bytes = ProtobufCodec.encode(graph)

        # Step 6: Verify re-encoded bytes are valid protobuf (must not raise DecodeError)
        re_parsed = Preset_pb2.BinaryPreset.FromString(re_encoded_bytes)

        # Step 7: Assert structural preservation
        assert re_parsed.name == original_name, (
            f"Preset name corrupted: expected {original_name!r}, got {re_parsed.name!r}"
        )
        assert len(re_parsed.chains) == original_chain_count, (
            f"Chain count changed: expected {original_chain_count}, got {len(re_parsed.chains)}"
        )
        for i, expected_count in enumerate(original_block_counts):
            actual_count = len(re_parsed.chains[i].models)
            assert actual_count == expected_count, (
                f"Block count changed on chain {i}: expected {expected_count}, got {actual_count}"
            )

        # Step 8: Write back — no immediate read-back (T-06-02 / Pitfall 4)
        session.write_preset(graph)

    finally:
        # Step 9: T-06-03 — always release USB session, even on assertion failure
        session.close()
