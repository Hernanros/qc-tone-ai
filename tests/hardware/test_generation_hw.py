"""Hardware tests for the Phase 3 AI generation pipeline.

These tests require a connected Quad Cortex device AND a valid ANTHROPIC_API_KEY.
They are skipped in CI and local runs unless both HW_TESTS=1 and ANTHROPIC_API_KEY
are set.

Run:
    HW_TESTS=1 ANTHROPIC_API_KEY=<key> uv run pytest tests/hardware/test_generation_hw.py -v

Manual preconditions (must be satisfied before running):
    1. Cortex Control is NOT running (USB session exclusivity).
    2. Quad Cortex is connected via USB and powered on.
    3. ANTHROPIC_API_KEY is exported in the shell.
    4. At least one slot in Bank G (slots 48-55) or Bank H (slots 56-63) is empty.
       If all 16 AI-bank slots are occupied, free one in Cortex Control first.
"""

import os
import pathlib

import pytest

from qcai.ai_banks import AIBankManager, BANK_G_SLOTS, BANK_H_SLOTS, _ALL_AI_SLOTS

# ---------------------------------------------------------------------------
# Module-level gate: skip unless HW_TESTS=1 AND ANTHROPIC_API_KEY is set
# ---------------------------------------------------------------------------

pytestmark = pytest.mark.skipif(
    os.environ.get("HW_TESTS") != "1" or not os.environ.get("ANTHROPIC_API_KEY"),
    reason="Requires HW_TESTS=1, ANTHROPIC_API_KEY, and a connected Quad Cortex",
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def clean_banks_file(tmp_path):
    """Return a tmp_path state file path that is guaranteed not to exist.

    This test must NOT pollute the user's real ~/.qcai/banks.json.
    Every test that calls bank_mgr must pass state_file=clean_banks_file.
    """
    return tmp_path / "banks.json"


# ---------------------------------------------------------------------------
# test_generation_hw_end_to_end
# ---------------------------------------------------------------------------

def test_generation_hw_end_to_end(clean_banks_file):
    """AIGEN-01 HW gate: qc build end-to-end with real device.

    Preconditions (must be satisfied before running this test):
        - ANTHROPIC_API_KEY exported in shell.
        - Quad Cortex connected via USB; Cortex Control NOT running.
        - At least one slot in Banks G or H is empty.

    Post-conditions (asserted after a successful run):
        - Exit code 0 (no exception raised).
        - The state file (tmp_path) now has exactly one entry.
        - The allocated slot is in BANK_G_SLOTS or BANK_H_SLOTS (48-63).

    Note: This test calls the build command function directly (not subprocess)
    for easier assertions. The USB session is opened inside cli.build().
    """
    from qcai import cli as cli_module
    from click.testing import CliRunner

    runner = CliRunner()
    result = runner.invoke(
        cli_module.main,
        [
            "build",
            "a clean amp with reverb",
            "--state-file", str(clean_banks_file),
        ],
        catch_exceptions=False,
    )

    # Post-condition 1: exit code 0
    assert result.exit_code == 0, (
        f"qc build exited non-zero ({result.exit_code}).\n"
        f"stdout: {result.stdout!r}\n"
        f"stderr: {result.stderr!r}"
    )

    # Post-condition 2: state file created with exactly one entry
    assert clean_banks_file.exists(), (
        "State file was not created after successful qc build"
    )
    bank_mgr = AIBankManager(str(clean_banks_file))
    used_slots = bank_mgr._state["used_slots"]
    assert len(used_slots) == 1, (
        f"Expected exactly 1 entry in state file after first build; got {len(used_slots)}"
    )

    # Post-condition 3: allocated slot is in AI bank range (48-63)
    slot = int(list(used_slots.keys())[0])
    assert slot in set(_ALL_AI_SLOTS), (
        f"Allocated slot {slot} is outside Banks G/H range (48-63)"
    )

    # Post-condition 4: slot is specifically in Bank G or Bank H
    assert slot in set(BANK_G_SLOTS) or slot in set(BANK_H_SLOTS), (
        f"Slot {slot} is not in Bank G (48-55) or Bank H (56-63)"
    )

    # Spot-check stdout contains expected D-08 summary fields
    assert "Preset:" in result.stdout, "stdout missing 'Preset:' line"
    assert "Slot:" in result.stdout, "stdout missing 'Slot:' line"
    assert "Signal chain:" in result.stdout, "stdout missing 'Signal chain:' line"
    assert "Scenes:" in result.stdout, "stdout missing 'Scenes:' line"


# ---------------------------------------------------------------------------
# test_generation_hw_bank_full_handling
# ---------------------------------------------------------------------------

@pytest.mark.skip(
    reason=(
        "Bank-full test requires filling all 16 real slots (48-63) on the device. "
        "This is a manual verification step: run qc build 17 times and verify the "
        "17th invocation prints to stderr: "
        "'Banks G and H are full. Move a preset in Cortex Control to free a slot.' "
        "and exits non-zero (exit code 1)."
    )
)
def test_generation_hw_bank_full_handling():
    """AIGEN-01 HW manual gate: D-10 message when banks are full.

    Manual verification steps:
        1. Fill all 16 slots in Banks G and H by running qc build 16 times.
        2. Run a 17th: `qc build "one more tone"`
        3. Expected stderr: "Banks G and H are full. Move a preset in Cortex Control
           to free a slot."
        4. Expected exit code: non-zero (1).
        5. Expected: Cortex Control shows no new preset in Banks G or H.
    """
    pass  # Manual verification — see skip reason above
