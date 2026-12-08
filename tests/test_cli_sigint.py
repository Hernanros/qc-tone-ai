"""Tests for SIGINT safety and timeout handling in qc read, push, search, download.

Covers CLI-03, CLI-04, CLI-05 — STRIDE mitigations T-05-06, T-05-07, T-05-08, T-05-09.

RED phase: SIGINT/timeout tests for read/push/search/download must FAIL until Task 2
hardens cli.py with the outer try/except KeyboardInterrupt/finally pattern.
GREEN phase: all 10 tests pass after Task 2.
"""
from __future__ import annotations

import json
import pathlib
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.models import PresetGraph


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_pb(tmp_path: pathlib.Path, name: str = "t.pb") -> pathlib.Path:
    """Write a minimal fake .pb file and return its path."""
    p = tmp_path / name
    p.write_bytes(b"fake")
    return p


def _make_last_search(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a last_search.json with one preset result, return its path."""
    p = tmp_path / "last_search.json"
    p.write_text(
        json.dumps({
            "query": "ambient",
            "results": [
                {
                    "index": 1,
                    "id": "abc123",
                    "name": "Ambient Test",
                    "author": "testuser",
                    "item_type": "preset",
                    "stars": 5,
                    "description": "test preset",
                }
            ],
        }),
        encoding="utf-8",
    )
    return p


# ---------------------------------------------------------------------------
# read() SIGINT / timeout / success tests
# ---------------------------------------------------------------------------


def test_sigint_read_during_connect() -> None:
    """Ctrl+C during session.connect() in qc read exits 130 and calls close once.

    USB handle must be released even when connect raises KeyboardInterrupt (T-05-06).
    """
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["read"])
    assert result.exit_code == 130, (
        f"Expected exit 130 (SIGINT convention), got {result.exit_code}.\n"
        f"Output: {result.output!r}"
    )
    mock_session.close.assert_called_once()


def test_sigint_read_during_read() -> None:
    """Ctrl+C during read_current_preset() exits 130 and calls close once (T-05-06)."""
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.read_current_preset.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["read"])
    assert result.exit_code == 130, (
        f"Expected exit 130, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_session.close.assert_called_once()


def test_read_connect_timeout() -> None:
    """TimeoutError from connect() gives friendly timeout message, exit 1, close once (T-05-07)."""
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = TimeoutError("boot")
        result = runner.invoke(main, ["read"])
    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_session.close.assert_called_once()
    assert "timeout" in result.output.lower(), (
        f"Expected 'timeout' (case-insensitive) in output; got {result.output!r}"
    )


def test_read_success_closes_once() -> None:
    """Successful qc read exits 0, prints formatted output, calls close exactly once."""
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls, \
         patch("qcai.cli.ProtobufCodec") as mock_codec, \
         patch("qcai.cli._format_preset") as mock_format:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_codec.decode.return_value = PresetGraph(name="Live")
        mock_format.return_value = "PRESET-DUMP"
        result = runner.invoke(main, ["read"])
    assert result.exit_code == 0, (
        f"Expected exit 0, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    assert "PRESET-DUMP" in result.output
    mock_session.close.assert_called_once()


# ---------------------------------------------------------------------------
# push() SIGINT / timeout / bad-file tests
# ---------------------------------------------------------------------------


def test_sigint_push_during_connect(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during connect() in qc push exits 130, close called once, write_preset not called."""
    pb = _make_pb(tmp_path)
    runner = CliRunner()
    with patch("qcai.cli.ProtobufCodec") as mock_codec, \
         patch("qcai.cli.SessionManager") as mock_cls:
        mock_codec.decode_bytes.return_value = PresetGraph(name="T")
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["push", str(pb), "--slot", "160"])
    assert result.exit_code == 130, (
        f"Expected exit 130, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_session.close.assert_called_once()
    mock_session.write_preset.assert_not_called()


def test_sigint_push_during_write(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during write_preset() in qc push exits 130 and calls close once."""
    pb = _make_pb(tmp_path)
    runner = CliRunner()
    with patch("qcai.cli.ProtobufCodec") as mock_codec, \
         patch("qcai.cli.SessionManager") as mock_cls:
        mock_codec.decode_bytes.return_value = PresetGraph(name="T")
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.write_preset.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["push", str(pb), "--slot", "160"])
    assert result.exit_code == 130, (
        f"Expected exit 130, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_session.close.assert_called_once()


def test_push_connect_timeout(tmp_path: pathlib.Path) -> None:
    """TimeoutError from connect() in qc push exits 1 and calls close once (T-05-07)."""
    pb = _make_pb(tmp_path)
    runner = CliRunner()
    with patch("qcai.cli.ProtobufCodec") as mock_codec, \
         patch("qcai.cli.SessionManager") as mock_cls:
        mock_codec.decode_bytes.return_value = PresetGraph(name="T")
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = TimeoutError("boot")
        result = runner.invoke(main, ["push", str(pb), "--slot", "160"])
    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_session.close.assert_called_once()


def test_push_bad_file_never_opens_session(tmp_path: pathlib.Path) -> None:
    """Malformed .pb file: decode_bytes fails before USB session opened (T-04-12 regression).

    SessionManager must NOT be instantiated — bad bytes must never reach USB.
    """
    pb = _make_pb(tmp_path)
    runner = CliRunner()
    with patch("qcai.cli.ProtobufCodec") as mock_codec, \
         patch("qcai.cli.SessionManager") as mock_cls:
        mock_codec.decode_bytes.side_effect = ValueError("bad bytes")
        result = runner.invoke(main, ["push", str(pb), "--slot", "160"])
    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    assert mock_cls.call_count == 0, (
        f"SessionManager must NOT be instantiated when decode fails; "
        f"call_count={mock_cls.call_count}"
    )


# ---------------------------------------------------------------------------
# search() / download() SIGINT tests
# ---------------------------------------------------------------------------


def test_sigint_search_exits_130() -> None:
    """Ctrl+C during cloud search exits 130; CloudBrowser.__exit__ called once (T-05-09)."""
    runner = CliRunner()
    with patch("qcai.cli.CloudBrowser") as mock_cb_cls:
        mock_browser = MagicMock()
        mock_cb_cls.return_value.__enter__.return_value = mock_browser
        mock_cb_cls.return_value.__exit__.return_value = False
        mock_browser.search.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["search", "ambient"])
    assert result.exit_code == 130, (
        f"Expected exit 130, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_cb_cls.return_value.__exit__.assert_called_once()


def test_sigint_download_exits_130(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during cloud download exits 130; CloudBrowser.__exit__ called once (T-05-09)."""
    last_search = _make_last_search(tmp_path)
    runner = CliRunner()
    with patch("qcai.cli._LAST_SEARCH_FILE", last_search), \
         patch("qcai.cli.CloudBrowser") as mock_cb_cls:
        mock_browser = MagicMock()
        mock_cb_cls.return_value.__enter__.return_value = mock_browser
        mock_cb_cls.return_value.__exit__.return_value = False
        mock_browser.download.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["download", "1"])
    assert result.exit_code == 130, (
        f"Expected exit 130, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mock_cb_cls.return_value.__exit__.assert_called_once()
