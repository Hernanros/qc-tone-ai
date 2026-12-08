"""Tests for cloud preset push to Quad Cortex device.

`qc push` reads a downloaded .pb file and writes it to the QC via SessionManager.
Wave 3 integrates CloudBrowser, CloudLibrary, and SessionManager for the full
cloud-to-device roundtrip.

Covers CLOUD-04 vertical slice — STRIDE mitigations T-04-12, T-04-13, T-04-14.
"""
from __future__ import annotations

import pathlib
from unittest.mock import MagicMock, patch, call

import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.errors import CloudError, SlotOccupiedError
from qcai.models import PresetGraph
from qcai.transport import DeviceConflictError, DeviceNotFoundError


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

FIXTURES_DIR = pathlib.Path(__file__).parent / "fixtures"
CLOUD_PRESET_PB = FIXTURES_DIR / "cloud_preset_binary.pb"


@pytest.fixture()
def valid_pb_file(tmp_path: pathlib.Path) -> pathlib.Path:
    """Copy the fixture .pb file into a temp dir so tests have an isolated path."""
    dest = tmp_path / "Plexi.pb"
    dest.write_bytes(CLOUD_PRESET_PB.read_bytes())
    return dest


@pytest.fixture()
def captures_json_file(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a fake capture .json file (simulating a saved capture metadata file)."""
    captures = tmp_path / "captures"
    captures.mkdir()
    dest = captures / "neural_capture.json"
    dest.write_text('{"id": "cap123", "hash": "aabbcc"}', encoding="utf-8")
    return dest


@pytest.fixture()
def malformed_pb_file(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a file with bytes that cannot be decoded as a valid protobuf preset."""
    dest = tmp_path / "bad.pb"
    dest.write_bytes(b"not a preset")
    return dest


@pytest.fixture()
def fake_graph() -> PresetGraph:
    """A minimal PresetGraph returned by mocked ProtobufCodec.decode_bytes."""
    return PresetGraph(name="Plexi")


# ---------------------------------------------------------------------------
# Test 1: Roundtrip — decode -> connect -> write_preset -> close
# ---------------------------------------------------------------------------

def test_push_preset_roundtrip(valid_pb_file: pathlib.Path, fake_graph: PresetGraph) -> None:
    """qc push <path.pb> calls decode_bytes → connect → write_preset → close (in order).

    Mocks SessionManager so no real USB access. Verifies CLOUD-04 vertical slice.
    """
    runner = CliRunner()

    with patch("qcai.cli.ProtobufCodec") as mock_codec_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls:

        # decode_bytes returns a fake graph
        mock_codec_cls.decode_bytes.return_value = fake_graph

        # SessionManager instance
        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session

        result = runner.invoke(main, ["push", str(valid_pb_file), "--slot", "160"])

    assert result.exit_code == 0, (
        f"Expected exit 0, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    assert "Pushed:" in result.output

    # Verify decode was called with the file bytes
    expected_bytes = valid_pb_file.read_bytes()
    mock_codec_cls.decode_bytes.assert_called_once_with(expected_bytes)

    # Verify call order: connect → write_preset(graph, slot=160) → close
    assert mock_session.connect.call_count == 1
    mock_session.write_preset.assert_called_once_with(fake_graph, slot=160)
    assert mock_session.close.call_count == 1

    # connect must be called after decode_bytes (enforced by test_push_malformed_bytes below)
    # Verify connect came before write_preset
    assert mock_session.mock_calls[0] == call.connect()
    assert mock_session.mock_calls[1] == call.write_preset(fake_graph, slot=160)


# ---------------------------------------------------------------------------
# Test 2: Capture .json is rejected — WiFi sync hint, no USB session
# ---------------------------------------------------------------------------

def test_push_rejects_capture_json(captures_json_file: pathlib.Path) -> None:
    """qc push <captures/foo.json> exits non-zero with WiFi sync message.

    SessionManager.connect must NEVER be called (T-04-14 — capture push blocked
    before codec/session).
    """
    runner = CliRunner()

    with patch("qcai.cli.SessionManager") as mock_session_cls:
        result = runner.invoke(main, ["push", str(captures_json_file), "--slot", "160"])

    assert result.exit_code != 0, (
        f"Expected non-zero exit, got 0.\nOutput: {result.output!r}"
    )

    # Pitfall 5 message — captures must go through WiFi
    combined = result.output  # CliRunner mixes stdout+stderr by default
    assert "wifi" in combined.lower() or "wi-fi" in combined.lower() or "sync" in combined.lower(), (
        f"Expected WiFi sync message in output: {combined!r}"
    )

    # USB session must not be opened
    mock_session_cls.return_value.connect.assert_not_called()


# ---------------------------------------------------------------------------
# Test 3: Malformed bytes → CloudError before USB connect (T-04-12)
# ---------------------------------------------------------------------------

def test_push_malformed_bytes_raises_cloud_error(malformed_pb_file: pathlib.Path) -> None:
    """qc push with undecodable bytes prints CloudError message, exits 1.

    decode-before-connect order enforced: SessionManager.connect is NOT called
    (T-04-12 — bad bytes never touch USB).
    """
    runner = CliRunner()

    with patch("qcai.cli.ProtobufCodec") as mock_codec_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls:

        # Simulate decode failure
        mock_codec_cls.decode_bytes.side_effect = ValueError("bad protobuf bytes")

        result = runner.invoke(main, ["push", str(malformed_pb_file), "--slot", "160"])

    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )

    # Error message must mention decode failure
    combined = result.output
    assert "decode" in combined.lower() or "cloud" in combined.lower(), (
        f"Expected decode error message: {combined!r}"
    )

    # USB session must NOT be opened — decode-before-connect enforced
    mock_session_cls.return_value.connect.assert_not_called()


# ---------------------------------------------------------------------------
# Test 4: Missing file → clean exit 1 with file-not-found message
# ---------------------------------------------------------------------------

def test_push_file_missing_exits_cleanly() -> None:
    """qc push /nonexistent/path.pb exits 1 with 'File not found' in output.

    SessionManager.connect must not be called.
    """
    runner = CliRunner()

    with patch("qcai.cli.SessionManager") as mock_session_cls:
        result = runner.invoke(main, ["push", "/tmp/nonexistent_qc_test_file.pb", "--slot", "160"])

    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )

    combined = result.output
    assert "not found" in combined.lower() or "no such" in combined.lower(), (
        f"Expected 'not found' message: {combined!r}"
    )

    mock_session_cls.return_value.connect.assert_not_called()


