"""HID transport layer using ctypes IOKit (macOS only, zero external deps).

Implements HIDTransport: open/close/send/recv over the IOKit HID Manager API.

Critical behavior:
  - Write errors (IOKit 0xE0005000 / kIOReturnError) are ALWAYS SWALLOWED.
    Every healthy write to the QC stalls the status stage — this is NORMAL.
    Device loss is detected ONLY when a READ fails twice.
  - Exclusive session: kIOHIDOptionsTypeSeizeDevice — Cortex Control must be quit.
  - On kIOReturnExclusiveAccess: raise DeviceConflictError (friendly message).
  - On device not found / open failure: raise DeviceNotFoundError.

Source: derived from pyquadcortex/pyquadcortex/protocol/session.py and
        pyu2f/darwin_hid.py patterns. ctypes signatures verified against
        IOKit framework headers.
"""

import ctypes
import ctypes.util
import logging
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
kIOHIDReportTypeOutput = 1

# IOReturn codes
kIOReturnSuccess = 0x00000000
kIOReturnExclusiveAccess = 0xE00002C5   # Another process holds the session
kIOReturnNotOpen = 0xE00002B7           # Device not open
kIOReturnNoDevice = 0xE00002B9          # Device not found/connected
kIOReturnError = 0xE0005000             # Normal write stall — NOT a real error

# CoreFoundation / kCFAllocatorDefault
kCFAllocatorDefault = None              # NULL = default allocator
kCFRunLoopDefaultMode = None            # filled in after CF loaded

# kIOHIDVendorIDKey / kIOHIDProductIDKey — string keys for the matching dict
_kIOHIDVendorIDKey = b"VendorID"
_kIOHIDProductIDKey = b"ProductID"

# IOHID report type
kIOHIDReportTypeInput = 0
kIOHIDReportTypeOutput = 1
kIOHIDReportTypeFeature = 2

# Report size: 129 bytes (1 report-ID byte + 128 body bytes)
_REPORT_SIZE = 129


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
# Load IOKit and CoreFoundation frameworks
# ---------------------------------------------------------------------------

