"""Tests for ToneSpec dataclasses and JSON Schema builder.

Wave 0 sanity tests — verify imports and schema shape.
Wave 1 (plan 03-02) adds generation-round-trip tests.
"""

from qcai.tone_spec import (
    ToneSpec,
    EffectSpec,
    SceneSpec,
    StompGroup,
    ExpressionSpec,
    GlobalSettings,
    ParamValue,
    build_tone_spec_schema,
)


class TestSchemaShape:
    """JSON Schema structural assertions (D-01/D-02 compliance)."""

    def test_schema_top_level_keys(self):
        schema = build_tone_spec_schema()
        assert "type" in schema
        assert "required" in schema
        assert "properties" in schema

    def test_schema_scene_config_min_max_items(self):
        schema = build_tone_spec_schema()
        sc = schema["properties"]["scene_config"]
        assert sc["minItems"] == 8
        assert sc["maxItems"] == 8

    def test_schema_amp_hash_type_integer(self):
        schema = build_tone_spec_schema()
        assert schema["properties"]["amp_hash"]["type"] == "integer"

    def test_schema_cab_hash_type_integer(self):
        schema = build_tone_spec_schema()
        assert schema["properties"]["cab_hash"]["type"] == "integer"

    def test_schema_required_fields(self):
        schema = build_tone_spec_schema()
        required = schema["required"]
        for field in [
            "amp_hash",
            "cab_hash",
            "effects",
            "scene_config",
            "stomp_groups",
            "expression_pedal",
            "global_settings",
            "tone_description",
        ]:
            assert field in required


class TestToneSpecFromDict:
    """ToneSpec.from_dict construction tests."""

    def _minimal_dict(self):
        return {
            "amp_hash": 12345,
            "cab_hash": 67890,
            "effects": [],
            "scene_config": [
                {"name": f"Scene {chr(65 + i)}", "bypass_states": {}}
                for i in range(8)
            ],
            "stomp_groups": [],
            "expression_pedal": {
                "block_slot": "amp",
                "param_index": 0,
                "min_val": 0.0,
                "max_val": 1.0,
                "assignment_type": "volume",
            },
            "global_settings": {
                "input_impedance": "1M",
                "noise_gate_threshold": -80.0,
                "output_routing": "stereo",
            },
            "tone_description": "Test tone",
        }

    def test_from_dict_returns_tone_spec(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert isinstance(result, ToneSpec)

    def test_from_dict_scene_count(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert len(result.scene_config) == 8

    def test_from_dict_amp_hash(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert result.amp_hash == 12345

    def test_from_dict_cab_hash(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert result.cab_hash == 67890

    def test_from_dict_effects_empty(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert result.effects == []

    def test_from_dict_global_settings(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert isinstance(result.global_settings, GlobalSettings)
        assert result.global_settings.input_impedance == "1M"

    def test_from_dict_expression_pedal(self):
        d = self._minimal_dict()
        result = ToneSpec.from_dict(d)
        assert isinstance(result.expression_pedal, ExpressionSpec)
        assert result.expression_pedal.assignment_type == "volume"

    def test_from_dict_with_effects(self):
        d = self._minimal_dict()
        d["effects"] = [
            {
                "block_hash": 11111,
                "category": "amp",
                "column": 2,
                "params": [{"param_index": 0, "value": 0.5}],
            }
        ]
        result = ToneSpec.from_dict(d)
        assert len(result.effects) == 1
        assert isinstance(result.effects[0], EffectSpec)
        assert len(result.effects[0].params) == 1
        assert isinstance(result.effects[0].params[0], ParamValue)
