"""Tests for ProtobufCodec: decode, encode, and round-trip fidelity.

TDD tests written before implementation (RED phase for Task 1).
Task 1 behavior: decode all PresetGraph fields, absent-field handling.
Task 2 behavior: encode + round-trip tests.
"""

import gzip

import pytest

from qcai.codec import ProtobufCodec
from qcai.models import ChainGraph, ParamGraph, PresetGraph
from qcai.proto import Preset_pb2


# ---------------------------------------------------------------------------
# Task 1 — decode tests (RED phase)
# ---------------------------------------------------------------------------


class TestDecodeBasic:
    """Core decode behavior: scalar and repeated fields."""

    def test_decode_name(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert graph.name == "Test Preset"

    def test_decode_chain_count(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert len(graph.chains) == 2

    def test_decode_block_count_per_chain(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        for chain in graph.chains:
            assert len(chain.blocks) == 3

    def test_decode_param_count_per_block(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        for chain in graph.chains:
            for block in chain.blocks:
                assert len(block.params) == 2

    def test_decode_scene_labels(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert graph.scene_labels == ["A", "B", "C", "D", "E", "F", "G", "H"]

    def test_decode_tempo(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert graph.tempo == 120

    def test_decode_volume(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        # fixture sets volume to 0.8
        assert abs(graph.volume - 0.8) < 1e-5

    def test_decode_layout_code_1_preserved(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert graph.layout_code_1 == [1, 2, 3]

    def test_decode_layout_code_2_preserved(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        assert graph.layout_code_2 == [4, 5, 6]


class TestDecodeAbsentFields:
    """Absent-field handling (Pitfall 9): row, column, index fallback to position."""

    def test_decode_absent_chain_row_uses_chain_index_0(self):
        """Chain with no row field → row defaults to chain index 0."""
        bp = Preset_pb2.BinaryPreset()
        bp.name = "AbsentRow"
        c0 = bp.chains.add()
        # Intentionally do NOT set c0.row
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[0].row == 0

    def test_decode_absent_chain_row_uses_chain_index_1(self):
        """Second chain with no row field → row defaults to chain index 1."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()  # noqa: F841
        c1 = bp.chains.add()  # noqa: F841
        # Neither chain has row set
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[1].row == 1

    def test_decode_present_chain_row_is_used(self):
        """Chain with explicit row=3 uses that value, not index."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        c0.row = 3
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[0].row == 3

    def test_decode_absent_model_column_uses_model_index(self):
        """Model with no column field → column defaults to model index."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        m0.hash = 0xDEAD
        # Intentionally do NOT set m0.column
        m1 = c0.models.add()
        m1.hash = 0xBEEF
        # Intentionally do NOT set m1.column
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[0].blocks[0].column == 0
        assert graph.chains[0].blocks[1].column == 1

    def test_decode_absent_param_index_uses_param_position(self):
        """Param with no index field → index defaults to param position."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        p0 = m0.params.add()
        # Intentionally do NOT set p0.index
        p1 = m0.params.add()
        # Intentionally do NOT set p1.index
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[0].blocks[0].params[0].index == 0
        assert graph.chains[0].blocks[0].params[1].index == 1

    def test_decode_present_param_index_is_used(self):
        """Param with explicit index=5 uses that value, not position."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        p0 = m0.params.add()
        p0.index = 5
        graph = ProtobufCodec.decode(bp)
        assert graph.chains[0].blocks[0].params[0].index == 5


class TestDecodeEdgeCases:
    """Edge cases: empty preset, scene values, gzip bytes."""

    def test_decode_empty_binary_preset_no_exception(self):
        """Empty BinaryPreset decodes without raising any exception."""
        bp = Preset_pb2.BinaryPreset()
        graph = ProtobufCodec.decode(bp)  # must not raise
        assert graph.name == ""
        assert graph.chains == []

    def test_decode_scene_values_float(self):
        """ParamValue with float_value → scene_values contains float."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        p0 = m0.params.add()
        pv = p0.param_values.add()
        pv.float_value = 0.75
        graph = ProtobufCodec.decode(bp)
        param = graph.chains[0].blocks[0].params[0]
        assert len(param.scene_values) == 1
        assert abs(param.scene_values[0] - 0.75) < 1e-5

    def test_decode_scene_values_int(self):
        """ParamValue with int_value → scene_values contains int."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        p0 = m0.params.add()
        pv = p0.param_values.add()
        pv.int_value = 42
        graph = ProtobufCodec.decode(bp)
        param = graph.chains[0].blocks[0].params[0]
        assert param.scene_values[0] == 42

    def test_decode_scene_values_string(self):
        """ParamValue with string_value → scene_values contains str."""
        bp = Preset_pb2.BinaryPreset()
        c0 = bp.chains.add()
        m0 = c0.models.add()
        p0 = m0.params.add()
        pv = p0.param_values.add()
        pv.string_value = "hello"
        graph = ProtobufCodec.decode(bp)
        param = graph.chains[0].blocks[0].params[0]
        assert param.scene_values[0] == "hello"

    def test_decode_bytes_gzip(self):
        """decode_bytes handles gzip-compressed BinaryPreset bytes."""
        bp = Preset_pb2.BinaryPreset()
        bp.name = "GzipTest"
        raw = gzip.compress(bp.SerializeToString())
        graph = ProtobufCodec.decode_bytes(raw)
        assert graph.name == "GzipTest"

    def test_decode_bytes_plain(self):
        """decode_bytes handles plain (non-gzip) BinaryPreset bytes."""
        bp = Preset_pb2.BinaryPreset()
        bp.name = "PlainTest"
        raw = bp.SerializeToString()
        graph = ProtobufCodec.decode_bytes(raw)
        assert graph.name == "PlainTest"


# ---------------------------------------------------------------------------
# Task 2 — encode + round-trip tests (RED phase)
# ---------------------------------------------------------------------------


class TestEncode:
    """encode(PresetGraph) → bytes: basic validity and field preservation."""

    def test_encode_returns_bytes(self, fake_binary_preset):
        graph = ProtobufCodec.decode(fake_binary_preset)
        result = ProtobufCodec.encode(graph)
        assert isinstance(result, bytes)

    def test_encode_valid_protobuf(self, fake_binary_preset):
        """encode output must parse back without DecodeError."""
        graph = ProtobufCodec.decode(fake_binary_preset)
        encoded_bytes = ProtobufCodec.encode(graph)
        reparsed = Preset_pb2.BinaryPreset()
        reparsed.ParseFromString(encoded_bytes)  # must not raise

    def test_encode_empty_preset_no_exception(self):
        """encode of PresetGraph with no chains must not raise."""
        graph = PresetGraph()
        result = ProtobufCodec.encode(graph)
        assert isinstance(result, bytes)


class TestEncodeRoundTrip:
    """encode(decode(X)) → re-parse → check field preservation."""

    def _roundtrip(self, bp: Preset_pb2.BinaryPreset) -> Preset_pb2.BinaryPreset:
        graph = ProtobufCodec.decode(bp)
        encoded = ProtobufCodec.encode(graph)
        reparsed = Preset_pb2.BinaryPreset()
        reparsed.ParseFromString(encoded)
        return reparsed

    def test_encode_round_trip_name(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        assert reparsed.name == "Test Preset"

    def test_encode_round_trip_chain_count(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        assert len(reparsed.chains) == 2

    def test_encode_round_trip_block_count(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        for chain in reparsed.chains:
            assert len(chain.models) == 3

    def test_encode_round_trip_param_count(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        for chain in reparsed.chains:
            for model in chain.models:
                assert len(model.params) == 2

    def test_encode_round_trip_layout_code_1(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        assert list(reparsed.layout_code_1) == [1, 2, 3]

    def test_encode_round_trip_layout_code_2(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        assert list(reparsed.layout_code_2) == [4, 5, 6]

    def test_encode_round_trip_scene_labels(self, fake_binary_preset):
        reparsed = self._roundtrip(fake_binary_preset)
        assert list(reparsed.scene_labels) == ["A", "B", "C", "D", "E", "F", "G", "H"]


class TestEncodeDecodeStability:
    """encode → decode → encode produces identical bytes (stability)."""

    def test_encode_decode_stability(self, fake_binary_preset):
        """Second encode produces identical bytes as first encode."""
        graph1 = ProtobufCodec.decode(fake_binary_preset)
        encoded1 = ProtobufCodec.encode(graph1)

        graph2 = ProtobufCodec.decode(Preset_pb2.BinaryPreset.FromString(encoded1))
        encoded2 = ProtobufCodec.encode(graph2)

        assert encoded1 == encoded2
