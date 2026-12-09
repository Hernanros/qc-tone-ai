"""ToneSpec dataclasses and JSON Schema builder for the AI generation layer.

ToneSpec is the intermediate representation between ToneDirector (LLM output)
and BlockPlanner (PresetGraph assembly). It carries the LLM's intent in a
validated, typed structure.

Layer neutrality: This module imports ONLY stdlib. No anthropic, no codec,
no _pb2. It is safe to import from any layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParamValue:
    """One block parameter value from AI generation."""

    param_index: int
    value: float


@dataclass
class EffectSpec:
    """One effect block specification."""

    block_hash: int
    category: str
    position: str  # "pre" (before amp) or "post" (after cab)
    params: list[ParamValue] = field(default_factory=list)
    column: int = -1  # calculated by BlockPlanner; ignored by LLM


@dataclass
class SceneSpec:
    """One scene specification (A-H)."""

    name: str
    bypass_states: dict[str, bool] = field(default_factory=dict)


@dataclass
class StompGroup:
    """Footswitch-to-block-slot mapping."""

    stomp_index: int
    block_slot: str


@dataclass
class ExpressionSpec:
    """Expression pedal assignment for a block parameter."""

    block_slot: str
    param_index: int
    min_val: float
    max_val: float
    assignment_type: str


@dataclass
class GlobalSettings:
    """Global preset settings."""

    input_impedance: str
    noise_gate_threshold: float
    output_routing: str


@dataclass
class ToneSpec:
    """The central AI intent contract between ToneDirector and BlockPlanner.

    Carries all LLM decisions about amp, cab, effects, scenes, stomps,
    expression pedal, and global settings. BlockPlanner validates hashes
    against BlockCatalog before assembling a PresetGraph.
    """

    amp_hash: int
    cab_hash: int
    effects: list[EffectSpec]
    scene_config: list[SceneSpec]
    stomp_groups: list[StompGroup]
    expression_pedal: ExpressionSpec
    global_settings: GlobalSettings
    tone_description: str
    name: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "ToneSpec":
        """Construct ToneSpec from a tool_use.input dict (already-decoded dict).

        Nested dicts are converted to the appropriate dataclass types.
        Does NOT call json.loads — expects a pre-decoded dict.
        """
        def _int_hash(v) -> int:
            # LLM sometimes returns "0x0000043B" despite schema saying integer.
            if isinstance(v, int):
                return v
            s = str(v).strip()
            return int(s, 16) if s.startswith(("0x", "0X")) else int(s)
        import json as _json
        raw_effects = d.get("effects", [])
        # LLM sometimes encodes the array as a JSON string — decode it.
        if isinstance(raw_effects, str):
            try:
                raw_effects = _json.loads(raw_effects)
            except Exception:
                raw_effects = []
        effects = []
        for i, e in enumerate(raw_effects):
            if not isinstance(e, dict):
                raise ValueError(
                    f"effects[{i}] must be a JSON object with block_hash/category/column, "
                    f"got {type(e).__name__!r}: {e!r}"
                )
            effects.append(
                EffectSpec(
                    block_hash=_int_hash(e["block_hash"]),
                    category=e["category"],
                    position=e.get("position", "post"),
                    params=[
                        ParamValue(param_index=p["param_index"], value=p["value"])
                        for p in e.get("params", [])
                    ],
                )
            )

        scene_config = [
            SceneSpec(
                name=s["name"],
                bypass_states=s.get("bypass_states", {}),
            )
            for s in d.get("scene_config", [])
        ]

        stomp_groups = [
            StompGroup(
                stomp_index=sg["stomp_index"],
                block_slot=sg["block_slot"],
            )
            for sg in d.get("stomp_groups", [])
        ]

        ep = d.get("expression_pedal", {})
        expression_pedal = ExpressionSpec(
            block_slot=ep.get("block_slot", ""),
            param_index=ep.get("param_index", 0),
            min_val=ep.get("min_val", 0.0),
            max_val=ep.get("max_val", 1.0),
            assignment_type=ep.get("assignment_type", "volume"),
        )

        gs = d.get("global_settings", {})
        global_settings = GlobalSettings(
            input_impedance=gs.get("input_impedance", "1M"),
            noise_gate_threshold=gs.get("noise_gate_threshold", -80.0),
            output_routing=gs.get("output_routing", "stereo"),
        )

        return cls(
            amp_hash=_int_hash(d["amp_hash"]),
            cab_hash=_int_hash(d["cab_hash"]),
            effects=effects,
            scene_config=scene_config,
            stomp_groups=stomp_groups,
            expression_pedal=expression_pedal,
            global_settings=global_settings,
            tone_description=d.get("tone_description", ""),
            name=d.get("name", ""),
        )


def build_tone_spec_schema() -> dict:
    """Return a JSON Schema dict for use as an Anthropic tool input_schema.

    Key design decisions (D-01/D-02):
    - amp_hash and cab_hash are "integer" (not string, not enum array).
      The 633-block catalog is injected via system prompt, not schema.
    - scene_config has minItems: 8 and maxItems: 8 (always 8 scenes A-H).
    """
    param_value_schema = {
        "type": "object",
        "properties": {
            "param_index": {"type": "integer"},
            "value": {"type": "number"},
        },
        "required": ["param_index", "value"],
    }

    effect_spec_schema = {
        "type": "object",
        "properties": {
            "block_hash": {"type": "integer"},
            "category": {"type": "string"},
            "position": {
                "type": "string",
                "enum": ["pre", "post"],
                "description": (
                    "'pre' = before the amp (drive, fuzz, wah, compressor, EQ, noise gate). "
                    "'post' = after the cab (modulation, delay, reverb, pitch/shimmer)."
                ),
            },
            "params": {
                "type": "array",
                "items": param_value_schema,
            },
        },
        "required": ["block_hash", "category", "position"],
    }

    scene_spec_schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "bypass_states": {
                "type": "object",
                "additionalProperties": {"type": "boolean"},
            },
        },
        "required": ["name"],
    }

    stomp_group_schema = {
        "type": "object",
        "properties": {
            "stomp_index": {"type": "integer"},
            "block_slot": {"type": "string"},
        },
        "required": ["stomp_index", "block_slot"],
    }

    expression_spec_schema = {
        "type": "object",
        "properties": {
            "block_slot": {"type": "string"},
            "param_index": {"type": "integer"},
            "min_val": {"type": "number"},
            "max_val": {"type": "number"},
            "assignment_type": {"type": "string"},
        },
        "required": ["block_slot", "param_index", "min_val", "max_val", "assignment_type"],
    }

    global_settings_schema = {
        "type": "object",
        "properties": {
            "input_impedance": {"type": "string"},
            "noise_gate_threshold": {"type": "number"},
            "output_routing": {"type": "string"},
        },
        "required": ["input_impedance", "noise_gate_threshold", "output_routing"],
    }

    return {
        "type": "object",
        "required": [
            "name",
            "amp_hash",
            "cab_hash",
            "effects",
            "scene_config",
            "stomp_groups",
            "expression_pedal",
            "global_settings",
            "tone_description",
        ],
        "properties": {
            "amp_hash": {
                "type": "integer",
                "description": "Block hash of the amp model (uint32, from catalog system prompt).",
            },
            "cab_hash": {
                "type": "integer",
                "description": "Block hash of the cab model (uint32, from catalog system prompt).",
            },
            "effects": {
                "type": "array",
                "items": effect_spec_schema,
                "minItems": 2,
                "description": (
                    "Signal chain effects — REQUIRED, minimum 2. "
                    "ALWAYS include at least reverb (position='post'). "
                    "Add drive/OD (position='pre') for crunch/lead. "
                    "Add delay (position='post') for ambient/progressive. "
                    "Add modulation (position='post') for clean/shimmer. "
                    "BlockPlanner assigns actual columns automatically from position. "
                    "params: normalized 0.0-1.0 values, or omit to use defaults."
                ),
            },
            "scene_config": {
                "type": "array",
                "items": scene_spec_schema,
                "minItems": 8,
                "maxItems": 8,
                "description": "Exactly 8 scenes (A-H) with names and bypass states.",
            },
            "stomp_groups": {
                "type": "array",
                "items": stomp_group_schema,
                "description": "Footswitch to block-slot assignments.",
            },
            "expression_pedal": expression_spec_schema,
            "global_settings": global_settings_schema,
            "tone_description": {
                "type": "string",
                "description": "Human-readable description of the tone.",
            },
            "name": {
                "type": "string",
                "description": "Short, creative preset name (1-3 words, 1-20 chars). Based on the tone character, not the description literal. Examples: 'Plini Clean', 'SRV Crunch', 'Shimmer Lead', 'Funk Strat'.",
            },
        },
    }
