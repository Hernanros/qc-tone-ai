"""AIBankManager: Tracks AI-generated preset slot usage.

Allocates slots within configurable bank ranges in the user's "My Presets" folder.
Default range: Banks 31-32 (slots 240-255) — high-numbered banks unlikely to have
existing presets. Override via AIBankManager(state_file, slot_range=range(X, Y)).

Slot ↔ bank mapping (32 banks × 8 presets per bank, 0-indexed positions):
  slot = (bank_number - 1) * 8 + preset_offset   where A=0, B=1 … H=7
  Bank 31A = slot 240, Bank 31H = slot 247, Bank 32A = slot 248, Bank 32H = slot 255

Security (T-03-12): Malformed JSON state file falls back to empty state — does
NOT crash. Atomic write via os.replace prevents partial-file corruption.
"""

import datetime
import json
import os
import sys

from qcai.errors import NoAvailableSlotError

# Default AI preset range: Banks 31-32 (slots 240-255 in "My Presets")
# High-numbered banks are most likely to be empty on a user's device.
# Override by passing slot_range to AIBankManager.__init__.
BANK_G_SLOTS = range(240, 248)   # Bank 31 A-H  (kept for legacy compat name)
BANK_H_SLOTS = range(248, 256)   # Bank 32 A-H

# Combined ordered slot list: Bank 31 first, then 32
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

    def __init__(self, state_file_path, slot_range=None):
        """Initialize AIBankManager.

        Args:
            state_file_path: Path-like or str pointing to the JSON state file.
                             Created on first write if it does not exist.
            slot_range: Optional range/list of slot indices to allocate within.
                        Defaults to slots 240-255 (Banks 31-32 in "My Presets").
                        Example: range(240, 256) or [248, 249, 250, 251].
        """
        self.state_file_path = str(state_file_path)
        if slot_range is not None:
            self._slots = list(slot_range)
            self._slots_set = set(self._slots)
        else:
            self._slots = _ALL_AI_SLOTS
            self._slots_set = _ALL_AI_SLOTS_SET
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
        """Find the next free slot in the configured range.

        Returns:
            Slot index of the first untracked slot in self._slots.

        Raises:
            NoAvailableSlotError: All configured slots are used.
                                  Message text is per D-10 (locked for CLI display).
        """
        used = {int(k) for k in self._state["used_slots"].keys()}
        for slot in self._slots:
            if slot not in used:
                return slot
        raise NoAvailableSlotError()  # D-10: default message per locked constant

    def mark_used(self, slot: int, preset_name: str) -> None:
        """Mark a slot as used by a named preset and persist to state file.

        Args:
            slot: Slot index (must be within the configured slot range).
            preset_name: Human-readable preset name stored in the state file.

        Raises:
            ValueError: If slot is outside the configured range.
        """
        if slot not in self._slots_set:
            raise ValueError(
                f"Slot {slot} not in configured AI bank range {self._slots}"
            )
        self._state["used_slots"][str(slot)] = {
            "name": preset_name,
            "assigned_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        self._save_state()

    def all_candidate_slots(self):
        """Yield all configured AI bank slots in allocation order."""
        yield from self._slots

    def is_used(self, slot: int) -> bool:
        """Return True if this slot is already tracked as used by us."""
        return str(slot) in self._state["used_slots"]

    def reset_state(self) -> None:
        """Clear all tracked slot usage and persist the empty state.

        Call when next_available_slot() raises NoAvailableSlotError but the
        device may have free slots (e.g., user deleted presets in Cortex Control).
        The SlotOccupiedError guard in write_preset protects against overwriting
        real device presets — this only resets our local tracking.
        """
        self._state = {"used_slots": {}}
        self._save_state()

    def evict_oldest(self) -> int:
        """Remove the oldest tracked slot from state and return its index.

        Call this when next_available_slot() raises NoAvailableSlotError to
        reclaim the oldest AI-generated preset slot for reuse.

        Returns:
            Slot index of the evicted entry.

        Raises:
            NoAvailableSlotError: If the state has no tracked slots to evict
                                  (should not happen in practice).
        """
        used = self._state["used_slots"]
        if not used:
            raise NoAvailableSlotError()
        # Sort by assigned_at timestamp; evict the oldest
        oldest_key = min(
            used.keys(),
            key=lambda k: used[k].get("assigned_at", ""),
        )
        oldest_slot = int(oldest_key)
        del self._state["used_slots"][oldest_key]
        self._save_state()
        return oldest_slot
