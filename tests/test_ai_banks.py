"""Tests for AIBankManager.

Wave 2 (plan 03-03): JSON-backed slot tracking for Banks G and H.
All 7 behaviors tested using pytest's tmp_path fixture — no real state files.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from qcai.ai_banks import AIBankManager, BANK_G_SLOTS, BANK_H_SLOTS
from qcai.errors import NoAvailableSlotError


# ---------------------------------------------------------------------------
# Behavior 1: First available slot is 48 (first slot of Bank G)
# ---------------------------------------------------------------------------

class TestFirstAvailableSlot:
    """next_available_slot() returns 240 (default first slot, Bank 31A) when state file absent."""

    def test_first_slot_is_240_no_state_file(self, tmp_path):
        """AIBankManager returns 240 (Bank 31A, default first slot) when state file absent (Test 1)."""
        manager = AIBankManager(tmp_path / "banks.json")
        slot = manager.next_available_slot()
        assert slot == 240, f"Expected 240, got {slot}"


# ---------------------------------------------------------------------------
# Behavior 2: After mark_used(48), next_available_slot() returns 49
# ---------------------------------------------------------------------------

class TestSlotProgression:
    """Slots advance sequentially after mark_used()."""

    def test_after_mark_240_next_is_241(self, tmp_path):
        """After mark_used(240), next_available_slot() returns 241 (Test 2)."""
        manager = AIBankManager(tmp_path / "banks.json")
        manager.mark_used(240, "warm_blues")
        slot = manager.next_available_slot()
        assert slot == 241, f"Expected 241, got {slot}"

    def test_bank_31_exhausted_then_bank_32_starts(self, tmp_path):
        """After marking slots 240-247 used, next_available_slot() returns 248 (Test 3)."""
        manager = AIBankManager(tmp_path / "banks.json")
        for slot in range(240, 248):
            manager.mark_used(slot, f"preset_{slot}")
        next_slot = manager.next_available_slot()
        assert next_slot == 248, f"Expected 248 (first Bank 32 slot), got {next_slot}"


# ---------------------------------------------------------------------------
# Behavior 4: Both banks full raises NoAvailableSlotError with D-10 message
# ---------------------------------------------------------------------------

class TestFullBanksError:
    """NoAvailableSlotError raised with D-10 message when all 16 slots are full."""

    def test_full_banks_raises_no_available_slot_error(self, tmp_path):
        """After marking all 16 default slots (240-255) used, next_available_slot() raises NoAvailableSlotError (Test 4)."""
        manager = AIBankManager(tmp_path / "banks.json")
        for slot in range(240, 256):
            manager.mark_used(slot, f"preset_{slot}")

        with pytest.raises(NoAvailableSlotError) as exc_info:
            manager.next_available_slot()

        # D-10: message text is locked — verify it starts with the canonical phrase
        error_msg = str(exc_info.value)
        assert error_msg.startswith("Banks G and H are full"), (
            f"Expected D-10 message, got: {error_msg!r}"
        )

    def test_no_available_slot_error_default_message(self):
        """str(NoAvailableSlotError()) starts with 'Banks G and H are full' (D-10 lock)."""
        err = NoAvailableSlotError()
        assert str(err).startswith("Banks G and H are full"), (
            f"D-10 message not preserved: {str(err)!r}"
        )


# ---------------------------------------------------------------------------
# Behavior 5: Persistence — new instance reads existing marks
# ---------------------------------------------------------------------------

class TestStatePersistence:
    """State survives process restart (new AIBankManager on same file reads existing data)."""

    def test_state_persists_across_instances(self, tmp_path):
        """mark_used persists to JSON — new instance on same path reads existing marks (Test 5)."""
        state_path = tmp_path / "banks.json"

        # First instance marks slot 240
        m1 = AIBankManager(state_path)
        m1.mark_used(240, "warm_blues")

        # Second instance on the same path
        m2 = AIBankManager(state_path)
        next_slot = m2.next_available_slot()

        # Slot 240 was already used — next should be 241
        assert next_slot == 241, (
            f"Expected 241 (slot 240 was persisted by m1), got {next_slot}"
        )


# ---------------------------------------------------------------------------
# Behavior 6: mark_used outside 48-63 raises ValueError
# ---------------------------------------------------------------------------

class TestSlotBoundsCheck:
    """mark_used with slot outside 48-63 raises ValueError."""

    def test_slot_below_range_raises_value_error(self, tmp_path):
        """mark_used(239, ...) raises ValueError (slot 239 is below default range 240-255) (Test 6)."""
        manager = AIBankManager(tmp_path / "banks.json")
        with pytest.raises(ValueError):
            manager.mark_used(239, "out_of_range")

    def test_slot_above_range_raises_value_error(self, tmp_path):
        """mark_used(256, ...) raises ValueError (slot 256 is above default range 240-255) (Test 6b)."""
        manager = AIBankManager(tmp_path / "banks.json")
        with pytest.raises(ValueError):
            manager.mark_used(256, "out_of_range")

    def test_slot_zero_raises_value_error(self, tmp_path):
        """mark_used(0, ...) raises ValueError (not in AI banks) (Test 6c)."""
        manager = AIBankManager(tmp_path / "banks.json")
        with pytest.raises(ValueError):
            manager.mark_used(0, "out_of_range")


# ---------------------------------------------------------------------------
# Behavior 7: State file JSON structure has slot, name, assigned_at fields
# ---------------------------------------------------------------------------

class TestStateFileStructure:
    """State file JSON has the correct structure per mark_used spec."""

    def test_state_file_valid_json(self, tmp_path):
        """State file is valid JSON after mark_used (Test 7 — json.loads succeeds)."""
        state_path = tmp_path / "banks.json"
        manager = AIBankManager(state_path)
        manager.mark_used(242, "crunchy_metal")

        with open(state_path) as f:
            data = json.load(f)  # Must not raise

        assert isinstance(data, dict), "State file top-level must be a dict"
        assert "used_slots" in data, "State file must have 'used_slots' key"

    def test_state_file_contains_slot_name_and_timestamp(self, tmp_path):
        """State file entry has 'name' and 'assigned_at' (ISO timestamp) keys (Test 7b)."""
        state_path = tmp_path / "banks.json"
        manager = AIBankManager(state_path)
        manager.mark_used(245, "ambient_plini")

        with open(state_path) as f:
            data = json.load(f)

        entry = data["used_slots"].get("245")
        assert entry is not None, "State file must have an entry for slot 245"
        assert "name" in entry, f"Entry must have 'name' key: {entry}"
        assert "assigned_at" in entry, f"Entry must have 'assigned_at' key: {entry}"
        assert entry["name"] == "ambient_plini", (
            f"Expected preset name 'ambient_plini', got: {entry['name']!r}"
        )
        # assigned_at must be a non-empty ISO timestamp string
        assigned_at = entry["assigned_at"]
        assert isinstance(assigned_at, str) and len(assigned_at) > 0, (
            f"assigned_at must be a non-empty string, got: {assigned_at!r}"
        )
        # Verify ISO format contains 'T' separator (UTC ISO 8601)
        assert "T" in assigned_at, (
            f"assigned_at must be an ISO timestamp containing 'T', got: {assigned_at!r}"
        )
