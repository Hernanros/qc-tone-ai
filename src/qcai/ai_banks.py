"""AIBankManager: Tracks AI-generated preset slot usage in Banks G and H.

The Quad Cortex has 8 banks (A-H). Banks G and H are reserved for AI-generated
presets. This manager tracks which slots are used and finds the next available.

Bank G/H slot ranges assumed (48-55, 56-63). Verify on hardware during Wave 3
(plan 03-04).

Security (T-03-12): Malformed JSON state file falls back to empty state — does
NOT crash. Atomic write via os.replace prevents partial-file corruption.
"""

import datetime
import json
import os
import sys

from qcai.errors import NoAvailableSlotError

# Bank G: slots 48-55 (8 slots)
# Bank H: slots 56-63 (8 slots)
# Note: Bank G/H slot ranges assumed — verify on hardware during Wave 3 (plan 03-04).
BANK_G_SLOTS = range(48, 56)
BANK_H_SLOTS = range(56, 64)

# Combined ordered slot list: G first, then H
_ALL_AI_SLOTS = list(BANK_G_SLOTS) + list(BANK_H_SLOTS)
_ALL_AI_SLOTS_SET = set(_ALL_AI_SLOTS)


class AIBankManager:
    """Manages AI-generated preset slot allocation in Banks G and H.

    Persists slot usage to a JSON state file so allocations survive process
    restarts. Banks G and H provide 16 total slots (8 each).

    State file format:
        {
            "used_slots": {
                "<slot_int>": {"name": "<preset_name>", "assigned_at": "<iso_ts>"},
                ...
            }
        }

    Usage:
        manager = AIBankManager("/path/to/ai_banks.json")
        slot = manager.next_available_slot()
        manager.mark_used(slot, "Plini ambient clean")

    Security (T-03-12):
        - Malformed JSON falls back to empty state (never crashes on bad file).
        - Atomic write: temporary file + os.replace avoids partial-write corruption.
    """

    def __init__(self, state_file_path):
        """Initialize AIBankManager.

        Args:
            state_file_path: Path-like or str pointing to the JSON state file.
                             Created on first write if it does not exist.
        """
        self.state_file_path = str(state_file_path)
        self._state = self._load_state()

    def _load_state(self) -> dict:
        """Load state from JSON file; return empty state on miss or malformed JSON.

        Security (T-03-12): Malformed JSON is caught and replaced with empty state
        rather than crashing the process.

        Returns:
            dict with "used_slots" key (may be empty).
        """
        if not os.path.exists(self.state_file_path):
            return {"used_slots": {}}
        try:
            with open(self.state_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Ensure the expected structure is present
            if not isinstance(data, dict) or "used_slots" not in data:
                print(
                    f"WARNING: ai_banks state file {self.state_file_path!r} has unexpected "
                    f"structure — resetting to empty state.",
                    file=sys.stderr,
                )
                return {"used_slots": {}}
            return data
        except (json.JSONDecodeError, OSError) as exc:
            # T-03-12: malformed JSON or read error — fall back to empty state
            print(
                f"WARNING: ai_banks state file {self.state_file_path!r} could not be loaded "
                f"({exc!r}) — resetting to empty state.",
                file=sys.stderr,
            )
            return {"used_slots": {}}

    def _save_state(self) -> None:
        """Atomically persist state to JSON file.

        Uses a temporary file + os.replace for atomic-ish write (T-03-12).
        Parent directory is created if absent.
        """
        parent = os.path.dirname(self.state_file_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        tmp_path = self.state_file_path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(self._state, f, indent=2)
            os.replace(tmp_path, self.state_file_path)
        except OSError:
            # Clean up tmp file if replace failed
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            raise

    def next_available_slot(self) -> int:
        """Find the next free slot in Banks G or H.

        Searches Bank G first (slots 48-55), then Bank H (slots 56-63).

        Returns:
            Slot index (integer 48-63) of the first free slot.

        Raises:
            NoAvailableSlotError: Both banks are full (all 16 slots used).
                                  Message text is per D-10 (locked for CLI display).
        """
        used = {int(k) for k in self._state["used_slots"].keys()}
        for slot in _ALL_AI_SLOTS:
            if slot not in used:
                return slot
        raise NoAvailableSlotError()  # D-10: default message per locked constant

    def mark_used(self, slot: int, preset_name: str) -> None:
        """Mark a slot as used by a named preset and persist to state file.

        Args:
            slot: Slot index (must be 48-63 — within Banks G or H).
            preset_name: Human-readable preset name stored in the state file.

        Raises:
            ValueError: If slot is outside the AI bank range 48-63.
        """
        if slot not in _ALL_AI_SLOTS_SET:
            raise ValueError(
                f"Slot {slot} not in AI banks (G: 48-55, H: 56-63)"
            )
        self._state["used_slots"][str(slot)] = {
            "name": preset_name,
            "assigned_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        self._save_state()

    def all_candidate_slots(self):
        """Yield all AI bank slots in allocation order (Bank G first, then H)."""
        yield from _ALL_AI_SLOTS

    def is_used(self, slot: int) -> bool:
        """Return True if this slot is already tracked as used by us."""
        return str(slot) in self._state["used_slots"]