def _load_iokit():
    """Load IOKit and CoreFoundation, set up ctypes function signatures."""
    iokit_path = ctypes.util.find_library("IOKit")
    cf_path = ctypes.util.find_library("CoreFoundation")

    if not iokit_path:
        raise RuntimeError("IOKit framework not found — this tool requires macOS")
    if not cf_path:
        raise RuntimeError("CoreFoundation framework not found — this tool requires macOS")

    iokit = ctypes.cdll.LoadLibrary(iokit_path)
    cf = ctypes.cdll.LoadLibrary(cf_path)

    # -- CoreFoundation types --
    # CFStringRef, CFDictionaryRef, CFSetRef are all c_void_p
    # CFNumberRef is c_void_p
    # CFRunLoopRef is c_void_p

    # CFStringCreateWithCString(allocator, cStr, encoding) -> CFStringRef
    cf.CFStringCreateWithCString.restype = ctypes.c_void_p
    cf.CFStringCreateWithCString.argtypes = [
        ctypes.c_void_p,  # allocator (NULL = default)
        ctypes.c_char_p,  # C string
        ctypes.c_uint32,  # encoding (kCFStringEncodingUTF8 = 0x08000100)
    ]

    # CFNumberCreate(allocator, theType, valuePtr) -> CFNumberRef
    cf.CFNumberCreate.restype = ctypes.c_void_p
    cf.CFNumberCreate.argtypes = [
        ctypes.c_void_p,  # allocator
        ctypes.c_long,    # CFNumberType (kCFNumberSInt32Type = 3)
        ctypes.c_void_p,  # pointer to value
    ]

    # CFDictionaryCreate(allocator, keys, values, numValues, keyCallbacks,
    #                    valueCallbacks) -> CFDictionaryRef
    cf.CFDictionaryCreate.restype = ctypes.c_void_p
    cf.CFDictionaryCreate.argtypes = [
        ctypes.c_void_p,   # allocator
        ctypes.c_void_p,   # keys (array of c_void_p)
        ctypes.c_void_p,   # values (array of c_void_p)
        ctypes.c_long,     # numValues
        ctypes.c_void_p,   # keyCallBacks (kCFTypeDictionaryKeyCallBacks)
        ctypes.c_void_p,   # valueCallBacks (kCFTypeDictionaryValueCallBacks)
    ]

    # CFSetGetCount(set) -> CFIndex
    cf.CFSetGetCount.restype = ctypes.c_long
    cf.CFSetGetCount.argtypes = [ctypes.c_void_p]

    # CFSetGetValues(set, values)
    cf.CFSetGetValues.restype = None
    cf.CFSetGetValues.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    # CFRelease(cf) -> void
    cf.CFRelease.restype = None
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    # CFRunLoopGetCurrent() -> CFRunLoopRef
    cf.CFRunLoopGetCurrent.restype = ctypes.c_void_p
    cf.CFRunLoopGetCurrent.argtypes = []

    # CFRunLoopRunInMode(mode, seconds, returnAfterSourceHandled) -> SInt32
    cf.CFRunLoopRunInMode.restype = ctypes.c_int32
    cf.CFRunLoopRunInMode.argtypes = [
        ctypes.c_void_p,   # mode (CFStringRef)
        ctypes.c_double,   # seconds
        ctypes.c_bool,     # returnAfterSourceHandled
    ]

    # kCFRunLoopDefaultMode is a global CFStringRef in CoreFoundation
    # Access it via ctypes as a c_void_p
    kCFRunLoopDefaultMode = ctypes.c_void_p.in_dll(cf, "kCFRunLoopDefaultMode").value

    # kCFTypeDictionaryKeyCallBacks and kCFTypeDictionaryValueCallBacks
    kCFTypeDictionaryKeyCallBacks = ctypes.c_void_p.in_dll(
        cf, "kCFTypeDictionaryKeyCallBacks"
    )
    kCFTypeDictionaryValueCallBacks = ctypes.c_void_p.in_dll(
        cf, "kCFTypeDictionaryValueCallBacks"
    )

    # -- IOKit HID functions --
    # IOHIDManagerCreate(allocator, options) -> IOHIDManagerRef
    iokit.IOHIDManagerCreate.restype = ctypes.c_void_p
    iokit.IOHIDManagerCreate.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDManagerSetDeviceMatching(manager, matchingDict)
    iokit.IOHIDManagerSetDeviceMatching.restype = None
    iokit.IOHIDManagerSetDeviceMatching.argtypes = [
        ctypes.c_void_p,  # manager
        ctypes.c_void_p,  # matchingDict (CFDictionaryRef)
    ]

    # IOHIDManagerOpen(manager, options) -> IOReturn
    iokit.IOHIDManagerOpen.restype = ctypes.c_uint32
    iokit.IOHIDManagerOpen.argtypes = [ctypes.c_void_p, ctypes.c_uint32]

    # IOHIDManagerCopyMatchingDevices(manager) -> CFSetRef
    iokit.IOHIDManagerCopyMatchingDevices.restype = ctypes.c_void_p
    iokit.IOHIDManagerCopyMatchingDevices.argtypes = [ctypes.c_void_p]

    # IOHIDManagerScheduleWithRunLoop(manager, runLoop, runLoopMode)
    iokit.IOHIDManagerScheduleWithRunLoop.restype = None
    iokit.IOHIDManagerScheduleWithRunLoop.argtypes = [
        ctypes.c_void_p,  # manager
        ctypes.c_void_p,  # runLoop
        ctypes.c_void_p,  # runLoopMode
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
        ctypes.c_void_p,   # device
        ctypes.c_int,      # reportType (kIOHIDReportTypeOutput = 1)
        ctypes.c_long,     # reportID
        ctypes.c_char_p,   # report bytes
        ctypes.c_long,     # reportLength
    ]

    # IOHIDDeviceGetReport(device, type, reportID, report, pReportLength) -> IOReturn
    iokit.IOHIDDeviceGetReport.restype = ctypes.c_uint32
    iokit.IOHIDDeviceGetReport.argtypes = [
        ctypes.c_void_p,   # device
        ctypes.c_int,      # reportType
        ctypes.c_long,     # reportID
        ctypes.c_char_p,   # report buffer
        ctypes.POINTER(ctypes.c_long),  # pReportLength (in/out)
    ]

    # IOHIDDeviceRegisterInputReportCallback(device, report, reportLength,
    #   callback, context)
    iokit.IOHIDDeviceRegisterInputReportCallback.restype = None
    iokit.IOHIDDeviceRegisterInputReportCallback.argtypes = [
        ctypes.c_void_p,   # device
        ctypes.c_char_p,   # report buffer (pre-allocated)
        ctypes.c_long,     # reportLength
        ctypes.c_void_p,   # callback (IOHIDReportCallback)
        ctypes.c_void_p,   # context (passed to callback)
    ]

    # IOHIDDeviceScheduleWithRunLoop(device, runLoop, runLoopMode)
    iokit.IOHIDDeviceScheduleWithRunLoop.restype = None
    iokit.IOHIDDeviceScheduleWithRunLoop.argtypes = [
        ctypes.c_void_p,   # device
        ctypes.c_void_p,   # runLoop
        ctypes.c_void_p,   # runLoopMode
    ]

    return iokit, cf, kCFRunLoopDefaultMode, kCFTypeDictionaryKeyCallBacks, kCFTypeDictionaryValueCallBacks


