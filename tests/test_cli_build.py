"""Tests for qc build command — end-to-end mocked, Rich progress, SIGINT, timeout, alias.

Covers CLI-01 (qc build end-to-end mocked) and CLI-05 (Ctrl+C releases USB).
STRIDE mitigations T-05-01, T-05-02, T-05-03, T-05-04.
"""
from __future__ import annotations

import contextlib
import pathlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch, sentinel

import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.errors import GenerationError, ValidationError, NoAvailableSlotError
from qcai.models import PresetGraph, ChainGraph, BlockGraph
from qcai.session import SessionManager


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_graph() -> PresetGraph:
    """Minimal PresetGraph for mocked build tests."""
    return PresetGraph(
        name="Test",
        chains=[ChainGraph(row=0, blocks=[BlockGraph(model_hash=0x1234, column=0)])],
    )


@contextlib.contextmanager
def _patched_build():
    """Patch all qc build dependencies; yield a SimpleNamespace of mocks.

    Patches: ToneDirector, BlockPlanner, AIBankManager, SessionManager,
    _load_catalog. Configures default happy-path return values.

    Does NOT patch qcai.cli.Progress — tests that need Progress assertions
    add that patch explicitly.
    """
    with patch("qcai.cli.ToneDirector") as mock_td_cls, \
         patch("qcai.cli.BlockPlanner") as mock_planner_cls, \
         patch("qcai.cli.AIBankManager") as mock_bank_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls, \
         patch("qcai.cli._load_catalog") as mock_catalog_fn:

        mock_td = mock_td_cls.return_value
        mock_td.generate.return_value = MagicMock()

        mock_planner = mock_planner_cls.return_value
        mock_planner.assemble.return_value = _make_graph()

        mock_bank = mock_bank_cls.return_value
        mock_bank.is_used.return_value = False
        mock_bank.next_available_slot.return_value = 160

        mock_catalog = MagicMock()
        mock_catalog.lookup_by_hash.return_value.name = "Amp"
        mock_catalog_fn.return_value = mock_catalog

        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session

        yield SimpleNamespace(
            td=mock_td,
            td_cls=mock_td_cls,
            planner=mock_planner,
            planner_cls=mock_planner_cls,
            bank=mock_bank,
            bank_cls=mock_bank_cls,
            session=mock_session,
            session_cls=mock_session_cls,
            catalog=mock_catalog,
            catalog_fn=mock_catalog_fn,
        )


# ---------------------------------------------------------------------------
# Test 1: Happy-path roundtrip
# ---------------------------------------------------------------------------


def test_build_roundtrip_mocked(tmp_path: pathlib.Path) -> None:
    """qc build calls generate → assemble → next_available_slot → connect →
    write_preset(graph, slot=160) → close → mark_used(160, "Test").

    stdout must contain 'Preset: Test' and 'Slot: 160'.
    """
    runner = CliRunner()
    with _patched_build() as mocks:
        result = runner.invoke(
            main,
            ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
        )

    assert result.exit_code == 0, f"exit={result.exit_code}\n{result.output}"
    # connect called once for write + once for post-build readback verification
    assert mocks.session.connect.call_count >= 1
    mocks.session.write_preset.assert_called_once_with(_make_graph(), slot=160)
    assert mocks.session.close.call_count >= 1
    mocks.bank.mark_used.assert_called_once_with(160, "Test")
    assert "Preset: Test" in result.output
    assert "Slot: 160" in result.output


# ---------------------------------------------------------------------------
# Test 2: Rich progress calls
# ---------------------------------------------------------------------------


def test_rich_progress(tmp_path: pathlib.Path) -> None:
    """qc build uses Progress spinner during generation and assembly.

    After a successful build, progress.add_task was called with a description
    containing 'Generating' and progress.update was called with a description
    containing 'Assembling'.
    """
    runner = CliRunner()
    progress_mock = MagicMock()
    mock_progress_cls = MagicMock()
    mock_progress_cls.return_value.__enter__ = MagicMock(return_value=progress_mock)
    mock_progress_cls.return_value.__exit__ = MagicMock(return_value=False)

    with _patched_build():
        with patch("qcai.cli.Progress", mock_progress_cls):
            result = runner.invoke(
                main,
                ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
            )

    assert result.exit_code == 0, f"exit={result.exit_code}\n{result.output}"

    # add_task must be called with a description containing "Generating"
    add_task_calls = progress_mock.add_task.call_args_list
    assert len(add_task_calls) > 0, "progress.add_task was never called"
    assert any(
        "Generating" in str(arg)
        for call in add_task_calls
        for arg in list(call.args) + list(call.kwargs.values())
    ), f"Expected 'Generating' in add_task args; got {add_task_calls}"

    # update must be called with a description containing "Assembling"
    update_calls = progress_mock.update.call_args_list
    assert len(update_calls) > 0, "progress.update was never called"
    assert any(
        "Assembling" in str(val)
        for call in update_calls
        for val in list(call.kwargs.values())
    ), f"Expected 'Assembling' in update kwargs; got {update_calls}"


