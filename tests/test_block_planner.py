"""Tests for BlockPlanner.

Wave 0 scope: stub sanity tests + layer-separation enforcement.
Wave 1/2 (plans 03-02, 03-03) adds full assembly and validation tests.
"""

import pytest

from qcai.block_planner import BlockPlanner


class TestBlockPlannerStub:
    """Wave 0 sanity tests — stub raises NotImplementedError."""

    def test_stub_raises(self):
        """BlockPlanner.assemble must raise NotImplementedError in Wave 0."""
        with pytest.raises(NotImplementedError):
            BlockPlanner(None).assemble(None)

    def test_validate_structure_stub_raises(self):
        """BlockPlanner.validate_structure must raise NotImplementedError in Wave 0."""
        with pytest.raises(NotImplementedError):
            BlockPlanner(None).validate_structure(None)

    def test_instantiation_stores_catalog(self):
        """BlockPlanner stores the catalog reference."""
        planner = BlockPlanner("mock_catalog")
        assert planner._catalog == "mock_catalog"


class TestBlockPlannerLayerSeparation:
    """Enforce that block_planner.py never imports codec or protobuf modules.

    T-03-02 mitigation: AI layer must not reach below PresetGraph into codec/protobuf.
    """

    def test_no_codec_imports(self):
        """block_planner.py must not import the codec module or _pb2 modules.

        Only import lines are checked — docstring mentions are allowed.
        """
        source_path = (
            __file__.replace("test_block_planner.py", "")
            + "../src/qcai/block_planner.py"
        )
        import os
        import re

        abs_path = os.path.normpath(source_path)
        with open(abs_path) as f:
            lines = f.readlines()

        # Strip comment lines and collect only import statements
        import_lines = [
            line
            for line in lines
            if not line.strip().startswith("#")
            and re.match(r"^\s*(import|from)\s+", line)
        ]
        import_source = "".join(import_lines)
        assert "codec" not in import_source, (
            "block_planner.py must not import codec — found in import lines"
        )
        assert "_pb2" not in import_source, (
            "block_planner.py must not import _pb2 modules — found in import lines"
        )
