# Phase 5: CLI & Integration - Pattern Map

**Mapped:** 2026-12-08
**Files analyzed:** 4 (2 modified, 2 created)
**Analogs found:** 4 / 4

---

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/qcai/session.py` (add method) | service | request-response | `session.py:read_current_preset()` lines 479–508 | exact |
| `src/qcai/cli.py` (restructure build/read/push) | controller | request-response | `cli.py:push` lines 474–500 (existing split pattern) | exact (anti-pattern → fix) |
| `tests/test_cli_build.py` (new) | test | request-response | `tests/test_cloud_push.py` lines 67–103 | exact |
| `tests/test_cli_sigint.py` (new) | test | event-driven | `tests/test_cloud_push.py` lines 199–257 | role-match |

---

## Pattern Assignments

### `src/qcai/session.py` — add `read_live_grid()` method

**Analog:** `src/qcai/session.py:read_current_preset()` (lines 479–508)

**Existing method to alias from** (lines 479–508):
```python
def read_current_preset(self):
    """Read the live grid state from the device without side effects.

    Uses RecallPreset{READ} — does NOT interrupt audio or discard unsaved edits.
    (Contrast with read_preset(setlist, slot) which DOES interrupt audio.)

    Returns:
        Preset_pb2.BinaryPreset instance containing the current preset.

    Raises:
        TimeoutError: If the device does not respond within 15 seconds.
        DeviceLostError: If the device is disconnected during the read.
    """
    from qcai.proto import Preset_pb2 as p

    # Send RecallPreset READ request — device responds with RecallPresetMessage (type 15)
    recall_msg = pa.RecallPresetMessage(action=_ACTION_READ)
    self._send_message(_MSG_RECALL_PRESET, recall_msg)
    logger.debug("SessionManager: RecallPreset READ sent")

    reply = self._recv_message(
        expected_type=_MSG_RECALL_PRESET,
        timeout=15.0,
    )

    logger.debug(
        "SessionManager: RecallPreset reply received — preset.name=%r",
        getattr(reply.preset, "name", "?"),
    )
    return reply.preset
```

**New method to add** — insert immediately after `read_current_preset()` (after line 508):
```python
def read_live_grid(self):
    """Read the current grid content without side effects.

    Alias for read_current_preset(). Used by write_preset() to check
    whether the target slot is occupied before writing.

    Returns:
        Preset_pb2.BinaryPreset instance containing the current preset.
    """
    return self.read_current_preset()
```

**Placement:** Insert between `read_current_preset()` (ends line 508) and `navigate_to_slot()` (starts line 510). The method is called at session.py line 606 inside `write_preset()`.

---

### `src/qcai/cli.py` — SIGINT-safe restructure for `build`, `read`, `push`

**Analog (anti-pattern that must be fixed):** `cli.py:push` lines 474–500 — split lifecycle

**Current broken pattern** (push command, lines 474–500 — the ANTI-PATTERN):
```python
# Step 5: Connect USB session
session = SessionManager()
try:
    session.connect()
except DeviceConflictError as exc:
    click.echo(str(exc), err=True)
    sys.exit(1)
except DeviceNotFoundError as exc:
    click.echo(str(exc), err=True)
    sys.exit(1)
except DeviceLostError:
    click.echo("Device disconnected — reconnect your QC and retry.", err=True)
    sys.exit(1)

# Step 6: Write preset to device (T-04-13 — finally ensures session.close())
try:
    session.write_preset(graph, slot=slot)
except SlotOccupiedError as exc:
    click.echo(str(exc), err=True)
    sys.exit(1)
except DeviceLostError:
    click.echo("Device disconnected during write — reconnect your QC and retry.", err=True)
    sys.exit(1)
except Exception as exc:
    click.echo(f"Write failed: {exc}", err=True)
    sys.exit(1)
finally:
    session.close()
