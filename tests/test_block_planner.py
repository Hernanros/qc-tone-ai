"""Tests for BlockPlanner.

Wave 1 (plan 03-02): full assembly and hash-validation tests.

Uses a minimal in-memory MockCatalog that accepts a known-hash set and
raises BlockNotFoundError on unknown hashes — no SQLite required.
"""

from __future__ import annotations

import os
import re

import pytest

from qcai.block_planner import BlockPlanner
from qcai.errors import BlockNotFoundError, ValidationError
from qcai.models import PresetGraph, StompAssignment
from qcai.tone_spec import (
    ToneSpec, EffectSpec, ExpressionSpec, GlobalSettings,
    ParamValue, SceneSpec, StompGroup,
)


# ---------------------------------------------------------------------------
# MockCatalog — in-memory catalog for tests
# ---------------------------------------------------------------------------

class MockCatalog:
    """Minimal BlockCatalog substitute for tests.

    Accepts a set of valid hashes. lookup_by_hash returns a stub CatalogEntry
    on hit and raises BlockNotFoundError on miss.
    """

    def __init__(self, valid_hashes: set[int]):
        self._valid_hashes = valid_hashes

    def lookup_by_hash(self, hash_val: int):
        if hash_val not in self._valid_hashes:
            raise BlockNotFoundError(hash_val)
        from types import SimpleNamespace
        return SimpleNamespace(block_hash=hash_val, name="StubBlock", category="amp")

    def lookup_by_category(self, category: str):
        # Return FX_HASH stub for any category so auto-fill has something to pick
        from types import SimpleNamespace
        if FX_HASH in self._valid_hashes:
            return [SimpleNamespace(block_hash=FX_HASH, name="StubFX", category=category)]
        return []


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

AMP_HASH = 0x11111111
CAB_HASH = 0x22222222
FX_HASH = 0x33333333
FX2_HASH = 0x44444444
UNKNOWN_HASH = 0xDEADBEEF

VALID_HASHES = {AMP_HASH, CAB_HASH, FX_HASH, FX2_HASH}


def _make_valid_spec(effects=None, expression_pedal=None, stomp_groups=None):
    """Return a ToneSpec with valid hashes and 8 scenes."""
    if effects is None:
        effects = []
    if stomp_groups is None:
        stomp_groups = []
    if expression_pedal is None:
        expression_pedal = ExpressionSpec(
            block_slot="amp", param_index=0, min_val=0.0, max_val=1.0,
            assignment_type="volume",
        )
    return ToneSpec(
        amp_hash=AMP_HASH,
        cab_hash=CAB_HASH,
        effects=effects,
        scene_config=[SceneSpec(name=f"Scene {chr(65 + i)}") for i in range(8)],
        stomp_groups=stomp_groups,
        expression_pedal=expression_pedal,
        global_settings=GlobalSettings(
            input_impedance="1M",
            noise_gate_threshold=-80.0,
            output_routing="stereo",
        ),
        tone_description="test tone",
    )


# ---------------------------------------------------------------------------
# Test: hash validation (T-03-03)
# ---------------------------------------------------------------------------

