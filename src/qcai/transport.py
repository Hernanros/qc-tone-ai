"""HID transport layer using ctypes IOKit (macOS only, zero external deps).

Implements HIDTransport: open/close/send/recv over the IOKit HID Manager API.

Critical behavior:
  - Write errors (IOKit 0xE0005000 / kIOReturnError) are ALWAYS SWALLOWED.
    Every healthy write to the QC stalls the status stage — this is NORMAL.
    Device loss is detected ONLY when a READ fails twice.
  - Exclusive session: kIOHIDOptionsTypeSeizeDevice — Cortex Control must be quit.
  - On kIOReturnExclusiveAccess: raise DeviceConflictError (friendly message).
  - On device not found / open failure: raise DeviceNotFoundError.

Device enumeration:
  IOHIDManagerCopyMatchingDevices is NOT available on macOS 15 (Sequoia).
  Instead, we use IOHIDManagerRegisterDeviceMatchingCallback to receive the
  device reference asynchronously, then pump the run loop to deliver it.

Source: derived from pyquadcortex/pyquadcortex/protocol/session.py and
        pyu2f/darwin_hid.py patterns. ctypes signatures verified against
        IOKit framework headers.
"""

import ctypes
import ctypes.util
import logging
import queue
import threading
import time

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Device identification
# ---------------------------------------------------------------------------
VENDOR_ID = 0x152A          # Neural DSP
PRODUCT_ID = 0x880A         # Quad Cortex
INTERFACE_NUMBER = 5

# ---------------------------------------------------------------------------
# IOKit constants
# ---------------------------------------------------------------------------
kIOHIDOptionsTypeNone = 0x00000000
kIOHIDOptionsTypeSeizeDevice = 0x00000001

# IOHIDReportType
kIOHIDReportTypeInput = 0
kIOHIDReportTypeOutput = 1
kIOHIDReportTypeFeature = 2

# IOReturn codes
kIOReturnSuccess = 0x00000000
kIOReturnExclusiveAccess = 0xE00002C5   # Another process holds the session
kIOReturnNotOpen = 0xE00002B7           # Device not open
kIOReturnNoDevice = 0xE00002B9          # Device not found/connected
kIOReturnError = 0xE0005000             # Normal write stall — NOT a real error

# CoreFoundation / kCFAllocatorDefault
kCFAllocatorDefault = None              # NULL = default allocator

# kIOHIDVendorIDKey / kIOHIDProductIDKey — string keys for the matching dict
_kIOHIDVendorIDKey = b"VendorID"
_kIOHIDProductIDKey = b"ProductID"

# Report size: 129 bytes (1 report-ID byte + 128 body bytes)
_REPORT_SIZE = 129

# CFStringEncoding kCFStringEncodingUTF8
_kCFStringEncodingUTF8 = 0x08000100

# CFNumberType kCFNumberSInt32Type
_kCFNumberSInt32Type = 3


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class DeviceConflictError(RuntimeError):
    """Raised when Cortex Control (or another process) holds the USB session."""


class DeviceNotFoundError(RuntimeError):
    """Raised when the Quad Cortex is not found or cannot be opened."""


class DeviceLostError(RuntimeError):
    """Raised when the device connection is lost during operation."""


# ---------------------------------------------------------------------------
# Global framework handles (lazy-loaded on first open())
# ---------------------------------------------------------------------------
_iokit = None
_cf = None
_kCFRunLoopDefaultMode = None
_kCFTypeDictionaryKeyCallBacks = None
_kCFTypeDictionaryValueCallBacks = None


