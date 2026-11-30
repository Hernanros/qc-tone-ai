"""Protobuf codec: BinaryPreset <-> PresetGraph conversion.

ProtobufCodec is a pure utility class — no I/O, no defaults injection,
no business logic. Required for testability (CLAUDE.md constraint).

decode: BinaryPreset -> PresetGraph (skeleton: name + chains, no full params)
encode: PresetGraph -> bytes (raises NotImplementedError — built in Plan 05)

Pitfall 9 handling (RESEARCH.md):
  - Chain.row is ABSENT in recalled presets — use chain index as row
  - Model.column is ABSENT in some contexts — use model index as column
  - Param.index is ABSENT in some payloads — use param index (Plan 05)
"""

from qcai.models import BlockGraph, ChainGraph, PresetGraph


class ProtobufCodec:
    """Pure encode/decode between BinaryPreset protobuf and PresetGraph.

    All methods are static — no state, no I/O, no side effects.
    """

    @staticmethod
    def decode(binary_preset) -> PresetGraph:
        """Decode a BinaryPreset protobuf message into a PresetGraph.

        Args:
            binary_preset: Preset_pb2.BinaryPreset instance from the device.

        Returns:
            PresetGraph with name, chains, and block hashes populated.
            Params are not decoded in this plan — full param decode added in Plan 05.
        """
        # --- Scalar fields (optional — use HasField to check presence) ---
        name = binary_preset.name if binary_preset.HasField("name") else ""
        volume = binary_preset.volume if binary_preset.HasField("volume") else 1.0
        tempo = binary_preset.tempo if binary_preset.HasField("tempo") else 120
        default_scene = (
            binary_preset.default_scene
            if binary_preset.HasField("default_scene")
            else 0
        )
        author_name = (
            binary_preset.author_name
            if binary_preset.HasField("author_name")
            else ""
        )
        author_id = (
            binary_preset.author_id
            if binary_preset.HasField("author_id")
            else ""
        )
        date = binary_preset.date if binary_preset.HasField("date") else ""
        pan = binary_preset.pan if binary_preset.HasField("pan") else 0.0
        preset_hash = (
            binary_preset.hash if binary_preset.HasField("hash") else 0
        )
        zsk = (
            binary_preset.zsk_7182_applied
            if binary_preset.HasField("zsk_7182_applied")
            else False
        )
        side_chain = (
            binary_preset.side_chain_follow_exists
            if binary_preset.HasField("side_chain_follow_exists")
            else False
        )

        # --- Repeated scalar/string fields (no HasField needed — repeated) ---
        scene_labels = list(binary_preset.scene_labels)
        # Pad/truncate to 8 scene labels
        while len(scene_labels) < 8:
            scene_labels.append("")
        scene_labels = scene_labels[:8]

        scene_tempo = list(binary_preset.scene_tempo)
        while len(scene_tempo) < 8:
            scene_tempo.append(0)
        scene_tempo = scene_tempo[:8]

        scene_colors = list(binary_preset.scene_colors)
        while len(scene_colors) < 8:
            scene_colors.append(0)
        scene_colors = scene_colors[:8]

        # --- Chains ---
        # Pitfall 9: Chain.row is ABSENT in recalled presets — use chain position
        chains = []
        for i, chain in enumerate(binary_preset.chains):
            row = chain.row if chain.HasField("row") else i
            in_portid = chain.in_portid if chain.HasField("in_portid") else 0
            out_portid = chain.out_portid if chain.HasField("out_portid") else 0

            # Blocks (models) in this chain
            # Pitfall 9: Model.column is ABSENT in some contexts — use model position
            blocks = []
            for j, model in enumerate(chain.models):
                column = model.column if model.HasField("column") else j
                model_hash = model.hash if model.HasField("hash") else 0
                # Params not decoded in Plan 02 — full param decode added in Plan 05
                blocks.append(BlockGraph(model_hash=model_hash, column=column))

            chains.append(
                ChainGraph(
                    row=row,
                    in_portid=in_portid,
                    out_portid=out_portid,
                    blocks=blocks,
                )
            )

        # --- Opaque fields (preserved for round-trip fidelity) ---
        layout_code_1 = list(binary_preset.layout_code_1)
        layout_code_2 = list(binary_preset.layout_code_2)
        recompile_code_1 = list(binary_preset.recompile_code_1)
        recompile_code_2 = list(binary_preset.recompile_code_2)
        created_version = list(binary_preset.created_version)
        modified_version = list(binary_preset.modified_version)
        oldest_compatible_version = list(binary_preset.oldest_compatible_version)
        cloud_id_list = list(binary_preset.cloud_id)
        description_list = list(binary_preset.description)

        # Flatten single-element lists (description and cloud_id are repeated
        # in the proto but typically contain at most one value)
        cloud_id = cloud_id_list[0] if cloud_id_list else ""
        description = description_list[0] if description_list else ""

        return PresetGraph(
            name=name,
            author_name=author_name,
            author_id=author_id,
            date=date,
            description=description,
            cloud_id=cloud_id,
            volume=volume,
            pan=pan,
            default_scene=default_scene,
            tempo=tempo,
            chains=chains,
            scene_labels=scene_labels,
            scene_tempo=scene_tempo,
            scene_colors=scene_colors,
            layout_code_1=layout_code_1,
            layout_code_2=layout_code_2,
            recompile_code_1=recompile_code_1,
            recompile_code_2=recompile_code_2,
            created_version=created_version,
            modified_version=modified_version,
            oldest_compatible_version=oldest_compatible_version,
            zsk_7182_applied=zsk,
            side_chain_follow_exists=side_chain,
            hash=preset_hash,
        )

    @staticmethod
    def encode(graph: PresetGraph) -> bytes:
        """Encode a PresetGraph into BinaryPreset protobuf bytes.

        Not implemented in Plan 02. Full encode built in Plan 05.

        Raises:
            NotImplementedError: Always. This prevents accidental use of
                incomplete encode in the round-trip test gate.
        """
        raise NotImplementedError("Full encode built in Plan 05")