class TestBlockPlannerHashValidation:
    """Hash validation must fire before any PresetGraph construction."""

    def test_invalid_amp_hash_raises_validation_error(self):
        """ValidationError when amp_hash is not in catalog (Test 1)."""
        catalog = MockCatalog(valid_hashes={CAB_HASH, FX_HASH})
        spec = _make_valid_spec()
        spec = ToneSpec(
            amp_hash=UNKNOWN_HASH,
            cab_hash=CAB_HASH,
            effects=[],
            scene_config=[SceneSpec(name=f"S{i}") for i in range(8)],
            stomp_groups=[],
            expression_pedal=ExpressionSpec(
                block_slot="amp", param_index=0, min_val=0.0, max_val=1.0,
                assignment_type="volume",
            ),
            global_settings=GlobalSettings("1M", -80.0, "stereo"),
            tone_description="test",
        )
        planner = BlockPlanner(catalog)
        with pytest.raises(ValidationError) as exc_info:
            planner.assemble(spec)
        assert f"0x{UNKNOWN_HASH:08X}" in str(exc_info.value)

    def test_invalid_cab_hash_raises_validation_error(self):
        """ValidationError when cab_hash is not in catalog (Test 2)."""
        catalog = MockCatalog(valid_hashes={AMP_HASH, FX_HASH})
        spec = ToneSpec(
            amp_hash=AMP_HASH,
            cab_hash=UNKNOWN_HASH,
            effects=[],
            scene_config=[SceneSpec(name=f"S{i}") for i in range(8)],
            stomp_groups=[],
            expression_pedal=ExpressionSpec(
                block_slot="cab", param_index=0, min_val=0.0, max_val=1.0,
                assignment_type="volume",
            ),
            global_settings=GlobalSettings("1M", -80.0, "stereo"),
            tone_description="test",
        )
        planner = BlockPlanner(catalog)
        with pytest.raises(ValidationError) as exc_info:
            planner.assemble(spec)
        assert f"0x{UNKNOWN_HASH:08X}" in str(exc_info.value)

    def test_invalid_effect_hash_raises_validation_error(self):
        """ValidationError when effect.block_hash is not in catalog (Test 3)."""
        catalog = MockCatalog(valid_hashes={AMP_HASH, CAB_HASH})
        spec = _make_valid_spec(effects=[
            EffectSpec(block_hash=UNKNOWN_HASH, category="delay", position="post"),
        ])
        planner = BlockPlanner(catalog)
        with pytest.raises(ValidationError) as exc_info:
            planner.assemble(spec)
        assert f"0x{UNKNOWN_HASH:08X}" in str(exc_info.value)

    def test_valid_spec_returns_preset_graph(self):
        """All valid hashes: assemble() returns a PresetGraph instance (Test 4)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = _make_valid_spec(effects=[
            EffectSpec(block_hash=FX_HASH, category="delay", position="post"),
        ])
        planner = BlockPlanner(catalog)
        graph = planner.assemble(spec)
        assert isinstance(graph, PresetGraph)
        # Graph has 1 chain (no pre-effects in this spec, so row 1 is omitted)
        assert len(graph.chains) >= 1
        all_hashes = [b.model_hash for c in graph.chains for b in c.blocks]
        assert AMP_HASH in all_hashes
        assert CAB_HASH in all_hashes
        assert FX_HASH in all_hashes

    def test_block_hash_not_remapped(self):
        """BlockGraph.model_hash matches input ToneSpec hash — no silent remapping (Test 5)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = _make_valid_spec(effects=[
            EffectSpec(block_hash=FX_HASH, category="delay", position="post"),
        ])
        planner = BlockPlanner(catalog)
        graph = planner.assemble(spec)
        all_blocks = [b for c in graph.chains for b in c.blocks]
        amp_block = next(b for b in all_blocks if b.model_hash == AMP_HASH)
        cab_block = next(b for b in all_blocks if b.model_hash == CAB_HASH)
        fx_block = next(b for b in all_blocks if b.model_hash == FX_HASH)
        # Hashes preserved exactly
        assert amp_block.model_hash == AMP_HASH
        assert cab_block.model_hash == CAB_HASH
        assert fx_block.model_hash == FX_HASH


# ---------------------------------------------------------------------------
# Test: layer separation (T-03-02)
# ---------------------------------------------------------------------------

class TestBlockPlannerLayerSeparation:
    """Enforce that block_planner.py never imports codec or protobuf modules.

    T-03-02 mitigation: AI layer must not reach below PresetGraph into codec/protobuf.
    """

    def test_no_codec_imports(self):
        """block_planner.py must not import the codec module or _pb2 modules (Test 6).

        Only import lines are checked — docstring and comment mentions are allowed.
        """
        abs_path = os.path.normpath(
            os.path.join(os.path.dirname(__file__), "..", "src", "qcai", "block_planner.py")
        )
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


# ---------------------------------------------------------------------------
# Test: expression pedal wiring
# ---------------------------------------------------------------------------

class TestBlockPlannerExpressionPedal:
    """Expression pedal is wired into the target block's params (Test 7)."""

    def test_expression_pedal_assigned(self):
        """Expression pedal gets ParamGraph with expression_min/expression_max (Test 7)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        # Expression pedal points to column 0 (amp = slot "amp")
        ep = ExpressionSpec(
            block_slot="amp",
            param_index=3,
            min_val=0.1,
            max_val=0.9,
            assignment_type="gain",
        )
        spec = _make_valid_spec(expression_pedal=ep)
        planner = BlockPlanner(catalog)
        graph = planner.assemble(spec)

        all_blocks = [b for c in graph.chains for b in c.blocks]
        amp_block = next(b for b in all_blocks if b.model_hash == AMP_HASH)
        # Amp must have an expression ParamGraph entry
        ep_params = [p for p in amp_block.params if p.expression_min is not None]
        assert len(ep_params) == 1, (
            f"Expected 1 expression param on amp block, got {len(ep_params)}"
        )
        ep_param = ep_params[0]
        assert ep_param.expression_min == 0.1
        assert ep_param.expression_max == 0.9


# ---------------------------------------------------------------------------
# Test: stomp assignments
# ---------------------------------------------------------------------------

class TestBlockPlannerStompAssignments:
    """Stomp assignments are built from stomp_groups (Test 8)."""

    def test_stomp_assignments_created(self):
        """stomp_assignments list has exactly 2 entries with correct stomp_index (Test 8)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        # Two stomp_groups: stomp 0 -> amp (column 3 in spaced layout), stomp 1 -> fx (column 6)
        effects = [EffectSpec(block_hash=FX_HASH, category="delay", position="post")]
        stomps = [
            StompGroup(stomp_index=0, block_slot="amp"),
            StompGroup(stomp_index=1, block_slot=6),  # post_start col
        ]
        spec = _make_valid_spec(effects=effects, stomp_groups=stomps)
        planner = BlockPlanner(catalog)
        graph = planner.assemble(spec)

        assert len(graph.stomp_assignments) == 2
        indices = {sa.stomp_index for sa in graph.stomp_assignments}
        assert indices == {0, 1}