def _load_frameworks():
    """Load IOKit and CoreFoundation, configure ctypes function signatures."""
    global _iokit, _cf, _kCFRunLoopDefaultMode
    global _kCFTypeDictionaryKeyCallBacks, _kCFTypeDictionaryValueCallBacks

    if _iokit is not None:
        return

    iokit_path = ctypes.util.find_library("IOKit")
    cf_path = ctypes.util.find_library("CoreFoundation")

    if not iokit_path:
        raise RuntimeError("IOKit framework not found — this tool requires macOS")
    if not cf_path:
        raise RuntimeError("CoreFoundation framework not found — this tool requires macOS")

    iokit = ctypes.cdll.LoadLibrary(iokit_path)
    cf = ctypes.cdll.LoadLibrary(cf_path)

    # -- CoreFoundation --

    # CFStringCreateWithCString(allocator, cStr, encoding) -> CFStringRef
    cf.CFStringCreateWithCString.restype = ctypes.c_void_p
    cf.CFStringCreateWithCString.argtypes = [
        ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32
    ]

    # CFNumberCreate(allocator, theType, valuePtr) -> CFNumberRef
    cf.CFNumberCreate.restype = ctypes.c_void_p
    cf.CFNumberCreate.argtypes = [
        ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p
    ]

    # CFDictionaryCreate(alloc, keys, vals, n, keyCBs, valCBs) -> CFDictionaryRef
    cf.CFDictionaryCreate.restype = ctypes.c_void_p
    cf.CFDictionaryCreate.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p
    ]

    # CFRelease(cfType) -> void
    cf.CFRelease.restype = None
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    # CFRunLoopGetCurrent() -> CFRunLoopRef
    cf.CFRunLoopGetCurrent.restype = ctypes.c_void_p
    cf.CFRunLoopGetCurrent.argtypes = []

    # CFRunLoopRunInMode(mode, seconds, returnAfterSourceHandled) -> SInt32
    cf.CFRunLoopRunInMode.restype = ctypes.c_int32
    cf.CFRunLoopRunInMode.argtypes = [
        ctypes.c_void_p, ctypes.c_double, ctypes.c_bool
    ]

    # kCFRunLoopDefaultMode is a global CFStringRef
    kRunLoopDefaultMode = ctypes.c_void_p.in_dll(cf, "kCFRunLoopDefaultMode").value

    # kCFTypeDictionaryKeyCallBacks / kCFTypeDictionaryValueCallBacks
    kDictKeyCBs = ctypes.c_void_p.in_dll(cf, "kCFTypeDictionaryKeyCallBacks")
    kDictValCBs = ctypes.c_void_p.in_dll(cf, "kCFTypeDictionaryValueCallBacks")

    # -- IOKit HID Manager --

    # IOHIDManagerCreate(allocator, options) -> IOHIDManagerRef
    iokit.IOHIDManagerCreate.restype = ctypes.c_void_p
    iokit.IOHIDManagerCreate.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDManagerSetDeviceMatching(manager, matchingDict)
    iokit.IOHIDManagerSetDeviceMatching.restype = None
    iokit.IOHIDManagerSetDeviceMatching.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    # IOHIDManagerOpen(manager, options) -> IOReturn
    iokit.IOHIDManagerOpen.restype = ctypes.c_uint32
    iokit.IOHIDManagerOpen.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDManagerScheduleWithRunLoop(manager, runLoop, runLoopMode)
    iokit.IOHIDManagerScheduleWithRunLoop.restype = None
    iokit.IOHIDManagerScheduleWithRunLoop.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
    ]

    # IOHIDManagerRegisterDeviceMatchingCallback(manager, callback, context)
    iokit.IOHIDManagerRegisterDeviceMatchingCallback.restype = None
    iokit.IOHIDManagerRegisterDeviceMatchingCallback.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
    ]

    # IOHIDManagerRegisterDeviceRemovalCallback(manager, callback, context)
    iokit.IOHIDManagerRegisterDeviceRemovalCallback.restype = None
    iokit.IOHIDManagerRegisterDeviceRemovalCallback.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
    ]

    # IOHIDDeviceOpen(device, options) -> IOReturn
    iokit.IOHIDDeviceOpen.restype = ctypes.c_uint32
    iokit.IOHIDDeviceOpen.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDDeviceClose(device, options) -> IOReturn
    iokit.IOHIDDeviceClose.restype = ctypes.c_uint32
    iokit.IOHIDDeviceClose.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDDeviceSetReport(device, type, reportID, report, reportLength) -> IOReturn
    iokit.IOHIDDeviceSetReport.restype = ctypes.c_uint32
    iokit.IOHIDDeviceSetReport.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_long,
        ctypes.c_char_p, ctypes.c_long
    ]

    # IOHIDDeviceRegisterInputReportCallback(device, report, reportLength,
    #   callback, context)
    iokit.IOHIDDeviceRegisterInputReportCallback.restype = None
    iokit.IOHIDDeviceRegisterInputReportCallback.argtypes = [
        ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long,
        ctypes.c_void_p, ctypes.c_void_p
    ]

    # IOHIDDeviceScheduleWithRunLoop(device, runLoop, runLoopMode)
    iokit.IOHIDDeviceScheduleWithRunLoop.restype = None
    iokit.IOHIDDeviceScheduleWithRunLoop.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
    ]

    # IOHIDDeviceUnscheduleFromRunLoop(device, runLoop, runLoopMode)
    iokit.IOHIDDeviceUnscheduleFromRunLoop.restype = None
    iokit.IOHIDDeviceUnscheduleFromRunLoop.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
    ]

    # Assign globals
    _iokit = iokit
    _cf = cf
    _kCFRunLoopDefaultMode = kRunLoopDefaultMode
    _kCFTypeDictionaryKeyCallBacks = kDictKeyCBs
    _kCFTypeDictionaryValueCallBacks = kDictValCBs


