"""Session manager for the Quad Cortex USB protocol.

SessionManager handles:
  - Device open (via HIDTransport)
  - Full 5-step handshake (Plan 04)
  - KeepAlive background thread at 200ms interval (PROT-02)
  - alive() probe: Version{READ} with 150ms timeout (D-04)
  - Reading the current preset via RecallPreset broadcast
  - Clean close: stop_event → join thread → transport.close

Plan 04 scope: full 5-step handshake including ModelRepo READ subscription.
  Without step 5 (ModelRepo READ) the device stays silent for most command types.
  Reference: RESEARCH.md Pattern 4 — "skipping ModelRepo = zero pushes from device"

KeepAlive thread contract (RESEARCH.md Pattern 3):
  - 200ms interval via threading.Event.wait(0.200) — interruptible (not time.sleep)
  - Fire-and-forget _send_message only — NEVER calls _recv_message
  - Broad try/except Exception: continue in loop — thread must never die on write errors
  - On DeviceLostError: return immediately
  - daemon=True thread

Security (T-02-01, T-04-02): Malformed protobuf from device is wrapped in
  try/except DecodeError — skipped, logged, never crashes.
Security (T-04-04): alive() catches all exceptions and returns False — it must
  never raise (probe contract).
Security (T-04-01): _keepalive_loop broad try/except prevents thread death.
Security (T-04-05): _keepalive_loop uses _send_message only — no correlated request.

Source references:
  - stokes-audio/pyquadcortex session.py connect() handshake sequence
  - RESEARCH.md Pattern 3: KeepAlive Thread
  - RESEARCH.md Pattern 4: Connect Handshake
  - RESEARCH.md Pattern 5: alive() Probe
"""

import logging
import queue
import threading
import time
import uuid

from google.protobuf.message import DecodeError

from qcai.framing import FrameCodec
from qcai.proto import ProductionAutomation_pb2 as pa
from qcai.transport import DeviceLostError, DeviceConflictError, DeviceNotFoundError, HIDTransport

logger = logging.getLogger(__name__)

# CortexMessageType values (from the generated enum)
_MSG_VERSION = pa.CortexMessageType.Version           # 10
_MSG_RESET_COMMS = pa.CortexMessageType.ResetCommsBuffers  # 52
_MSG_CONNECTION = pa.CortexMessageType.Connection     # 49
_MSG_RECALL_PRESET = pa.CortexMessageType.RecallPreset  # 15
_MSG_MODEL_REPO = pa.CortexMessageType.ModelRepo      # 51
_MSG_KEEPALIVE = pa.CortexMessageType.KeepAlive       # 32

# MessageAction values (NOTE: READ=3, UPDATE=1, CREATE=0 from actual generated enum)
_ACTION_READ = pa.MessageAction.READ      # 3
_ACTION_UPDATE = pa.MessageAction.UPDATE  # 1

# KEEPALIVE interval per RESEARCH.md Pattern 3 and CLAUDE.md
_KEEPALIVE_INTERVAL = 0.200  # 200ms

# Lookup dict for _recv_message: maps CortexMessageType → proto class
_MSG_CLASS_MAP = {
    pa.CortexMessageType.Version: pa.VersionMessage,
    pa.CortexMessageType.Connection: pa.ConnectionMessage,
    pa.CortexMessageType.ModelRepo: pa.ModelRepoMessage,
    pa.CortexMessageType.RecallPreset: pa.RecallPresetMessage,
    pa.CortexMessageType.KeepAlive: pa.KeepAliveMessage,
    pa.CortexMessageType.ResetCommsBuffers: pa.ResetCommsBuffersMessage,
}