```

**Correct SIGINT-safe pattern to apply** — outer `try/finally` wraps entire connect→work lifecycle:
```python
session = SessionManager()
try:
    try:
        session.connect()
    except DeviceConflictError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceNotFoundError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceLostError:
        click.echo("Device disconnected — reconnect your QC and retry.", err=True)
        sys.exit(1)
    except TimeoutError as exc:
        click.echo(f"Device timeout during connect: {exc}", err=True)
        sys.exit(1)

    # ... actual work (write_preset / read_current_preset) ...

except KeyboardInterrupt:
    click.echo("\nInterrupted — releasing USB session.", err=True)
    sys.exit(130)
finally:
    session.close()
```

**Rule:** Remove any `session.close()` calls from individual `except` branches — the outer `finally` handles it. Do NOT call `sys.exit()` from inside the `finally` block.

---

### `src/qcai/cli.py` — Rich progress for `build` command

**No existing analog in codebase.** `rich` is in `pyproject.toml` but unused. Use RESEARCH.md pattern.

**Imports to add** at top of cli.py import block (after existing `import click`):
```python
from rich.progress import Progress, SpinnerColumn, TextColumn
```

**Rich progress pattern** — wrap slow steps inside the outer `try/finally session.close()`, BEFORE USB connect so error messages from generation don't get garbled by the spinner:
```python
# Inside build command, after slot resolution and before USB connect:
with Progress(
    SpinnerColumn(),
    TextColumn("[progress.description]{task.description}"),
    transient=True,  # clears the spinner after completion
) as progress:
    task = progress.add_task("Generating preset...", total=None)
    spec = tone_director.generate(description, catalog, planner, artist_profile=artist_profile)
    progress.update(task, description="Assembling blocks...")
    graph = planner.assemble(spec)
    # Progress context exits here — USB connect starts AFTER progress closes
```

**Key constraint:** Keep all `sys.exit()` error branches for `GenerationError` and `ValidationError` OUTSIDE the `with Progress(...)` block. Structure: generate+assemble inside Progress, then USB connect and write in a separate section with SIGINT wrap.

---

### `tests/test_cli_build.py` (new file)

**Analog:** `tests/test_cloud_push.py` lines 1–258

**Imports pattern** (copy from test_cloud_push.py lines 1–20):
```python
from __future__ import annotations

import pathlib
from unittest.mock import MagicMock, patch, call

import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.errors import GenerationError, ValidationError, NoAvailableSlotError
from qcai.models import PresetGraph
from qcai.transport import DeviceConflictError, DeviceNotFoundError
```

**Core CliRunner test pattern** (from test_cloud_push.py lines 67–103):
```python
def test_build_roundtrip_mocked(fake_graph: PresetGraph) -> None:
    """qc build calls generate → assemble → next_available_slot → connect → write_preset → close."""
    runner = CliRunner()

    with patch("qcai.cli.ToneDirector") as mock_td_cls, \
         patch("qcai.cli.BlockPlanner") as mock_planner_cls, \
         patch("qcai.cli.AIBankManager") as mock_bank_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls, \
         patch("qcai.cli._load_catalog") as mock_catalog:

        mock_td = MagicMock()
        mock_td_cls.return_value = mock_td
        mock_td.generate.return_value = MagicMock()

        mock_planner = MagicMock()
        mock_planner_cls.return_value = mock_planner
        mock_planner.assemble.return_value = fake_graph

        mock_bank = MagicMock()
        mock_bank_cls.return_value = mock_bank
        mock_bank.next_available_slot.return_value = 160

        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session

        result = runner.invoke(main, ["build", "warm blues tone"])

    assert result.exit_code == 0, f"exit={result.exit_code}\n{result.output}"
    assert mock_session.connect.call_count == 1
    mock_session.write_preset.assert_called_once_with(fake_graph, slot=160)
    assert mock_session.close.call_count == 1
