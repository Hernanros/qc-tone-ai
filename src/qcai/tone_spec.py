"""ToneSpec dataclasses and JSON Schema builder for the AI generation layer.

ToneSpec is the intermediate representation between ToneDirector (LLM output)
and BlockPlanner (PresetGraph assembly). It carries the LLM's intent in a
validated, typed structure.

Design principle: the LLM picks amp/cab by hash (model identity matters) but
picks effects by CATEGORY NAME only. BlockPlanner resolves category → hash from
the live catalog. This eliminates the entire class of "LLM picks wrong effect
hash" bugs — the LLM cannot hallucinate a category name into an invalid block.

Layer neutrality: This module imports ONLY stdlib. No anthropic, no codec,
no _pb2. It is safe to import from any layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParamValue:
    """One block parameter value from AI generation."""

    param_index: int
    value: float


@dataclass
class EffectSpec:
    """One effect block specification.

    The LLM supplies category and position only. block_hash is resolved
    by BlockPlanner from the catalog — the LLM never picks effect hashes.
    """

    category: str    # e.g. "reverb", "delay", "drive", "chorus"
    position: str    # "pre" (before amp) or "post" (after cab)
    params: list[ParamValue] = field(default_factory=list)
    block_hash: int = 0  # filled by BlockPlanner.resolve_effects(); never set by LLM


@dataclass
class SceneSpec:
    """One scene specification (A-H)."""

    name: str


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
    """The central AI intent contract between ToneDirector and BlockPlanner."""

    amp_hash: int
    cab_hash: int
    effects: list[EffectSpec]       # categories only; hashes filled by BlockPlanner
    scene_config: list[SceneSpec]   # exactly 8
    stomp_groups: list[StompGroup]
    expression_pedal: ExpressionSpec
    global_settings: GlobalSettings
    tone_description: str
    name: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "ToneSpec":
        """Construct ToneSpec from a tool_use.input dict (already-decoded dict)."""
        def _int_hash(v) -> int:
            if isinstance(v, int):
                return v
            s = str(v).strip()
            return int(s, 16) if s.startswith(("0x", "0X")) else int(s)

        import json as _json
        raw_effects = d.get("effects", [])
        if isinstance(raw_effects, str):
            try:
                raw_effects = _json.loads(raw_effects)
            except Exception:
                raw_effects = []

        effects = []
        for i, e in enumerate(raw_effects):
            if not isinstance(e, dict):
                continue  # skip malformed entries — BlockPlanner fills gaps
            effects.append(
                EffectSpec(
                    category=str(e.get("category", "")).lower().strip(),
                    position=e.get("position", "post"),
                    params=[
                        ParamValue(param_index=p["param_index"], value=p["value"])
                        for p in e.get("params", [])
                        if isinstance(p, dict)
                    ],
                )
            )

        scene_config = [
            SceneSpec(name=s.get("name", f"Scene {chr(65 + i)}"))
            for i, s in enumerate(d.get("scene_config", []))
            if isinstance(s, dict)
        ]

        stomp_groups = [
            StompGroup(
                stomp_index=sg["stomp_index"],
                block_slot=sg["block_slot"],
            )
            for sg in d.get("stomp_groups", [])
            if isinstance(sg, dict)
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
    """Return a JSON Schema dict for use as an Anthropic tool input_schema."""

    param_value_schema = {
        "type": "object",
        "properties": {
            "param_index": {"type": "integer"},
            "value": {"type": "number", "description": "Normalized 0.0–1.0"},
        },
        "required": ["param_index", "value"],
    }

    effect_spec_schema = {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": (
                    "Effect type name — must match a category in the catalog "
                    "(e.g. 'reverb', 'delay', 'drive', 'overdrive', 'chorus', "
                    "'tremolo', 'phaser', 'flanger', 'compressor', 'eq', 'wah', "
                    "'pitch', 'shimmer', 'distortion'). Do NOT use block hashes here."
                ),
            },
            "position": {
                "type": "string",
                "enum": ["pre", "post"],
                "description": (
                    "'pre' = signal path before the amp: drive, fuzz, wah, compressor, EQ, noise gate. "
                    "'post' = signal path after the cab: modulation, delay, reverb, pitch/shimmer."
                ),
            },
            "params": {
                "type": "array",
                "items": param_value_schema,
                "description": "Optional param overrides (0.0–1.0 normalized). Leave empty to use defaults.",
            },
        },
        "required": ["category", "position"],
    }

    scene_spec_schema = {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": (
                    "Meaningful scene name (1-3 words). "
                    "Examples: 'Verse Clean', 'Chorus Lead', 'Solo Boost', 'Ambient', 'Dry Crunch'."
                ),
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
            "name": {
                "type": "string",
                "description": (
                    "Creative preset name, 1-3 words, max 20 chars. "
                    "Based on tone CHARACTER not description literal. "
                    "Good: 'Plini Clean', 'SRV Crunch', 'Shimmer Lead'. "
                    "Bad: 'AI Preset', 'Rich Fat Mid Range Tone'."
                ),
            },
            "amp_hash": {
                "type": "integer",
                "description": "Block hash of the amp model (uint32) — pick from ### AMP section in catalog.",
            },
            "cab_hash": {
                "type": "integer",
                "description": "Block hash of the cab model (uint32) — pick from ### CAB section in catalog.",
            },
            "effects": {
                "type": "array",
                "items": effect_spec_schema,
                "description": (
                    "Signal chain effects. Specify by CATEGORY NAME — do NOT pick hashes for effects. "
                    "BlockPlanner resolves category to the best available block from catalog. "
                    "Include 2-5 effects: always reverb (post), usually delay (post) for ambient tones, "
                    "drive/overdrive (pre) for crunch/lead, modulation (post) for clean/shimmer."
                ),
            },
            "scene_config": {
                "type": "array",
                "items": scene_spec_schema,
                "minItems": 8,
                "maxItems": 8,
                "description": "Exactly 8 scenes (A–H). Give each a meaningful name.",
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
        },
    }