# ---------------------------------------------------------------------------
# Test: validate_structure (D-13) — Wave 2 (plan 03-03)
# ---------------------------------------------------------------------------

class TestValidateStructure:
    """validate_structure() enforces D-13: amp, cab, no duplicate effect categories."""

    def test_valid_spec_returns_empty_violations(self):
        """validate_structure returns [] for a spec with amp + cab + 2+ effects, no duplicate categories (Test 1)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = _make_valid_spec(effects=[
            EffectSpec(block_hash=FX_HASH, category="Delay", position="post"),
            EffectSpec(block_hash=FX_HASH, category="Reverb", position="post"),
        ])
        planner = BlockPlanner(catalog)
        violations = planner.validate_structure(spec)
        assert violations == []

    def test_missing_amp_hash_returns_violation(self):
        """validate_structure returns a message mentioning 'amp' when amp_hash is 0 (Test 2)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = _make_valid_spec()
        spec = ToneSpec(
            amp_hash=0,
            cab_hash=CAB_HASH,
            effects=[],
            scene_config=[SceneSpec(name=f"S{i}") for i in range(8)],
            stomp_groups=[],
            expression_pedal=ExpressionSpec(
                block_slot="amp", param_index=0, min_val=0.0, max_val=1.0,
                assignment_type="volume",
            ),
            global_settings=GlobalSettings("1M", -80.0, "stereo"),
            tone_description="test",
        )
        planner = BlockPlanner(catalog)
        violations = planner.validate_structure(spec)
        assert any("amp" in v.lower() for v in violations), (
            f"Expected a violation mentioning 'amp', got: {violations}"
        )

    def test_missing_cab_hash_returns_violation(self):
        """validate_structure returns a message mentioning 'cab' when cab_hash is 0 (Test 3)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = ToneSpec(
            amp_hash=AMP_HASH,
            cab_hash=0,
            effects=[],
            scene_config=[SceneSpec(name=f"S{i}") for i in range(8)],
            stomp_groups=[],
            expression_pedal=ExpressionSpec(
                block_slot="cab", param_index=0, min_val=0.0, max_val=1.0,
                assignment_type="volume",
            ),
            global_settings=GlobalSettings("1M", -80.0, "stereo"),
            tone_description="test",
        )
        planner = BlockPlanner(catalog)
        violations = planner.validate_structure(spec)
        assert any("cab" in v.lower() for v in violations), (
            f"Expected a violation mentioning 'cab', got: {violations}"
        )

    def test_duplicate_effect_category_returns_violation(self):
        """validate_structure returns a message mentioning 'duplicate' when two effects share a category (Test 4)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        spec = _make_valid_spec(effects=[
            EffectSpec(block_hash=FX_HASH, category="Delay", position="post"),
            EffectSpec(block_hash=FX2_HASH, category="Delay", position="post"),
        ])
        planner = BlockPlanner(catalog)
        violations = planner.validate_structure(spec)
        assert any("duplicate" in v.lower() for v in violations), (
            f"Expected a violation mentioning 'duplicate', got: {violations}"
        )

    def test_multiple_violations_returned_at_once(self):
        """validate_structure returns MULTIPLE violations in one call — does not short-circuit (Test 5)."""
        catalog = MockCatalog(valid_hashes=VALID_HASHES)
        # Missing amp (hash=0) + missing cab (hash=0) + duplicate effect category
        spec = ToneSpec(
            amp_hash=0,
            cab_hash=0,
            effects=[
                EffectSpec(block_hash=FX_HASH, category="Reverb", position="post"),
                EffectSpec(block_hash=FX2_HASH, category="Reverb", position="post"),
            ],
            scene_config=[SceneSpec(name=f"S{i}") for i in range(8)],
            stomp_groups=[],
            expression_pedal=ExpressionSpec(
                block_slot="amp", param_index=0, min_val=0.0, max_val=1.0,
                assignment_type="volume",
            ),
            global_settings=GlobalSettings("1M", -80.0, "stereo"),
            tone_description="test",
        )
        planner = BlockPlanner(catalog)
        violations = planner.validate_structure(spec)
        # Must return 3 violations: missing amp, missing cab, and duplicate Reverb
        assert len(violations) >= 3, (
            f"Expected >= 3 violations (amp + cab + duplicate), got {len(violations)}: {violations}"
        )
