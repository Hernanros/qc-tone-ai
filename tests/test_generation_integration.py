"""Integration tests for the Phase 3 generation pipeline.

Wave 0 scope: import sanity only.
Wave 3 (plan 03-04) fills in real end-to-end generation integration tests.
"""

from qcai.tone_director import ToneDirector
from qcai.block_planner import BlockPlanner
from qcai.ai_banks import AIBankManager


class TestGenerationImports:
    """Wave 0 placeholder — verify all three classes are importable."""

    def test_imports_only(self):
        """All three generation classes must be importable without error."""
        assert ToneDirector is not None
        assert BlockPlanner is not None
        assert AIBankManager is not None
