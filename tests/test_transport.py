"""Tests for HIDTransport: DeviceConflictError, write-stall swallow, DeviceLostError.

All tests run offline — no hardware required. ctypes IOKit calls are mocked.
"""

import queue
import threading
import unittest
from unittest.mock import MagicMock, patch

import pytest

from qcai.transport import (
    DeviceConflictError,
    DeviceLostError,
    DeviceNotFoundError,
    HIDTransport,
    kIOReturnExclusiveAccess,
    kIOReturnSuccess,
)

# ---------------------------------------------------------------------------
# IOKit return codes used in tests
# ---------------------------------------------------------------------------
_kIOReturnError = 0xE0005000   # Normal write stall — the QC always returns this


# ---------------------------------------------------------------------------
# Helper: build a minimal mock IOKit + CoreFoundation pair that lets
# HIDTransport.open() run without real hardware.
# ---------------------------------------------------------------------------

def _make_mock_iokit(open_return=kIOReturnSuccess, manager_open_return=kIOReturnSuccess,
                     setrep_return=kIOReturnSuccess):
    """Return a mock IOKit object suitable for patching _iokit in transport.py."""
    iokit = MagicMock()

    # Manager creation
    iokit.IOHIDManagerCreate.return_value = 0x1000  # fake non-null manager ref

    # Manager open
    iokit.IOHIDManagerOpen.return_value = manager_open_return

    # Device open (the per-device exclusive open)
    iokit.IOHIDDeviceOpen.return_value = open_return

    # SetReport (write)
    iokit.IOHIDDeviceSetReport.return_value = setrep_return

    # Other calls are fire-and-forget voids
    return iokit


def _make_mock_cf(device_found=True):
    """Return a mock CoreFoundation object."""
    cf = MagicMock()
    # CFRunLoopGetCurrent — return fake run loop ref
    cf.CFRunLoopGetCurrent.return_value = 0x2000
    # CFRunLoopRunInMode — simulate that device matching callback fires
    # We'll patch the callback registration to inject a device instead
    cf.CFRunLoopRunInMode.return_value = 0  # kCFRunLoopRunHandledSource
    # CF object creation calls
    cf.CFStringCreateWithCString.return_value = 0x3000
    cf.CFNumberCreate.return_value = 0x4000
    cf.CFDictionaryCreate.return_value = 0x5000
    return cf


# ---------------------------------------------------------------------------
# DeviceConflictError tests
# ---------------------------------------------------------------------------

class TestDeviceConflictError:
    """DeviceConflictError when IOHIDDeviceOpen returns kIOReturnExclusiveAccess."""

    def test_open_raises_device_conflict_on_exclusive_access(self):
        """open() raises DeviceConflictError when kIOReturnExclusiveAccess returned."""
        import qcai.transport as transport_mod

        mock_iokit = _make_mock_iokit(open_return=kIOReturnExclusiveAccess)
        mock_cf = _make_mock_cf()

        # We need to inject a fake device ref into found_devices during the
        # callback registration phase. We do this by side-effecting the
        # IOHIDManagerRegisterDeviceMatchingCallback call.
        fake_device_ref = 0x9000

        def _register_callback_side_effect(manager, callback_ptr, context):
            """Simulate the device-matched callback firing with a fake device ref."""
            # callback_ptr is the ctypes CFUNCTYPE — call it to inject the device
            try:
                callback_ptr(None, kIOReturnSuccess, manager, fake_device_ref)
            except Exception:
                pass  # noqa: S110 — callback may fail in mock context

        mock_iokit.IOHIDManagerRegisterDeviceMatchingCallback.side_effect = (
            _register_callback_side_effect
        )

        original_iokit = transport_mod._iokit
        original_cf = transport_mod._cf
        try:
            transport_mod._iokit = mock_iokit
            transport_mod._cf = mock_cf
            # Patch _kCFRunLoopDefaultMode and dictionary callbacks
            # _kCFTypeDictionaryKeyCallBacks is used with ctypes.addressof(),
            # so it must be a ctypes Structure (not a MagicMock).
            transport_mod._kCFRunLoopDefaultMode = 0x6000
            import ctypes as _ctypes
            transport_mod._kCFTypeDictionaryKeyCallBacks = _ctypes.c_void_p(0)
            transport_mod._kCFTypeDictionaryValueCallBacks = _ctypes.c_void_p(0)

            t = HIDTransport()
            with pytest.raises(DeviceConflictError):
                t.open()
        finally:
            transport_mod._iokit = original_iokit
            transport_mod._cf = original_cf

    def test_device_conflict_message_contains_quit_cortex(self):
        """DeviceConflictError message contains 'Quit Cortex Control' (PROT-03)."""
        import qcai.transport as transport_mod

        mock_iokit = _make_mock_iokit(open_return=kIOReturnExclusiveAccess)
        mock_cf = _make_mock_cf()
        fake_device_ref = 0x9000

        def _register_callback_side_effect(manager, callback_ptr, context):
            try:
                callback_ptr(None, kIOReturnSuccess, manager, fake_device_ref)
            except Exception:
                pass

        mock_iokit.IOHIDManagerRegisterDeviceMatchingCallback.side_effect = (
            _register_callback_side_effect
        )

        original_iokit = transport_mod._iokit
        original_cf = transport_mod._cf
        try:
            transport_mod._iokit = mock_iokit
            transport_mod._cf = mock_cf
            transport_mod._kCFRunLoopDefaultMode = 0x6000
            import ctypes as _ctypes
            transport_mod._kCFTypeDictionaryKeyCallBacks = _ctypes.c_void_p(0)
            transport_mod._kCFTypeDictionaryValueCallBacks = _ctypes.c_void_p(0)

            t = HIDTransport()
            with pytest.raises(DeviceConflictError) as exc_info:
                t.open()

            assert "Quit Cortex Control" in str(exc_info.value)
        finally:
            transport_mod._iokit = original_iokit
            transport_mod._cf = original_cf