class SessionManager:
    """Manages the Quad Cortex USB protocol session.

    Usage:
        session = SessionManager()
        session.connect()           # raises DeviceConflictError / DeviceNotFoundError
        preset = session.read_current_preset()  # returns Preset_pb2.BinaryPreset
        session.close()

    DeviceConflictError and DeviceNotFoundError propagate up to the CLI layer
    unchanged — do not catch here.

    Thread safety:
        connect() is called from the main thread.
        _keepalive_loop runs in a daemon thread.
        _send_message acquires transport._write_lock via transport.send().
        _recv_message is called only from the main thread (never from KeepAlive).
    """

    def __init__(self, transport=None):
        """Initialize SessionManager.

        Args:
            transport: Optional transport instance for testing. If None,
                       a real HIDTransport is created.
        """
        self._transport = transport if transport is not None else HIDTransport()
        self._stop_event = threading.Event()
        self._ka_thread: threading.Thread | None = None

    def connect(self) -> None:
        """Open device and run the full 5-step handshake.

        After handshake, starts the KeepAlive background thread.

        Raises:
            DeviceConflictError: Cortex Control holds the USB session.
            DeviceNotFoundError: Device not found or cannot be opened.
            TimeoutError: Handshake step timed out (device not responding).
            DeviceLostError: Device disconnected during handshake.
        """
        self._transport.open()
        self._handshake()

        # Start KeepAlive daemon thread after handshake completes
        self._stop_event.clear()
        self._ka_thread = threading.Thread(
            target=self._keepalive_loop, name="qc-keepalive", daemon=True
        )
        self._ka_thread.start()
        logger.debug("SessionManager: KeepAlive thread started")

    def _handshake(self) -> None:
        """Run the full 5-step handshake.

        Required sequence (RESEARCH.md Pattern 4):
          1. ResetCommsBuffers  — session hello with fresh session ID
          2. Version READ       — read device identity; wait for reply
          3. Version UPDATE     — announce Cortex Control version (fire-and-forget)
          4. Connection{connected=True}  — declare connected (fire-and-forget)
          5. ModelRepo READ     — subscribe to model repo; wait for reply
             (THIS IS THE STEP THAT TRIGGERS DEVICE STATE PUSH)
          + 2s settle time (device needs time before treating client as fully connected)

        Without step 5 (ModelRepo READ) the device stays silent for most command types.
        """
        logger.debug("SessionManager: starting 5-step handshake")

        # Step 1: ResetCommsBuffers — session hello with a fresh session ID
        session_id = uuid.uuid4().hex
        reset_msg = pa.ResetCommsBuffersMessage(session_id=session_id)
        self._send_message(_MSG_RESET_COMMS, reset_msg)
        logger.debug("SessionManager: step 1 — ResetCommsBuffers sent (session=%s)", session_id)

        # Step 2: Version READ — read device identity; wait for reply
        version_read = pa.VersionMessage(action=_ACTION_READ)
        self._send_message(_MSG_VERSION, version_read)
        logger.debug("SessionManager: step 2 — Version READ sent")

        try:
            _version_reply = self._recv_message(
                expected_type=_MSG_VERSION,
                timeout=15.0,
            )
            logger.debug(
                "SessionManager: step 2 — Version reply received: %s",
                getattr(_version_reply, "app_fw_version", "?"),
            )
        except TimeoutError:
            logger.warning("SessionManager: step 2 — Version READ timed out (device may be booting)")
            # Continue — device may still respond to subsequent steps

        # Step 3: Version UPDATE — announce Cortex Control version (fire-and-forget)
        version_update = pa.VersionMessage(
            action=_ACTION_UPDATE,
            cortex_control_version="4.0.1",
            cortex_control_version_valid=True,
        )
        self._send_message(_MSG_VERSION, version_update)
        logger.debug("SessionManager: step 3 — Version UPDATE sent")

        # Step 4: Connection{connected=True} — declare connected (fire-and-forget)
        connection_msg = pa.ConnectionMessage(connected=True)
        self._send_message(_MSG_CONNECTION, connection_msg)
        logger.debug("SessionManager: step 4 — Connection{connected=True} sent")

        # Step 5: ModelRepo READ — subscribe to model repo state
        # REQUIRED: without this step the device stays silent for most command types
        # (RESEARCH.md Pattern 4: "this is the step that triggers device state push")
        model_repo_read = pa.ModelRepoMessage(action=_ACTION_READ)
        self._send_message(_MSG_MODEL_REPO, model_repo_read)
        logger.debug("SessionManager: step 5 — ModelRepo READ sent")

        try:
            _model_repo_reply = self._recv_message(
                expected_type=_MSG_MODEL_REPO,
                timeout=15.0,
            )
            logger.debug("SessionManager: step 5 — ModelRepo reply received")
        except TimeoutError:
            logger.warning("SessionManager: step 5 — ModelRepo READ timed out")
            # Continue — settle time still needed

        # Post-handshake settle time (RESEARCH.md Pattern 4:
        # "2 seconds minimum before issuing commands")
        logger.debug("SessionManager: settling 2.0s post-handshake")
        time.sleep(2.0)
        logger.debug("SessionManager: handshake complete (5 steps)")

    def _send_message(self, msg_type: int, proto_msg) -> None:
        """Serialize proto_msg and send all resulting HID reports.

        Write errors from transport.send() are already swallowed in
        HIDTransport.send — no extra handling needed here.

        Args:
            msg_type: CortexMessageType integer (e.g. _MSG_VERSION = 10).
            proto_msg: Protobuf message instance with SerializeToString().
        """
        payload = proto_msg.SerializeToString()
        reports = FrameCodec.encode_message(msg_type, payload)
        for report in reports:
            self._transport.send(report)

    def _recv_message(self, expected_type: int, timeout: float = 15.0):
        """Accumulate HID reports until a matching message arrives.

        Uses transport.recv_queue_get() (Plan 03 hardened transport) rather
        than the old polling recv(). Reports are accumulated until FLAG_LAST
        is set, then decoded via FrameCodec. Non-matching message types are
        discarded and accumulation continues.

        Security (T-02-01, T-04-02): Malformed protobuf frames are caught by
        google.protobuf.message.DecodeError — skipped, not raised.
        Unknown message types not in _MSG_CLASS_MAP are skipped silently.

        Args:
            expected_type: CortexMessageType integer to wait for.
            timeout: Maximum wait in seconds.

        Returns:
            Parsed proto message instance of the appropriate class.

        Raises:
            TimeoutError: If no matching message arrives within timeout seconds.
            DeviceLostError: If the transport signals device disconnection.
        """
        deadline = time.monotonic() + timeout
        pending_reports: list[bytes] = []

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"Timed out waiting for message type {expected_type} after {timeout}s"
                )

            # Use short per-call timeout; loop until deadline
            per_call_timeout = min(0.5, remaining)

            try:
                report = self._transport.recv_queue_get(timeout=per_call_timeout)
            except queue.Empty:
                # No data yet — check deadline
                continue
            # DeviceLostError is NOT caught here — re-raised to caller (T-04-03 requirement:
            # DeviceLostError during handshake should propagate to connect() caller)

            pending_reports.append(report)

            # Check FLAG_LAST via decode_single_report
            parsed = FrameCodec.decode_single_report(report)
            if not parsed["is_last"]:
                continue

            # Full message received — decode it
            try:
                msg_type, payload = FrameCodec.decode_reports(pending_reports)
            except Exception as exc:
                logger.debug("SessionManager: frame decode error: %s", exc)
                pending_reports = []
                continue

            pending_reports = []

            if msg_type != expected_type:
                logger.debug(
                    "SessionManager: received msg_type=%d, expected=%d — skipping",
                    msg_type,
                    expected_type,
                )
                continue

            # Look up the proto class for this message type (T-04-02 mitigation)
            proto_class = _MSG_CLASS_MAP.get(msg_type)
            if proto_class is None:
                logger.debug(
                    "SessionManager: unknown msg_type=%d — skipping",
                    msg_type,
                )
                continue

            # Parse the protobuf payload
            msg = proto_class()
            try:
                msg.ParseFromString(payload)
            except DecodeError as exc:
                # T-02-01 / T-04-02: skip malformed protobuf from device; never crash
                logger.debug(
                    "SessionManager: DecodeError on msg_type=%d: %s — skipping",
                    msg_type,
                    exc,
                )
                continue

            return msg

    def alive(self, timeout: float = 0.150) -> bool:
        """Probe device liveness. Returns False if handle is wedged or device is gone.

        Sends Version{READ} and waits for a reply within timeout seconds.
        This is a probe — it must NEVER raise (T-04-04 mitigation: catches all exceptions).

        Per D-04: called before every substantive write.
        Per RESEARCH.md Pattern 5: Version{READ} is the right probe message
        (works without full handshake, returns quickly, reply is correlatable).

        Args:
            timeout: Maximum wait for reply (default 150ms per D-04).

        Returns:
            True if device replied, False on timeout, DeviceLostError, or any exception.
        """
        try:
            version_read = pa.VersionMessage(action=_ACTION_READ)
            self._send_message(_MSG_VERSION, version_read)
            self._recv_message(expected_type=_MSG_VERSION, timeout=timeout)
            return True
        except Exception:
            # T-04-04: probe must NEVER raise — return False for any failure
            return False

    def _keepalive_loop(self) -> None:
        """KeepAlive daemon thread: fires every 200ms (PROT-02).

        Contract (RESEARCH.md Pattern 3):
          - 200ms interval via threading.Event.wait(0.200) — interruptible
          - _send_message only — NEVER calls _recv_message (T-04-05 mitigation)
          - Broad try/except Exception: continue — thread never dies on write errors (T-04-01)
          - On DeviceLostError: return immediately (device gone)
          - daemon=True: set in connect()
        """
        ka_msg = pa.KeepAliveMessage(action=_ACTION_UPDATE)

        while not self._stop_event.wait(_KEEPALIVE_INTERVAL):
            try:
                self._send_message(_MSG_KEEPALIVE, ka_msg)
            except DeviceLostError:
                # Device is gone — RX thread has already placed sentinel in queue.
                # Session layer will surface it. Exit cleanly.
                logger.debug("SessionManager: KeepAlive — DeviceLostError, thread exiting")
                return
            except Exception as exc:
                # T-04-01: KeepAlive failure must NOT kill the thread.
                # Write errors are expected (QC status-stage STALL) — swallow silently.
                logger.debug("SessionManager: KeepAlive send error (ignored): %s", exc)
                continue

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

        # Send RecallPreset READ request
        recall_msg = pa.RecallPresetMessage(action=_ACTION_READ)
        self._send_message(_MSG_RECALL_PRESET, recall_msg)
        logger.debug("SessionManager: RecallPreset READ sent")

        # Wait for RecallPreset broadcast from device
        reply = self._recv_message(
            expected_type=_MSG_RECALL_PRESET,
            timeout=15.0,
        )

        logger.debug(
            "SessionManager: RecallPreset reply received — preset.name=%r",
            getattr(reply.preset, "name", "?"),
        )
        return reply.preset

    def write_preset(self, graph) -> None:
        """Write a PresetGraph back to the device.

        Per D-04: calls alive() first — raises DeviceLostError if device is gone.
        Does NOT read back after writing (Pitfall 4 — read-after-write stale values).

        Args:
            graph: PresetGraph instance to write.

        Raises:
            DeviceLostError: If alive() probe returns False (device disconnected).
        """
        from qcai.codec import ProtobufCodec
        from qcai.proto import Preset_pb2

        # D-04: probe liveness before every substantive write (T-06-01 mitigation)
        if not self.alive():
            raise DeviceLostError("Device disconnected — reconnect your QC and retry.")

        # Encode PresetGraph → raw protobuf bytes
        raw_bytes = ProtobufCodec.encode(graph)

        # Wrap in a GridMessage with UPDATE action
        bp = Preset_pb2.BinaryPreset()
        bp.ParseFromString(raw_bytes)
        grid_msg = pa.GridMessage(action=_ACTION_UPDATE, preset=bp)

        # Send — write errors are swallowed in transport.send (Pitfall 4: no read-back)
        self._send_message(pa.CortexMessageType.Grid, grid_msg)
        logger.debug("SessionManager: write_preset sent for preset=%r", graph.name)

    def close(self) -> None:
        """Close the session cleanly.

        Order per RESEARCH.md threading contract:
          1. Set stop_event FIRST (signals KeepAlive thread to stop)
          2. Join KeepAlive thread (timeout=1.0s)
          3. Close transport

        No reconnect (D-03).
        """
        # 1. Signal KeepAlive thread to stop
        self._stop_event.set()

        # 2. Join KeepAlive thread if it was started
        if self._ka_thread is not None and self._ka_thread.is_alive():
            self._ka_thread.join(timeout=1.0)
            logger.debug("SessionManager: KeepAlive thread joined")

        # 3. Close transport
        self._transport.close()
        logger.debug("SessionManager: closed")