# ---------------------------------------------------------------------------
# Test 3: SIGINT during connect → close called, exit 130
# ---------------------------------------------------------------------------


def test_build_sigint_during_connect_calls_close(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during session.connect() must call session.close() and exit 130.

    USB handle must be released even when connect raises KeyboardInterrupt
    (T-05-01).
    """
    runner = CliRunner()
    with _patched_build() as mocks:
        mocks.session.connect.side_effect = KeyboardInterrupt()
        result = runner.invoke(
            main,
            ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
        )

    assert result.exit_code == 130, (
        f"Expected exit 130 (SIGINT convention), got {result.exit_code}.\n"
        f"Output: {result.output!r}"
    )
    mocks.session.close.assert_called_once()
    mocks.session.write_preset.assert_not_called()
    mocks.bank.mark_used.assert_not_called()


# ---------------------------------------------------------------------------
# Test 4: SIGINT during write → close called, exit 130
# ---------------------------------------------------------------------------


def test_build_sigint_during_write_calls_close(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during write_preset() must call session.close() and exit 130.

    USB handle must be released (T-05-01).
    """
    runner = CliRunner()
    with _patched_build() as mocks:
        mocks.session.write_preset.side_effect = KeyboardInterrupt()
        result = runner.invoke(
            main,
            ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
        )

    assert result.exit_code == 130, (
        f"Expected exit 130 (SIGINT convention), got {result.exit_code}.\n"
        f"Output: {result.output!r}"
    )
    mocks.session.close.assert_called_once()
    mocks.bank.mark_used.assert_not_called()


# ---------------------------------------------------------------------------
# Test 5: SIGINT during generate → exit 130, SessionManager never created
# ---------------------------------------------------------------------------


def test_build_sigint_during_generate_exits_130(tmp_path: pathlib.Path) -> None:
    """Ctrl+C during ToneDirector.generate() exits 130 and never opens USB.

    SessionManager must NOT be instantiated — no USB handle was opened so
    no cleanup is needed (outer finally: session is None, so close not called).
    """
    runner = CliRunner()
    with _patched_build() as mocks:
        mocks.td.generate.side_effect = KeyboardInterrupt()
        result = runner.invoke(
            main,
            ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
        )

    assert result.exit_code == 130, (
        f"Expected exit 130 (SIGINT convention), got {result.exit_code}.\n"
        f"Output: {result.output!r}"
    )
    assert mocks.session_cls.call_count == 0, (
        f"SessionManager must NOT be instantiated during generate-phase SIGINT; "
        f"call_count={mocks.session_cls.call_count}"
    )


# ---------------------------------------------------------------------------
# Test 6: Connect TimeoutError → friendly message, exit 1, session closed
# ---------------------------------------------------------------------------


def test_build_connect_timeout_friendly(tmp_path: pathlib.Path) -> None:
    """TimeoutError from session.connect() surfaces a friendly message and exits 1.

    'timeout' must appear (case-insensitive) in output (T-05-02).
    session.close() must still be called (outer finally).
    """
    runner = CliRunner()
    with _patched_build() as mocks:
        mocks.session.connect.side_effect = TimeoutError("no version reply")
        result = runner.invoke(
            main,
            ["build", "warm blues tone", "--state-file", str(tmp_path / "banks.json")],
        )

    assert result.exit_code == 1, (
        f"Expected exit 1, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    mocks.session.close.assert_called_once()
    combined = result.output
    assert "timeout" in combined.lower(), (
        f"Expected 'timeout' (case-insensitive) in output; got {combined!r}"
    )


# ---------------------------------------------------------------------------
# Test 7: read_live_grid() is an alias for read_current_preset()
# ---------------------------------------------------------------------------


def test_read_live_grid_aliases_read_current_preset() -> None:
    """SessionManager.read_live_grid() must delegate to read_current_preset().

    Constructs a SessionManager with an injected transport mock (no USB).
    Patches read_current_preset with a sentinel return value and verifies
    read_live_grid() returns the same sentinel (T-05-03).
    """
    transport = MagicMock()
    session = SessionManager(transport=transport)

    with patch.object(session, "read_current_preset", return_value=sentinel.preset) as mock_rcp:
        result = session.read_live_grid()

    assert result is sentinel.preset, (
        f"read_live_grid() must return read_current_preset()'s value; got {result!r}"
    )
    mock_rcp.assert_called_once_with()