# ---------------------------------------------------------------------------
# Write-stall swallow tests (T-03-03)
# ---------------------------------------------------------------------------

class TestWriteStallSwallow:
    """HIDTransport.send() must NOT raise on any IOKit write error."""

    def _make_transport_with_device(self, setrep_return: int) -> HIDTransport:
        """Return a HIDTransport with a fake open device and given SetReport return."""
        import qcai.transport as transport_mod

        t = HIDTransport()
        # Inject a fake open device directly (bypass open())
        t._device_ref = 0x9000
        t._write_lock = threading.Lock()

        # Patch _iokit at module level
        mock_iokit = MagicMock()
        mock_iokit.IOHIDDeviceSetReport.return_value = setrep_return
        t._iokit_ref = mock_iokit  # store for cleanup

        self._original_iokit = transport_mod._iokit
        # Ensure frameworks are "loaded" by setting the module globals
        transport_mod._iokit = mock_iokit

        return t

    def _restore(self):
        import qcai.transport as transport_mod
        transport_mod._iokit = self._original_iokit

    def test_send_does_not_raise_on_nonzero_error_code(self):
        """send() does not raise when IOHIDDeviceSetReport returns non-zero."""
        import qcai.transport as transport_mod
        t = HIDTransport()
        t._device_ref = 0x9000
        t._write_lock = threading.Lock()
        mock_iokit = MagicMock()
        mock_iokit.IOHIDDeviceSetReport.return_value = 0x00000001  # generic error
        original = transport_mod._iokit
        try:
            transport_mod._iokit = mock_iokit
            report = b"\x02" + b"\x00" * 128  # 129 bytes
            # Must not raise
            t.send(report)
        finally:
            transport_mod._iokit = original

    def test_send_does_not_raise_on_write_stall_error(self):
        """send() does not raise when IOHIDDeviceSetReport returns 0xE0005000 (write stall)."""
        import qcai.transport as transport_mod
        t = HIDTransport()
        t._device_ref = 0x9000
        t._write_lock = threading.Lock()
        mock_iokit = MagicMock()
        mock_iokit.IOHIDDeviceSetReport.return_value = _kIOReturnError
        original = transport_mod._iokit
        try:
            transport_mod._iokit = mock_iokit
            report = b"\x02" + b"\x00" * 128  # 129 bytes
            # Must not raise — 0xE0005000 is the NORMAL write stall
            t.send(report)
        finally:
            transport_mod._iokit = original

    def test_send_does_not_raise_on_success(self):
        """send() does not raise on kIOReturnSuccess."""
        import qcai.transport as transport_mod
        t = HIDTransport()
        t._device_ref = 0x9000
        t._write_lock = threading.Lock()
        mock_iokit = MagicMock()
        mock_iokit.IOHIDDeviceSetReport.return_value = kIOReturnSuccess
        original = transport_mod._iokit
        try:
            transport_mod._iokit = mock_iokit
            report = b"\x02" + b"\x00" * 128
            t.send(report)
        finally:
            transport_mod._iokit = original


# ---------------------------------------------------------------------------
# DeviceLostError tests (D-03 / two-failure sentinel)
# ---------------------------------------------------------------------------

class TestDeviceLostError:
    """DeviceLostError propagation via recv_queue_get."""

    def test_device_lost_error_message_contains_device_disconnected(self):
        """DeviceLostError message contains 'Device disconnected' (D-03)."""
        err = DeviceLostError("Device disconnected — reconnect your QC and retry.")
        assert "Device disconnected" in str(err)

    def test_recv_queue_get_raises_device_lost_error_from_sentinel(self):
        """recv_queue_get raises DeviceLostError when sentinel is in the queue."""
        t = HIDTransport()
        # Inject the queue with a DeviceLostError sentinel directly
        sentinel = DeviceLostError("Device disconnected — reconnect your QC and retry.")
        t._recv_queue.put(sentinel)

        with pytest.raises(DeviceLostError, match="Device disconnected"):
            t.recv_queue_get(timeout=1.0)

    def test_recv_queue_get_returns_bytes_normally(self):
        """recv_queue_get returns bytes when the queue has a normal report."""
        t = HIDTransport()
        fake_report = b"\x01" + b"\x00" * 128
        t._recv_queue.put(fake_report)

        result = t.recv_queue_get(timeout=1.0)
        assert result == fake_report

    def test_recv_queue_get_raises_queue_empty_on_timeout(self):
        """recv_queue_get raises queue.Empty when timeout elapses with empty queue."""
        t = HIDTransport()
        # Queue is empty; should raise queue.Empty after timeout
        with pytest.raises(queue.Empty):
            t.recv_queue_get(timeout=0.05)  # 50ms timeout

    def test_write_lock_attribute_exists(self):
        """HIDTransport.__init__ creates _write_lock (threading.Lock)."""
        t = HIDTransport()
        assert hasattr(t, "_write_lock")
        assert isinstance(t._write_lock, type(threading.Lock()))

    def test_recv_queue_attribute_is_queue(self):
        """HIDTransport.__init__ creates _recv_queue (queue.Queue)."""
        t = HIDTransport()
        assert hasattr(t, "_recv_queue")
        assert isinstance(t._recv_queue, queue.Queue)
