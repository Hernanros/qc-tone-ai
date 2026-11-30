"""Data models for the QC Tone AI preset graph.

PresetGraph is the central data contract between the codec and AI layers.
Parameters are stored in display units (dB, Hz, %); ProtobufCodec normalizes
to 0-1 wire values on encode and denormalizes on decode.

No I/O, no business logic. Pure data containers.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParamGraph:
    """One block parameter, in display units."""

    index: int  # Parameter index (position in params list)
    float_value: Optional[float] = None  # 0.0-1.0 wire value OR display value
    int_value: Optional[int] = None
    string_value: Optional[str] = None
    # Per-scene values: list of 8 (one per scene A-H), or empty if not scene-mode
    scene_values: list = field(default_factory=list)
    scene_mode: bool = False
    expression: Optional[int] = None  # Expression pedal assignment
    expression_min: Optional[float] = None
    expression_max: Optional[float] = None
    is_led: bool = False


@dataclass
class BlockGraph:
    """One block in the signal chain."""

    model_hash: int  # uint32 hash identifying the block type
    column: int  # Grid column 0-7 (zero-based, matches wire)
    params: list = field(default_factory=list)
    # Note: model_hash is the firmware's block identity; mapping to human name
    # requires BlockCatalog (Phase 2). Phase 1 stores hash only.


@dataclass
class ChainGraph:
    """One signal chain (one grid row)."""

    row: int  # Grid row 0-3 (zero-based; wire says "row 0 = screen row 1")
    in_portid: int = 0  # Input source (enums.Input)
    out_portid: int = 0  # Output destination (enums.Output)
    blocks: list = field(default_factory=list)
    # Routing: splitter and mixer are separate Model entries in the wire format
    # Phase 1: preserve them as opaque data; Phase 2 maps them


@dataclass
class SceneBypassState:
    """Per-scene bypass state for all blocks."""

    # Mirrors BinaryPreset.bypass: list of Bypass messages (per row/column/scene)
    # Phase 1: preserve raw bypass structure for round-trip fidelity
    rows: dict = field(default_factory=dict)  # row -> col -> [8 scene bypass bools]


@dataclass
class StompAssignment:
    """Footswitch to block mapping."""

    stomp_index: int  # 0-7 (footswitch A-H)
    row: int
    column: int


@dataclass
class PresetGraph:
    """The central data contract between codec and AI layers.

    Parameters in display units (dB, Hz, %); ProtobufCodec normalizes to 0-1
    wire values. This is what every phase above the protocol layer works with.
    """

    # Identity
    name: str = ""
    author_name: str = ""
    author_id: str = ""
    date: str = ""
    description: str = ""
    cloud_id: str = ""
    volume: float = 1.0  # 0.0-1.0 output volume
    pan: float = 0.0  # -1.0 to 1.0 pan
    default_scene: int = 0  # 0-7 (scene A-H index)
    tempo: int = 120  # BPM

    # Signal chains (up to 4 rows)
    chains: list = field(default_factory=list)

    # Scene system (8 scenes: A-H)
    scene_labels: list = field(default_factory=lambda: [""] * 8)
    scene_tempo: list = field(default_factory=lambda: [0] * 8)
    scene_colors: list = field(default_factory=lambda: [0] * 8)

    # Bypass state (per scene per block)
    bypass_state: SceneBypassState = field(default_factory=SceneBypassState)

    # Footswitch assignments
    stomp_assignments: list = field(default_factory=list)
    stomp_labels: dict = field(default_factory=dict)  # stomp_index -> label
    stomp_is_momentary: dict = field(default_factory=dict)

    # MIDI
    midi_messages: list = field(default_factory=list)
    midi_messages_general: list = field(default_factory=list)
    midi_messages_general_v2: list = field(default_factory=list)

    # Versioning (for round-trip fidelity)
    created_version: list = field(default_factory=list)
    modified_version: list = field(default_factory=list)
    oldest_compatible_version: list = field(default_factory=list)

    # Opaque fields preserved for round-trip (Phase 1 must not corrupt these)
    layout_code_1: list = field(default_factory=list)
    layout_code_2: list = field(default_factory=list)
    recompile_code_1: list = field(default_factory=list)
    recompile_code_2: list = field(default_factory=list)
    legacy_stomp_data: list = field(default_factory=list)
    model_update_notifications: list = field(default_factory=list)
    tempo_program_data: list = field(default_factory=list)
    zsk_7182_applied: bool = False
    side_chain_follow_exists: bool = False
    hash: int = 0


# ---------------------------------------------------------------------------
# Phase 2 — Knowledge Base dataclasses
# ---------------------------------------------------------------------------


@dataclass
class ParamSpec:
    """One block parameter specification from the device catalog."""

    param_index: int
    param_name: str
    min_val: Optional[float] = None           # None if symbolic bound
    max_val: Optional[float] = None           # None if symbolic bound
    default_val: Optional[float] = None
    unit: Optional[str] = None                # "dB", "Hz", "%", "enum"
    param_type: str = "continuous"            # "continuous"|"switch"|"comboBox"|"empty"
    enum_values: list = field(default_factory=list)   # for comboBox/switch types
    symbolic_min: Optional[str] = None       # e.g. "MIN_EQ_DB"
    symbolic_max: Optional[str] = None


@dataclass
class CatalogEntry:
    """One block entry from the device catalog."""

    block_hash: int                            # uint32 — Model.id from XML
    name: str
    category: str                              # "amp", "cab", "drive", "delay", etc.
    is_archetype: bool = False
    archetype_plugin: Optional[str] = None    # "cory-wong" | "tim-henson" | "plini" | "john-mayer"
    fw_version: str = ""
    params: list = field(default_factory=list)   # list[ParamSpec]
    simulates: Optional[str] = None            # e.g. "Marshall JCM800" — real-world device name
    simulates_manufacturer: Optional[str] = None  # e.g. "Marshall"

    @classmethod
    def from_row(cls, row) -> "CatalogEntry":
        """Construct from a sqlite3.Row (no params — load separately if needed)."""
        keys = row.keys() if hasattr(row, "keys") else []
        return cls(
            block_hash=int(row["block_hash"]),
            name=row["name"],
            category=row["category"],
            is_archetype=bool(row["is_archetype"]),
            archetype_plugin=row["archetype_plugin"],
            fw_version=row["fw_version"],
            simulates=row["simulates"] if "simulates" in keys else None,
            simulates_manufacturer=row["simulates_manufacturer"] if "simulates_manufacturer" in keys else None,
        )


@dataclass
class ArtistProfile:
    """One artist tone profile entry."""

    artist_id: str                               # e.g. "cory-wong"
    name: str                                    # "Cory Wong"
    era: str                                     # "2010s"
    style_tags: list = field(default_factory=list)       # ["funk", "clean", "single-coil"]
    tone_category: str = "clean"                 # "clean"|"crunch"|"high-gain"|"ambient"|"funk-rb"
    preferred_amp_categories: list = field(default_factory=list)
    preferred_archetype: Optional[str] = None   # "cory-wong" if relevant
    signal_chain_template: list = field(default_factory=list)   # ["drive","amp","cab","reverb"]
    parameter_hints: list = field(default_factory=list)   # list[dict]
    description: str = ""