# ---------------------------------------------------------------------------
# Test 5: DeviceConflictError surfaces message
# ---------------------------------------------------------------------------

def test_push_device_conflict_surfaces_message(
    valid_pb_file: pathlib.Path, fake_graph: PresetGraph
) -> None:
    """When connect() raises DeviceConflictError, stderr contains the message, exit 1."""
    runner = CliRunner()

    with patch("qcai.cli.ProtobufCodec") as mock_codec_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls:

        mock_codec_cls.decode_bytes.return_value = fake_graph
        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session
        mock_session.connect.side_effect = DeviceConflictError(
            "Quit Cortex Control first"
        )

        result = runner.invoke(main, ["push", str(valid_pb_file), "--slot", "160"])

    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )

    combined = result.output
    assert "quit cortex control" in combined.lower() or "cortex control" in combined.lower(), (
        f"Expected conflict message: {combined!r}"
    )


# ---------------------------------------------------------------------------
# Test 6: SlotOccupiedError → clean exit with occupied-slot message
# ---------------------------------------------------------------------------

def test_push_occupied_slot_exits_with_message(
    valid_pb_file: pathlib.Path, fake_graph: PresetGraph
) -> None:
    """When write_preset raises SlotOccupiedError, exit 1 with the slot message."""
    runner = CliRunner()

    with patch("qcai.cli.ProtobufCodec") as mock_codec_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls:

        mock_codec_cls.decode_bytes.return_value = fake_graph
        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session
        mock_session.write_preset.side_effect = SlotOccupiedError(
            "Slot 160 (Bank 21A) already contains 'My Plexi' — choose an empty slot."
        )

        result = runner.invoke(main, ["push", str(valid_pb_file), "--slot", "160"])

    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    combined = result.output
    assert "already contains" in combined.lower() or "occupied" in combined.lower() or "empty slot" in combined.lower(), (
        f"Expected occupied-slot message: {combined!r}"
    )
    # session must still be closed (finally block)
    mock_session.close.assert_called_once()
