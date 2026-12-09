"""Protobuf codec: BinaryPreset <-> PresetGraph conversion.

ProtobufCodec is a pure utility class — no I/O, no defaults injection,
no business logic. Required for testability (CLAUDE.md constraint).

decode: BinaryPreset -> PresetGraph (all fields, full param support)
encode: PresetGraph -> bytes (Plan 05: full round-trip encode)
decode_bytes: bytes -> PresetGraph (handles gzip-compressed input)

Pitfall 9 handling (RESEARCH.md):
  - Chain.row is ABSENT in recalled presets — use chain index as row
  - Model.column is ABSENT in some contexts — use model index as column
  - Param.index is ABSENT in some payloads — use param index position
"""

import gzip

from qcai.models import BlockGraph, ChainGraph, ParamGraph, PresetGraph
from qcai.proto import Preset_pb2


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
            PresetGraph with all fields populated. Absent optional proto fields
            fall back to safe defaults (Pitfall 9: row/column/index → position).
        """
        # --- Scalar optional fields (use HasField for proto3 optional) ---
        name = binary_preset.name if binary_preset.HasField("name") else ""
        volume = binary_preset.volume if binary_preset.HasField("volume") else 1.0
        pan = binary_preset.pan if binary_preset.HasField("pan") else 0.0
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
            binary_preset.author_id if binary_preset.HasField("author_id") else ""
        )
        date = binary_preset.date if binary_preset.HasField("date") else ""
        preset_hash = binary_preset.hash if binary_preset.HasField("hash") else 0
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

        # --- Opaque repeated fields (preserved for round-trip fidelity) ---
        layout_code_1 = list(binary_preset.layout_code_1)
        layout_code_2 = list(binary_preset.layout_code_2)
        recompile_code_1 = list(binary_preset.recompile_code_1)
        recompile_code_2 = list(binary_preset.recompile_code_2)
        created_version = list(binary_preset.created_version)
        modified_version = list(binary_preset.modified_version)
        oldest_compatible_version = list(binary_preset.oldest_compatible_version)

        # Flatten single-element repeated fields (description and cloud_id)
        cloud_id_list = list(binary_preset.cloud_id)
        description_list = list(binary_preset.description)
        cloud_id = cloud_id_list[0] if cloud_id_list else ""
        description = description_list[0] if description_list else ""

        # --- Map fields ---
        stomp_labels = dict(binary_preset.stomp_labels)
        stomp_is_momentary = dict(binary_preset.stomp_is_momentary)

        # --- Chains (Pitfall 9: Chain.row ABSENT in recalled presets) ---
        chains = []
        for i, chain in enumerate(binary_preset.chains):
            row = chain.row if chain.HasField("row") else i
            in_portid = chain.in_portid if chain.HasField("in_portid") else 0
            out_portid = chain.out_portid if chain.HasField("out_portid") else 0

            # --- Models (Pitfall 9: Model.column ABSENT in some contexts) ---
            blocks = []
            for j, model in enumerate(chain.models):
                model_hash = model.hash if model.HasField("hash") else 0
                column = model.column if model.HasField("column") else j

                # --- Params (Pitfall 9: Param.index ABSENT in some payloads) ---
                params = []
                for k, param in enumerate(model.params):
                    index = param.index if param.HasField("index") else k
                    expression = (
                        param.expression if param.HasField("expression") else None
                    )
                    expression_min = (
                        param.expression_min
                        if param.HasField("expression_min")
                        else None
                    )
                    expression_max = (
                        param.expression_max
                        if param.HasField("expression_max")
                        else None
                    )
                    scene_mode = (
                        param.scene_mode if param.HasField("scene_mode") else False
                    )
                    is_led = param.is_led if param.HasField("is_led") else False

                    scene_values = []
                    for pv in param.param_values:
                        which = pv.WhichOneof("value")
                        if which == "float_value":
                            scene_values.append(pv.float_value)
                        elif which == "int_value":
                            scene_values.append(pv.int_value)
                        elif which == "string_value":
                            scene_values.append(pv.string_value)
                        else:
                            scene_values.append(None)

                    params.append(
                        ParamGraph(
                            index=index,
                            float_value=None,
                            int_value=None,
                            string_value=None,
                            scene_values=scene_values,
                            scene_mode=scene_mode,
                            expression=expression,
                            expression_min=expression_min,
                            expression_max=expression_max,
                            is_led=is_led,
                        )
                    )

                blocks.append(BlockGraph(model_hash=model_hash, column=column, params=params))

            chains.append(
                ChainGraph(
                    row=row,
                    in_portid=in_portid,
                    out_portid=out_portid,
                    blocks=blocks,
                )
            )

        # --- Bypass state (per row, per col, per scene) ---
        from qcai.models import SceneBypassState
        bypass_state = SceneBypassState()
        for bypass_msg in binary_preset.bypass:
            row_key = bypass_msg.row
            bypass_state.rows.setdefault(row_key, {})
            for cb in bypass_msg.colBypass:
                scene_bools = [sb.bypass for sb in cb.sceneBypass]
                bypass_state.rows[row_key][cb.column] = scene_bools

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
            stomp_labels=stomp_labels,
            stomp_is_momentary=stomp_is_momentary,
            zsk_7182_applied=zsk,
            side_chain_follow_exists=side_chain,
            hash=preset_hash,
            bypass_state=bypass_state,
        )

    @staticmethod
    def decode_bytes(raw: bytes) -> PresetGraph:
        """Decode raw bytes into a PresetGraph.

        Handles gzip-compressed bytes transparently (checks for gzip magic bytes).

        Args:
            raw: Raw bytes from device — either plain protobuf or gzip-compressed.

        Returns:
            PresetGraph decoded from the bytes.
        """
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        bp = Preset_pb2.BinaryPreset()
        bp.ParseFromString(raw)
        return ProtobufCodec.decode(bp)

    @staticmethod
    def encode(graph: PresetGraph) -> bytes:
        """Encode a PresetGraph into BinaryPreset protobuf bytes.

        Pure conversion — no I/O, no defaults injection, no business logic.
        Only sets proto fields when the graph value differs from proto default
        to keep wire bytes minimal and round-trip-stable.

        Args:
            graph: PresetGraph to encode.

        Returns:
            Serialized BinaryPreset protobuf bytes.
        """
        bp = Preset_pb2.BinaryPreset()

        # --- Scalar optional fields: set only when non-default ---
        if graph.name:
            bp.name = graph.name
        if graph.volume != 1.0:
            bp.volume = graph.volume
        if graph.pan != 0.0:
            bp.pan = graph.pan
        if graph.tempo != 120:
            bp.tempo = graph.tempo
        if graph.default_scene != 0:
            bp.default_scene = graph.default_scene
        if graph.author_name:
            bp.author_name = graph.author_name
        if graph.author_id:
            bp.author_id = graph.author_id
        if graph.date:
            bp.date = graph.date
        if graph.hash:
            bp.hash = graph.hash
        if graph.zsk_7182_applied:
            bp.zsk_7182_applied = True
        if graph.side_chain_follow_exists:
            bp.side_chain_follow_exists = True

        # --- Repeated fields: extend only when non-empty ---
        # scene_labels: only extend with actual content (not padding)
        actual_scene_labels = [s for s in graph.scene_labels if s]
        if actual_scene_labels:
            bp.scene_labels.extend(graph.scene_labels)
        if graph.scene_tempo and any(v != 0 for v in graph.scene_tempo):
            bp.scene_tempo.extend(graph.scene_tempo)
        if graph.scene_colors and any(v != 0 for v in graph.scene_colors):
            bp.scene_colors.extend(graph.scene_colors)
        if graph.layout_code_1:
            bp.layout_code_1.extend(graph.layout_code_1)
        if graph.layout_code_2:
            bp.layout_code_2.extend(graph.layout_code_2)
        if graph.recompile_code_1:
            bp.recompile_code_1.extend(graph.recompile_code_1)
        if graph.recompile_code_2:
            bp.recompile_code_2.extend(graph.recompile_code_2)
        if graph.created_version:
            bp.created_version.extend(graph.created_version)
        if graph.modified_version:
            bp.modified_version.extend(graph.modified_version)
        if graph.oldest_compatible_version:
            bp.oldest_compatible_version.extend(graph.oldest_compatible_version)

        # --- Map fields ---
        for k, v in graph.stomp_labels.items():
            bp.stomp_labels[k] = v
        for k, v in graph.stomp_is_momentary.items():
            bp.stomp_is_momentary[k] = v

        # --- Chains ---
        for chain_graph in graph.chains:
            chain_proto = bp.chains.add()
            chain_proto.row = chain_graph.row
            chain_proto.in_portid = chain_graph.in_portid
            chain_proto.out_portid = chain_graph.out_portid

            for block_graph in chain_graph.blocks:
                model_proto = chain_proto.models.add()
                model_proto.hash = block_graph.model_hash
                model_proto.column = block_graph.column

                for param_graph in block_graph.params:
                    param_proto = model_proto.params.add()
                    param_proto.index = param_graph.index
                    if param_graph.expression is not None:
                        param_proto.expression = param_graph.expression
                    if param_graph.expression_min is not None:
                        param_proto.expression_min = param_graph.expression_min
                    if param_graph.expression_max is not None:
                        param_proto.expression_max = param_graph.expression_max
                    param_proto.scene_mode = param_graph.scene_mode
                    param_proto.is_led = param_graph.is_led

                    for val in param_graph.scene_values:
                        pv = param_proto.param_values.add()
                        if isinstance(val, float):
                            pv.float_value = val
                        elif isinstance(val, int):
                            pv.int_value = val
                        elif isinstance(val, str):
                            pv.string_value = val
                        # None: add empty ParamValue (no oneof field set)

        # --- Bypass state (per scene per block) ---
        for row_key, cols in graph.bypass_state.rows.items():
            bypass_msg = bp.bypass.add()
            bypass_msg.row = row_key
            for col_key, scene_bools in sorted(cols.items()):
                cb = bypass_msg.colBypass.add()
                cb.column = col_key
                cb.sceneMode = True
                for bypassed in scene_bools:
                    sb = cb.sceneBypass.add()
                    sb.bypass = bypassed

        return bp.SerializeToString()