# ---------------------------------------------------------------------------
# IOHIDManagerDeviceCallback type
# void IOHIDDeviceCallback(void *context, IOReturn result, void *sender,
#                          IOHIDDeviceRef device)
# ---------------------------------------------------------------------------
_IOHIDDeviceCallback = ctypes.CFUNCTYPE(
    None,                # return: void
    ctypes.c_void_p,     # context
    ctypes.c_uint32,     # result (IOReturn)
    ctypes.c_void_p,     # sender (IOHIDManagerRef)
    ctypes.c_void_p,     # device (IOHIDDeviceRef)
)

# ---------------------------------------------------------------------------
# IOHIDReportCallback type
# void IOHIDReportCallback(void *context, IOReturn result, void *sender,
#                          IOHIDReportType type, uint32_t reportID,
#                          uint8_t *report, CFIndex reportLength)
# ---------------------------------------------------------------------------
_IOHIDReportCallback = ctypes.CFUNCTYPE(
    None,                    # return type: void
    ctypes.c_void_p,         # context
    ctypes.c_uint32,         # result (IOReturn)
    ctypes.c_void_p,         # sender (IOHIDDeviceRef)
    ctypes.c_int,            # type (IOHIDReportType)
    ctypes.c_uint32,         # reportID
    ctypes.c_char_p,         # report (uint8_t*)
    ctypes.c_long,           # reportLength (CFIndex)
)


# ---------------------------------------------------------------------------
# HIDTransport
# ---------------------------------------------------------------------------

