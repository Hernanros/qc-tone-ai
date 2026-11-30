"""Session manager for the Quad Cortex USB protocol.

SessionManager handles:
  - Device open (via HIDTransport)
  - 4-step skeleton handshake (Plan 02)
  - Reading the current preset via RecallPreset broadcast
  - Clean close

Plan 02 scope: 4-step skeleton handshake only.
  Step 5 (ModelRepo READ subscription) is added in Plan 04.
  KeepAlive heartbeat thread is added in Plan 03.
  alive() probe is added in Plan 03.

Security (T-02-01): Malformed protobuf from device is wrapped in
  try/except DecodeError — skipped, logged, never crashes.

Source references:
  - stokes-audio/pyquadcortex session.py connect() handshake sequence
  - RESEARCH.md Pattern 4: Connect Handshake
"""

import logging
import time
import uuid

from google.protobuf.message import DecodeError

from qcai.framing import FrameCodec
from qcai.proto import ProductionAutomation_pb2 as pa
from qcai.transport import DeviceConflictError, DeviceNotFoundError, HIDTransport

logger = logging.getLogger(__name__)

# CortexMessageType values (from the generated enum)
_MSG_VERSION = pa.CortexMessageType.Version           # 10
_MSG_RESET_COMMS = pa.CortexMessageType.ResetCommsBuffers  # 52
_MSG_CONNECTION = pa.CortexMessageType.Connection     # 49
_MSG_RECALL_PRESET = pa.CortexMessageType.RecallPreset  # 15

# MessageAction values
_ACTION_READ = pa.MessageAction.READ      # 3
_ACTION_UPDATE = pa.MessageAction.UPDATE  # 1


