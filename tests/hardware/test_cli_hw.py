"""Hardware-gated subprocess tests for qc read and real-SIGINT teardown.

These tests require a physical Quad Cortex connected via USB and Cortex Control
NOT running. Set QCAI_HW_TEST=1 to enable.

Gate: without QCAI_HW_TEST=1 the entire module is skipped — not an error.
Run: QCAI_HW_TEST=1 uv run pytest tests/hardware/test_cli_hw.py -v

T-05-11: File is read-only — only qc read is invoked; no slot writes in this file.
T-05-13: Follow-up `qc read` asserts handle released (no DeviceConflictError).
"""

import os
import pathlib
import signal
import subprocess
import time

import pytest

# Project root is 2 levels up from this file (tests/hardware/test_cli_hw.py)
_PROJECT_ROOT = pathlib.Path(__file__).parents[2]


@pytest.fixture(scope="module", autouse=True)
def require_hw():
    """Skip entire module unless QCAI_HW_TEST=1 is set.

    This guard prevents hardware tests from running in CI or offline environments
    where no Quad Cortex is attached.
    """
    if not os.environ.get("QCAI_HW_TEST"):
        pytest.skip(
            "Hardware tests require QCAI_HW_TEST=1 and connected QC",
            allow_module_level=True,
        )


def _qc_read_cmd() -> list[str]:
    """Return the command list to invoke `qc read`.

    Prefers the venv's `qc` script directly (reliable SIGINT target — signal goes
    straight to the Python process rather than through the uv wrapper) when
    .venv/bin/qc exists under the project root. Falls back to `uv run qc read`;
    current uv versions forward SIGINT to the child process automatically.
    """
    venv_qc = _PROJECT_ROOT / ".venv" / "bin" / "qc"
    if venv_qc.exists():
        return [str(venv_qc), "read"]
    return ["uv", "run", "qc", "read"]


def test_qc_read_live():
    """qc read against the live device prints a block summary and exits 0 (CLI-04).

    Verifies:
    - returncode == 0
    - stdout is non-empty (the block summary was printed)
    """
    result = subprocess.run(
        _qc_read_cmd(),
        capture_output=True,
        text=True,
        timeout=60,
        cwd=_PROJECT_ROOT,
    )
    assert result.returncode == 0, (
        f"qc read failed (exit {result.returncode})\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )
    assert result.stdout.strip(), (
        f"qc read produced no output\n"
        f"stdout: {result.stdout!r}\n"
        f"stderr: {result.stderr}"
    )


def test_sigint_during_connect_releases_handle():
    """SIGINT during the connect window (before read) exits 130 and releases the handle (CLI-05, T-05-13).

    Steps:
      1. Start `qc read`.
      2. Sleep 2.0s — inside the ~7s connect/handshake window.
      3. Send SIGINT to the process.
      4. Drain pipes and wait for exit (communicate timeout=15s).
      5. Assert returncode == 130 (KeyboardInterrupt handled, USB session released).
      6. Sleep 1.0s to let the OS release the HID handle.
      7. Run `qc read` again — assert returncode == 0 and no "Quit Cortex Control" in stderr.
    """
    cmd = _qc_read_cmd()

    # Steps 1-3: Start, wait in connect window, send SIGINT
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=_PROJECT_ROOT,
    )
    time.sleep(2.0)
    proc.send_signal(signal.SIGINT)

    # Step 4: Drain pipes and wait — avoids pipe-buffer deadlock
    try:
        stdout, stderr = proc.communicate(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise AssertionError(
            f"qc read did not exit within 15s after SIGINT\n"
            f"stdout: {stdout}\nstderr: {stderr}"
        )

    # Step 5: Expect exit 130 (SIGINT / KeyboardInterrupt convention)
    assert proc.returncode == 130, (
        f"Expected exit 130 after SIGINT during connect, got {proc.returncode}\n"
        f"stdout: {stdout}\nstderr: {stderr}"
    )

    # Step 6: Brief pause for OS HID handle release
    time.sleep(1.0)

    # Step 7: Follow-up read must succeed — no handle wedge (T-05-13)
    follow_up = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=_PROJECT_ROOT,
    )
    assert follow_up.returncode == 0, (
        f"Follow-up qc read failed after SIGINT teardown (exit {follow_up.returncode})\n"
        f"stdout: {follow_up.stdout}\nstderr: {follow_up.stderr}"
    )
    assert "Quit Cortex Control" not in follow_up.stderr, (
        f"Handle was wedged: 'Quit Cortex Control' found in follow-up stderr\n"
        f"stderr: {follow_up.stderr}"
    )


def test_sigint_during_read_releases_handle():
    """SIGINT after connect (during/around the read phase) releases the handle (CLI-05, T-05-13).

    Steps:
      1. Start `qc read`.
      2. Sleep 8.0s — past the ~7s connect/handshake window, into the read phase.
      3. Send SIGINT to the process.
      4. Drain pipes and wait for exit (communicate timeout=15s).
      5. Assert returncode in (0, 130):
           - 0 means the read completed naturally before the signal arrived.
           - 130 means the signal was received during the read phase.
         Either way the USB handle must be released.
      6. Sleep 1.0s.
      7. Run `qc read` again — assert returncode == 0 (handle released in both cases).
    """
    cmd = _qc_read_cmd()

    # Steps 1-3: Start, wait past connect phase, send SIGINT
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=_PROJECT_ROOT,
    )
    time.sleep(8.0)
    proc.send_signal(signal.SIGINT)

    # Step 4: Drain pipes and wait — avoids pipe-buffer deadlock
    try:
        stdout, stderr = proc.communicate(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise AssertionError(
            f"qc read did not exit within 15s after SIGINT\n"
            f"stdout: {stdout}\nstderr: {stderr}"
        )

    # Step 5: Accept exit 0 (read completed) or 130 (interrupted during read)
    assert proc.returncode in (0, 130), (
        f"Expected exit 0 or 130 after SIGINT during read, got {proc.returncode}\n"
        f"stdout: {stdout}\nstderr: {stderr}"
    )

    # Step 6: Brief pause for OS HID handle release
    time.sleep(1.0)

    # Step 7: Follow-up read must succeed — no handle wedge (T-05-13)
    follow_up = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=_PROJECT_ROOT,
    )
    assert follow_up.returncode == 0, (
        f"Follow-up qc read failed after post-read SIGINT (exit {follow_up.returncode})\n"
        f"stdout: {follow_up.stdout}\nstderr: {follow_up.stderr}"
    )
    assert "Quit Cortex Control" not in follow_up.stderr, (
        f"Handle was wedged: 'Quit Cortex Control' found in follow-up stderr\n"
        f"stderr: {follow_up.stderr}"
    )