```

**SIGINT test pattern** (from RESEARCH.md lines 433–443):
```python
def test_build_sigint_during_connect_calls_close() -> None:
    runner = CliRunner()
    with patch("qcai.cli.ToneDirector") as mock_td_cls, \
         patch("qcai.cli.BlockPlanner") as mock_planner_cls, \
         patch("qcai.cli.AIBankManager") as mock_bank_cls, \
         patch("qcai.cli.SessionManager") as mock_session_cls, \
         patch("qcai.cli._load_catalog"):

        mock_td_cls.return_value.generate.return_value = MagicMock()
        mock_planner_cls.return_value.assemble.return_value = PresetGraph(name="Test")
        mock_bank_cls.return_value.next_available_slot.return_value = 160
        mock_session = MagicMock()
        mock_session_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()

        result = runner.invoke(main, ["build", "warm blues"])

    mock_session.close.assert_called_once()
    assert result.exit_code != 0
```

---

### `tests/test_cli_sigint.py` (new file)

**Analog:** `tests/test_cloud_push.py` lines 199–257 (exception-during-connect tests)

**Core pattern** — inject `KeyboardInterrupt` via `side_effect` on `connect()`, verify `close()` is called:
```python
from __future__ import annotations

from unittest.mock import MagicMock, patch
import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.models import PresetGraph


def test_sigint_read_calls_close() -> None:
    """Ctrl+C during qc read connect releases the USB session."""
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["read"])
    mock_session.close.assert_called_once()
    assert result.exit_code != 0


def test_sigint_push_calls_close(tmp_path) -> None:
    """Ctrl+C during qc push connect releases the USB session."""
    # Need a valid .pb file so decode step passes
    runner = CliRunner()
    pb_file = tmp_path / "test.pb"
    with patch("qcai.cli.ProtobufCodec") as mock_codec_cls, \
         patch("qcai.cli.SessionManager") as mock_cls:
        mock_codec_cls.decode_bytes.return_value = PresetGraph(name="Test")
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()
        pb_file.write_bytes(b"fake")
        result = runner.invoke(main, ["push", str(pb_file), "--slot", "160"])
    mock_session.close.assert_called_once()
    assert result.exit_code != 0
```

---

## Shared Patterns

### Session Lifecycle (all USB commands: build, read, push)
**Source:** `src/qcai/cli.py` push command lines 474–500 (current structure to restructure)
**Apply to:** `build`, `read`, `push` commands in cli.py

The shared pattern for every USB command is:
```python
session = SessionManager()
try:
    try:
        session.connect()
    except DeviceConflictError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceNotFoundError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceLostError:
        click.echo("Device disconnected — reconnect your QC and retry.", err=True)
        sys.exit(1)
    except TimeoutError as exc:
        click.echo(f"Device timeout during connect: {exc}", err=True)
        sys.exit(1)
    # ... command-specific work ...
except KeyboardInterrupt:
    click.echo("\nInterrupted — releasing USB session.", err=True)
    sys.exit(130)
finally:
    session.close()
```

### Error Output Convention
**Source:** `src/qcai/cli.py` throughout (CLAUDE.md contract)
**Apply to:** All click commands
```python
click.echo(str(exc), err=True)   # errors → stderr
click.echo(data_string)           # data → stdout (no err=True)
sys.exit(1)                       # non-zero on any error
sys.exit(130)                     # SIGINT convention (128 + 2)
```

### CliRunner Mock Test Structure
**Source:** `tests/test_cloud_push.py` lines 74–103
**Apply to:** `tests/test_cli_build.py`, `tests/test_cli_sigint.py`
```python
runner = CliRunner()
with patch("qcai.cli.SessionManager") as mock_session_cls:
    mock_session = MagicMock()
    mock_session_cls.return_value = mock_session
    result = runner.invoke(main, ["<command>", "<args>"])
assert result.exit_code == 0, f"exit={result.exit_code}\n{result.output}"
mock_session.close.assert_called_once()
```

---

## No Analog Found

No files in Phase 5 lack a close analog. The Rich progress addition in `build` has no codebase analog (rich is unused), but the RESEARCH.md provides a complete, concrete pattern with specific API calls.

---

## Metadata

**Analog search scope:** `src/qcai/`, `tests/`
**Files scanned:** `cli.py` (596 lines), `session.py` (655 lines), `tests/test_cloud_push.py` (258 lines)
**Pattern extraction date:** 2026-12-08