class SessionManager:
    """Manages the Quad Cortex USB protocol session.

    Usage:
        session = SessionManager()
        session.connect()           # raises DeviceConflictError / DeviceNotFoundError
        preset = session.read_current_preset()  # returns Preset_pb2.BinaryPreset
        session.close()

    DeviceConflictError and DeviceNotFoundError propagate up to the CLI layer
    unchanged — do not catch here.
    """

    def __init__(self):
        self._transport = HIDTransport()

    def connect(self) -> None:
        """Open device and run the 4-step skeleton handshake.

        Raises:
            DeviceConflictError: Cortex Control holds the USB session.
            DeviceNotFoundError: Device not found or cannot be opened.
            TimeoutError: Handshake step timed out (device not responding).
        """
        self._transport.open()
        self._handshake()

    def _handshake(self) -> None:
        """Run the 4-step skeleton handshake.

        Required sequence (RESEARCH.md Pattern 4):
          1. ResetCommsBuffers  — session hello
          2. Version READ       — read device identity; wait for reply
          3. Version UPDATE     — announce Cortex Control version
          4. Connection{connected=True}  — declare connected
          + 2s settle time

        Step 5 (ModelRepo READ subscription) is added in Plan 04.
        Without ModelRepo, the device may stay silent for some command types,
        but RecallPreset READ still works in the skeleton.
        """
        logger.debug("SessionManager: starting handshake")

        # Step 1: ResetCommsBuffers — session hello with a fresh session ID
        session_id = uuid.uuid4().hex
        reset_msg = pa.ResetCommsBuffersMessage(session_id=session_id)
        self._send_message(_MSG_RESET_COMMS, reset_msg)
        logger.debug("SessionManager: step 1 — ResetCommsBuffers sent (session=%s)", session_id)

        # Step 2: Version READ — read device identity
        version_read = pa.VersionMessage(action=_ACTION_READ)
        self._send_message(_MSG_VERSION, version_read)
        logger.debug("SessionManager: step 2 — Version READ sent")

        # Wait for Version reply (device identity)
        try:
            _version_reply = self._recv_message(
                expected_type=_MSG_VERSION,
                proto_class=pa.VersionMessage,
                timeout=15.0,
            )
            logger.debug(
                "SessionManager: step 2 — Version reply received: %s",
                getattr(_version_reply, "app_fw_version", "?"),
            )
        except TimeoutError:
            logger.warning("SessionManager: step 2 — Version READ timed out (device may be booting)")
            # Continue — device may still respond to subsequent steps

        # Step 3: Version UPDATE — announce Cortex Control version
        version_update = pa.VersionMessage(
            action=_ACTION_UPDATE,
            cortex_control_version="4.0.1",
            cortex_control_version_valid=True,
        )
        self._send_message(_MSG_VERSION, version_update)
        logger.debug("SessionManager: step 3 — Version UPDATE sent")

        # Step 4: Connection{connected=True} — declare connected
        connection_msg = pa.ConnectionMessage(connected=True)
        self._send_message(_MSG_CONNECTION, connection_msg)
        logger.debug("SessionManager: step 4 — Connection{connected=True} sent")

        # Post-handshake settle time (RESEARCH.md: device needs 2s to treat
        # client as fully connected before accepting commands)
        logger.debug("SessionManager: settling 2.0s post-handshake")
        time.sleep(2.0)
        logger.debug("SessionManager: handshake complete")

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

    def _recv_message(self, expected_type: int, proto_class, timeout: float = 15.0):
        """Accumulate HID reports until a matching message arrives.

        Security (T-02-01): Malformed protobuf frames are caught by
        google.protobuf.message.DecodeError — skipped, not raised.

        Args:
            expected_type: CortexMessageType integer to wait for.
            proto_class: Protobuf message class to parse into (e.g. VersionMessage).
            timeout: Maximum wait in seconds.

        Returns:
            Parsed proto_class instance.

        Raises:
            TimeoutError: If no matching message arrives within timeout seconds.
        """
        deadline = time.monotonic() + timeout
        pending_reports = []

        while time.monotonic() < deadline:
            remaining_ms = max(1, int((deadline - time.monotonic()) * 1000))
            report = self._transport.recv(timeout_ms=min(remaining_ms, 500))

            if not report:
                continue

            pending_reports.append(report)

            # Check if the last report has FLAG_LAST set (bit 7 of flags byte)
            if len(report) >= 3 and (report[2] & 0x80):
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

                # Parse the protobuf payload
                msg = proto_class()
                try:
                    msg.ParseFromString(payload)
                except DecodeError as exc:
                    # T-02-01: skip malformed protobuf from device; never crash
                    logger.debug(
                        "SessionManager: DecodeError on msg_type=%d: %s — skipping",
                        msg_type,
                        exc,
                    )
                    continue

                return msg

        raise TimeoutError(
            f"Timed out waiting for message type {expected_type} "
            f"after {timeout}s"
        )

    def read_current_preset(self):
        """Read the live grid state from the device without side effects.

        Uses RecallPreset{READ} — does NOT interrupt audio or discard unsaved edits.
        (Contrast with read_preset(setlist, slot) which DOES interrupt audio.)

        Returns:
            Preset_pb2.BinaryPreset instance containing the current preset.

        Raises:
            TimeoutError: If the device does not respond within 15 seconds.
        """
        from qcai.proto import Preset_pb2 as p

        # Send RecallPreset READ request
        recall_msg = pa.RecallPresetMessage(action=_ACTION_READ)
        self._send_message(_MSG_RECALL_PRESET, recall_msg)
        logger.debug("SessionManager: RecallPreset READ sent")

        # Wait for RecallPreset broadcast from device
        reply = self._recv_message(
            expected_type=_MSG_RECALL_PRESET,
            proto_class=pa.RecallPresetMessage,
            timeout=15.0,
        )

        logger.debug(
            "SessionManager: RecallPreset reply received — preset.name=%r",
            getattr(reply.preset, "name", "?"),
        )
        return reply.preset

    def close(self) -> None:
        """Close the HID transport. No reconnect (D-03)."""
        self._transport.close()
        logger.debug("SessionManager: closed")