# Lazy-load globals — set on first HIDTransport.open()
_iokit = None
_cf = None
_kCFRunLoopDefaultMode = None
_kCFTypeDictionaryKeyCallBacks = None
_kCFTypeDictionaryValueCallBacks = None


def _ensure_loaded():
    global _iokit, _cf, _kCFRunLoopDefaultMode
    global _kCFTypeDictionaryKeyCallBacks, _kCFTypeDictionaryValueCallBacks
    if _iokit is None:
        (
            _iokit,
            _cf,
            _kCFRunLoopDefaultMode,
            _kCFTypeDictionaryKeyCallBacks,
            _kCFTypeDictionaryValueCallBacks,
        ) = _load_iokit()


# ---------------------------------------------------------------------------
# IOHIDReportCallback type
# ---------------------------------------------------------------------------
# void IOHIDReportCallback(void *context, IOReturn result, void *sender,
#                          IOHIDReportType type, uint32_t reportID,
#                          uint8_t *report, CFIndex reportLength)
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
        self._recv_queue = []
        self._recv_lock = threading.Lock()
        self._run_loop_ref = None
        self._callback_ref = None  # keep alive: prevent GC of cfunctype

    def open(self):
        """Open exclusive HID session to the Quad Cortex.

        Raises:
            DeviceConflictError: If Cortex Control (or another process) holds
                                 the USB session. kIOReturnExclusiveAccess.
            DeviceNotFoundError: If the device is not connected or cannot be opened.
        """
        _ensure_loaded()

        # 1. Create IOHIDManager
        manager = _iokit.IOHIDManagerCreate(kCFAllocatorDefault, kIOHIDOptionsTypeNone)
        if not manager:
            raise DeviceNotFoundError(
                "IOHIDManagerCreate failed — IOKit not available on this system."
            )
        self._manager_ref = manager

        # 2. Build matching dictionary {VendorID: 0x152A, ProductID: 0x880A}
        kCFStringEncodingUTF8 = 0x08000100
        kCFNumberSInt32Type = 3

        vid_key = _cf.CFStringCreateWithCString(
            kCFAllocatorDefault, _kIOHIDVendorIDKey, kCFStringEncodingUTF8
        )
        pid_key = _cf.CFStringCreateWithCString(
            kCFAllocatorDefault, _kIOHIDProductIDKey, kCFStringEncodingUTF8
        )

        vid_val_int = ctypes.c_int32(VENDOR_ID)
        pid_val_int = ctypes.c_int32(PRODUCT_ID)
        vid_val = _cf.CFNumberCreate(
            kCFAllocatorDefault, kCFNumberSInt32Type, ctypes.byref(vid_val_int)
        )
        pid_val = _cf.CFNumberCreate(
            kCFAllocatorDefault, kCFNumberSInt32Type, ctypes.byref(pid_val_int)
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

        # 3. Set device matching and schedule manager on current run loop
        _iokit.IOHIDManagerSetDeviceMatching(manager, matching_dict)

        # Schedule manager with run loop so device enumeration works
        run_loop = _cf.CFRunLoopGetCurrent()
        self._run_loop_ref = run_loop
        _iokit.IOHIDManagerScheduleWithRunLoop(
            manager, run_loop, _kCFRunLoopDefaultMode
        )

        # 4. Open the manager
        ret = _iokit.IOHIDManagerOpen(manager, kIOHIDOptionsTypeNone)
        if ret != kIOReturnSuccess:
            raise DeviceNotFoundError(
                f"IOHIDManagerOpen failed: 0x{ret:08X}. "
                "Check USB connection and that the QC has finished booting."
            )

        # Pump the run loop briefly to allow device enumeration
        _cf.CFRunLoopRunInMode(_kCFRunLoopDefaultMode, 0.1, False)

        # 5. Copy matching devices
        device_set = _iokit.IOHIDManagerCopyMatchingDevices(manager)
        if not device_set:
            raise DeviceNotFoundError(
                "No Quad Cortex found. Check USB connection and that the "
                "device has finished booting."
            )

        count = _cf.CFSetGetCount(device_set)
        if count == 0:
            _cf.CFRelease(device_set)
            raise DeviceNotFoundError(
                "No Quad Cortex found. Check USB connection and that the "
                "device has finished booting."
            )

        # 6. Get first device from set
        devices_array = (ctypes.c_void_p * count)()
        _cf.CFSetGetValues(device_set, devices_array)
        device_ref = devices_array[0]
        _cf.CFRelease(device_set)

        if not device_ref:
            raise DeviceNotFoundError(
                "No Quad Cortex found. Check USB connection and that the "
                "device has finished booting."
            )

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

        # Register input report callback for recv()
        self._register_input_callback()

        # Schedule device with run loop for async input
        _iokit.IOHIDDeviceScheduleWithRunLoop(
            device_ref, run_loop, _kCFRunLoopDefaultMode
        )

        logger.debug("HIDTransport: device opened successfully (0x%X/0x%X)", VENDOR_ID, PRODUCT_ID)

        # Clean up CF objects (manager and dict are retained by IOKit internally)
        _cf.CFRelease(matching_dict)
        _cf.CFRelease(vid_key)
        _cf.CFRelease(pid_key)
        _cf.CFRelease(vid_val)
        _cf.CFRelease(pid_val)

    def _register_input_callback(self):
        """Register the IOKit input report callback to receive HID reports."""
        recv_queue = self._recv_queue
        recv_lock = self._recv_lock
        report_buffer = self._report_buffer

        def _input_report_callback(context, result, sender, report_type,
                                   report_id, report, report_length):
            """Called by IOKit when an input report arrives."""
            try:
                data = bytes(ctypes.string_at(report, report_length))
                with recv_lock:
                    recv_queue.append(data)
            except Exception as exc:
                logger.debug("HIDTransport: input callback error: %s", exc)

        # Keep a reference to prevent GC
        self._callback_ref = _IOHIDReportCallback(_input_report_callback)

        _iokit.IOHIDDeviceRegisterInputReportCallback(
            self._device_ref,
            self._report_buffer,
            _REPORT_SIZE,
            self._callback_ref,
            None,  # context
        )

    def send(self, report: bytes) -> None:
        """Send a 129-byte HID output report to the device.

        Write errors are ALWAYS swallowed. Every healthy write to the QC
        stalls the status stage (kIOReturnError 0xE0005000) — this is NORMAL.
        Device loss is detected only via recv() failing.

        Args:
            report: 129-byte HID output report (report-ID byte + 128 body bytes).
        """
        if not self._device_ref:
            logger.debug("HIDTransport.send: device not open")
            return

        report_id = report[0]
        # IOHIDDeviceSetReport expects the report bytes INCLUDING the report-ID
        ret = _iokit.IOHIDDeviceSetReport(
            self._device_ref,
            kIOHIDReportTypeOutput,
            report_id,
            report,
            len(report),
        )
        # ALWAYS swallow the return value — write stalls (0xE0005000) are normal
        if ret != kIOReturnSuccess:
            logger.debug(
                "HIDTransport.send: IOHIDDeviceSetReport returned 0x%08X (expected — QC stalls status stage)",
                ret,
            )

    def recv(self, timeout_ms: int = 1000) -> bytes:
        """Receive one 129-byte HID input report from the device.

        Uses CFRunLoopRunInMode to pump the IOKit run loop until a report
        arrives or the timeout elapses.

        Args:
            timeout_ms: Maximum wait time in milliseconds.

        Returns:
            129-byte bytes object, or b"" if no report arrived within timeout.
        """
        if not self._device_ref:
            return b""

        timeout_s = timeout_ms / 1000.0
        deadline = time.monotonic() + timeout_s
        poll_interval = 0.010  # 10ms poll slices

        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            slice_s = min(poll_interval, remaining)
            if slice_s <= 0:
                break

            # Pump run loop to deliver pending callbacks
            _cf.CFRunLoopRunInMode(
                _kCFRunLoopDefaultMode, slice_s, True  # True = return after first source
            )

            with self._recv_lock:
                if self._recv_queue:
                    return self._recv_queue.pop(0)

        return b""

    def close(self) -> None:
        """Close the HID device and release resources."""
        if self._device_ref is not None:
            _iokit.IOHIDDeviceClose(self._device_ref, kIOHIDOptionsTypeNone)
            logger.debug("HIDTransport: device closed")
        self._device_ref = None
        self._manager_ref = None
        self._callback_ref = None