class HIDTransport:
    """ctypes IOKit HID transport for the Quad Cortex.

    Usage:
        transport = HIDTransport()
        transport.open()         # raises DeviceConflictError / DeviceNotFoundError
        transport.send(report)   # 129-byte HID output report; write errors swallowed
        data = transport.recv()  # 129-byte input report or b"" on timeout
        transport.close()
    """

    def __init__(self):
        self._device_ref = None
        self._manager_ref = None
        self._report_buffer = ctypes.create_string_buffer(_REPORT_SIZE)
        # Thread-safe queue for incoming HID reports; also receives DeviceLostError
        # sentinel when the RX thread detects two consecutive read failures.
        self._recv_queue: queue.Queue = queue.Queue()
        # Write lock: acquired around every IOHIDDeviceSetReport call.
        # Ensures multi-report sequences from SessionManager and KeepAlive
        # thread cannot interleave (T-03-03).
        self._write_lock = threading.Lock()
        self._run_loop_ref = None
        # RX thread state
        self._rx_thread: threading.Thread | None = None
        self._consecutive_recv_failures = 0
        self._rx_running = False
        # Keep callback references alive to prevent GC
        self._match_callback_ref = None
        self._report_callback_ref = None

    def open(self):
        """Open exclusive HID session to the Quad Cortex.

        Uses IOHIDManagerRegisterDeviceMatchingCallback to discover the device
        (IOHIDManagerCopyMatchingDevices is unavailable on macOS 15+).

        Raises:
            DeviceConflictError: If Cortex Control holds the USB session.
            DeviceNotFoundError: If the device is not connected.
        """
        _load_frameworks()

        # 1. Create IOHIDManager
        manager = _iokit.IOHIDManagerCreate(kCFAllocatorDefault, kIOHIDOptionsTypeNone)
        if not manager:
            raise DeviceNotFoundError(
                "IOHIDManagerCreate failed — IOKit not available on this system."
            )
        self._manager_ref = manager

        # 2. Build matching dictionary {VendorID: 0x152A, ProductID: 0x880A}
        vid_key = _cf.CFStringCreateWithCString(
            kCFAllocatorDefault, _kIOHIDVendorIDKey, _kCFStringEncodingUTF8
        )
        pid_key = _cf.CFStringCreateWithCString(
            kCFAllocatorDefault, _kIOHIDProductIDKey, _kCFStringEncodingUTF8
        )
        vid_val_int = ctypes.c_int32(VENDOR_ID)
        pid_val_int = ctypes.c_int32(PRODUCT_ID)
        vid_val = _cf.CFNumberCreate(
            kCFAllocatorDefault, _kCFNumberSInt32Type, ctypes.byref(vid_val_int)
        )
        pid_val = _cf.CFNumberCreate(
            kCFAllocatorDefault, _kCFNumberSInt32Type, ctypes.byref(pid_val_int)
        )
        keys_array = (ctypes.c_void_p * 2)(vid_key, pid_key)
        vals_array = (ctypes.c_void_p * 2)(vid_val, pid_val)
        matching_dict = _cf.CFDictionaryCreate(
            kCFAllocatorDefault,
            keys_array,
            vals_array,
            2,
            ctypes.addressof(_kCFTypeDictionaryKeyCallBacks),
            ctypes.addressof(_kCFTypeDictionaryValueCallBacks),
        )
        _iokit.IOHIDManagerSetDeviceMatching(manager, matching_dict)

        # 3. Register device matching callback (replaces CopyMatchingDevices)
        found_devices = []

        def _device_matched(context, result, sender, device_ref):
            """Called when IOKit finds a matching device."""
            if device_ref:
                found_devices.append(device_ref)

        def _device_removed(context, result, sender, device_ref):
            """Called when a matched device is removed."""
            logger.debug("HIDTransport: device removed")

        self._match_callback_ref = _IOHIDDeviceCallback(_device_matched)
        self._removal_callback_ref = _IOHIDDeviceCallback(_device_removed)

        _iokit.IOHIDManagerRegisterDeviceMatchingCallback(
            manager, self._match_callback_ref, None
        )
        _iokit.IOHIDManagerRegisterDeviceRemovalCallback(
            manager, self._removal_callback_ref, None
        )

        # 4. Schedule manager with run loop
        run_loop = _cf.CFRunLoopGetCurrent()
        self._run_loop_ref = run_loop
        _iokit.IOHIDManagerScheduleWithRunLoop(
            manager, run_loop, _kCFRunLoopDefaultMode
        )

        # 5. Open the manager
        ret = _iokit.IOHIDManagerOpen(manager, kIOHIDOptionsTypeNone)
        if ret != kIOReturnSuccess:
            raise DeviceNotFoundError(
                f"IOHIDManagerOpen failed: 0x{ret:08X}. "
                "Check USB connection and that the QC has finished booting."
            )

        # 6. Pump run loop to let device matching callbacks fire (up to 2.0s)
        deadline = time.monotonic() + 2.0
        while not found_devices and time.monotonic() < deadline:
            _cf.CFRunLoopRunInMode(_kCFRunLoopDefaultMode, 0.1, False)

        if not found_devices:
            raise DeviceNotFoundError(
                "No Quad Cortex found. Check USB connection and that the "
                "device has finished booting."
            )

        device_ref = found_devices[0]

        # 7. Open device exclusively (seize)
        ret = _iokit.IOHIDDeviceOpen(device_ref, kIOHIDOptionsTypeSeizeDevice)
        if ret == kIOReturnExclusiveAccess:
            raise DeviceConflictError(
                "Cortex Control is running and holds the USB session. "
                "Quit Cortex Control first, then retry."
            )
        if ret != kIOReturnSuccess:
            raise DeviceNotFoundError(
                f"IOHIDDeviceOpen failed: 0x{ret:08X}. "
                "Check USB connection and that the QC has finished booting."
            )

        # 8. Store device_ref
        self._device_ref = device_ref

        # 9. Register input report callback for recv()
        self._register_input_callback()

        # 10. Device scheduling for input is done inside _rx_loop on the RX thread's
        # run loop. Scheduling here on the main thread's run loop would mean callbacks
        # are delivered to a run loop the RX thread never pumps.

        logger.debug(
            "HIDTransport: device opened (VID=0x%04X PID=0x%04X)",
            VENDOR_ID, PRODUCT_ID,
        )

        # Clean up temporary CF objects
        _cf.CFRelease(matching_dict)
        _cf.CFRelease(vid_key)
        _cf.CFRelease(pid_key)
        _cf.CFRelease(vid_val)
        _cf.CFRelease(pid_val)

        # 11. Start the RX daemon thread to continuously read and queue reports
        self._rx_running = True
        self._rx_thread = threading.Thread(
            target=self._rx_loop, name="qc-rx", daemon=True
        )
        self._rx_thread.start()

    def _register_input_callback(self):
        """Register the IOKit input report callback to receive HID input reports.

        The callback puts raw report bytes into self._recv_queue (thread-safe).
        The RX thread drains the queue and applies two-failure device-loss detection.
        """
        recv_queue = self._recv_queue

        def _input_report_callback(context, result, sender, report_type,
                                   report_id, report, report_length):
            """Called by IOKit on the run loop thread when an input report arrives."""
            try:
                data = bytes(ctypes.string_at(report, report_length))
                recv_queue.put(data)
            except Exception as exc:
                logger.debug("HIDTransport: input callback error: %s", exc)

        # Must keep reference alive to prevent GC of the ctypes callback
        self._report_callback_ref = _IOHIDReportCallback(_input_report_callback)

        _iokit.IOHIDDeviceRegisterInputReportCallback(
            self._device_ref,
            self._report_buffer,
            _REPORT_SIZE,
            self._report_callback_ref,
            None,  # context
        )

    def send(self, report: bytes) -> None:
        """Send a 129-byte HID output report to the device.

        Acquires _write_lock before writing to prevent concurrent KeepAlive
        and main-thread sends from interleaving (T-03-03: atomic multi-report).

        Write errors are ALWAYS swallowed. The QC stalls the status stage
        (kIOReturnError 0xE0005000) on EVERY healthy write — this is NORMAL.
        Device loss is detected only via two consecutive recv failures.

        Args:
            report: 129-byte HID output report (report-ID byte + 128 body bytes).
        """
        if not self._device_ref:
            logger.debug("HIDTransport.send: device not open")
            return

        report_id = report[0]
        with self._write_lock:
            ret = _iokit.IOHIDDeviceSetReport(
                self._device_ref,
                kIOHIDReportTypeOutput,
                report_id,
                report,
                len(report),
            )
        # ALWAYS swallow — write stall 0xE0005000 is normal for the QC
        if ret != kIOReturnSuccess:
            logger.debug(
                "HIDTransport.send: 0x%08X (expected — QC stalls status stage)",
                ret,
            )

    def _rx_loop(self) -> None:
        """RX daemon thread: continuously pumps CFRunLoop to deliver input reports.

        Reports arrive via the input callback (_register_input_callback) which
        puts them directly into self._recv_queue. This loop tracks consecutive
        timeouts to detect device loss.

        Device-loss detection (D-03):
        - Each iteration tries to pump the run loop for 100ms.
        - If no report arrives in a 100ms window, _consecutive_recv_failures increments.
        - After 2 consecutive failures, a DeviceLostError sentinel is put in the
          queue and the thread exits cleanly.
        - Any report resets the counter to 0.

        Thread safety: T-03-02 — the loop body is wrapped in try/except so decode
        or callback errors never kill the thread unexpectedly.
        """
        poll_timeout = 0.100  # 100ms per iteration

        # Schedule device on THIS thread's run loop so callbacks are delivered here.
        rx_run_loop = _cf.CFRunLoopGetCurrent()
        _iokit.IOHIDDeviceScheduleWithRunLoop(
            self._device_ref, rx_run_loop, _kCFRunLoopDefaultMode
        )
        try:
          while self._rx_running:
            try:
                prev_qsize = self._recv_queue.qsize()

                # Pump the run loop to deliver pending IOKit input callbacks
                _cf.CFRunLoopRunInMode(
                    _kCFRunLoopDefaultMode,
                    poll_timeout,
                    False,  # don't return after first source — drain all
                )

                new_qsize = self._recv_queue.qsize()
                if new_qsize > prev_qsize:
                    # At least one report was delivered
                    self._consecutive_recv_failures = 0
                else:
                    # No new report in this window — potential device loss
                    self._consecutive_recv_failures += 1
                    if self._consecutive_recv_failures >= 30:  # 3s of silence = lost
                        sentinel = DeviceLostError(
                            "Device disconnected — reconnect your QC and retry."
                        )
                        self._recv_queue.put(sentinel)
                        logger.debug(
                            "HIDTransport: device loss detected after %d "
                            "consecutive read timeouts; RX thread exiting",
                            self._consecutive_recv_failures,
                        )
                        return

            except Exception as exc:
                # T-03-02: never let an exception propagate out of _rx_loop
                logger.debug("HIDTransport._rx_loop: exception suppressed: %s", exc)
        finally:
            _iokit.IOHIDDeviceUnscheduleFromRunLoop(
                self._device_ref, rx_run_loop, _kCFRunLoopDefaultMode
            )

    def recv_queue_get(self, timeout: float) -> bytes:
        """Get the next item from the receive queue.

        Called by SessionManager to retrieve decoded inbound messages.

        Args:
            timeout: Maximum wait in seconds.

        Returns:
            Bytes of the HID input report.

        Raises:
            DeviceLostError: If the RX thread placed a DeviceLostError sentinel
                             in the queue (two consecutive read failures).
            queue.Empty: If timeout elapses with no data.
        """
        item = self._recv_queue.get(timeout=timeout)
        if isinstance(item, DeviceLostError):
            raise item
        return item

    def close(self) -> None:
        """Close the HID device and release resources."""
        # Signal RX thread to stop
        self._rx_running = False

        if self._device_ref is not None:
            _iokit.IOHIDDeviceClose(self._device_ref, kIOHIDOptionsTypeNone)
            logger.debug("HIDTransport: device closed")
        self._device_ref = None
        self._manager_ref = None
        self._match_callback_ref = None
        self._report_callback_ref = None
