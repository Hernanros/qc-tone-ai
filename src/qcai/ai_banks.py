"""AIBankManager: Tracks AI-generated preset slot usage in Banks G and H.

The Quad Cortex has 8 banks (A-H). Banks G and H are reserved for AI-generated
presets. This manager tracks which slots are used and finds the next available.

Bank G/H slot ranges assumed — verify on hardware during Wave 1 implementation.

Wave 0 scope: stub only — full implementation in Wave 2 (plan 03-03).
"""

from qcai.errors import NoAvailableSlotError  # noqa: F401

# Bank G: slots 48-55 (8 slots)
# Bank H: slots 56-63 (8 slots)
# Note: Bank G/H slot ranges assumed — verify on hardware during Wave 1 implementation.
BANK_G_SLOTS = range(48, 56)
BANK_H_SLOTS = range(56, 64)


class AIBankManager:
    """Manages AI-generated preset slot allocation in Banks G and H.

    Persists slot usage to a JSON state file so allocations survive process
    restarts. Banks G and H provide 16 total slots (8 each).

    Usage (Wave 2+):
        manager = AIBankManager("/path/to/ai_banks.json")
        slot = manager.next_available_slot()
        manager.mark_used(slot, "Plini ambient clean")

    Wave 0 behavior: stubs raise NotImplementedError. State file path is
    stored for Wave 2 implementation.
    """

    def __init__(self, state_file_path: str):
        """Initialize AIBankManager.

        Args:
            state_file_path: Path to JSON state file tracking slot usage.
                             Created on first write if it does not exist.
        """
        self._state_file_path = state_file_path

    def next_available_slot(self) -> int:
        """Find the next free slot in Banks G or H.

        Searches Bank G first (slots 48-55), then Bank H (slots 56-63).

        Returns:
            Slot index (integer 48-63) of the first free slot.

        Raises:
            NoAvailableSlotError: Both banks are full.

        Note:
            Implemented in Wave 2 (plan 03-03).
        """
        raise NotImplementedError("Implemented in Wave 2 (plan 03-03)")

    def mark_used(self, slot: int, preset_name: str) -> None:
        """Mark a slot as used by a named preset.

        Args:
            slot: Slot index (48-63) to mark as used.
            preset_name: Human-readable preset name for the state file.

        Note:
            Implemented in Wave 2 (plan 03-03).
        """
        raise NotImplementedError("Implemented in Wave 2 (plan 03-03)")
