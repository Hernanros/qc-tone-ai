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
_MSG_SETLIST_POSITION = pa.CortexMessageType.SetlistPosition  # 2
_MSG_FILE = pa.CortexMessageType.File  # 4
_MSG_SCENE_LABEL = pa.CortexMessageType.SceneLabel  # 23
_MSG_SCENE_COLOR = pa.CortexMessageType.SceneColor  # 48

# MessageAction values (NOTE: READ=3, UPDATE=1, CREATE=0 from actual generated enum)
_ACTION_READ = pa.MessageAction.READ      # 3
_ACTION_UPDATE = pa.MessageAction.UPDATE  # 1
_ACTION_CREATE = pa.MessageAction.CREATE  # 0
_ACTION_DELETE = pa.MessageAction.DELETE  # 2

# Confirmed from pyquadcortex protocol captures: the user preset folder path on-device.
MY_PRESETS_PATH = "/media/p4/Presets/My Presets"

# KEEPALIVE interval per RESEARCH.md Pattern 3 and CLAUDE.md
_KEEPALIVE_INTERVAL = 0.200  # 200ms

# Lookup dict for _recv_message: maps CortexMessageType → proto class
_MSG_GRID = pa.CortexMessageType.Grid  # 1 — device sends preset data as GridMessage

_MSG_CLASS_MAP = {
    pa.CortexMessageType.Version: pa.VersionMessage,
    pa.CortexMessageType.Connection: pa.ConnectionMessage,
    pa.CortexMessageType.ModelRepo: pa.ModelRepoMessage,
    pa.CortexMessageType.RecallPreset: pa.RecallPresetMessage,
    pa.CortexMessageType.KeepAlive: pa.KeepAliveMessage,
    pa.CortexMessageType.ResetCommsBuffers: pa.ResetCommsBuffersMessage,
    pa.CortexMessageType.Grid: pa.GridMessage,
    pa.CortexMessageType.SetlistPosition: pa.SetlistPositionMessage,
    pa.CortexMessageType.File: pa.FileMessage,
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
        self.model_repo_payload: bytes | None = None  # set by _handshake → _capture_model_repo_payload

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

        # Fire-and-forget: device responds with various push types (RecallPreset, Grid,
        # etc.) rather than a type-51 reply. The settle sleep below lets pushes arrive.

        # Post-handshake settle time (RESEARCH.md Pattern 4:
        # "2 seconds minimum before issuing commands")
        logger.debug("SessionManager: settling 2.0s post-handshake")
        time.sleep(2.0)

        # Capture ModelRepo payload during the settle window (plan 02-03).
        # Drain queue looking for a ModelRepoMessage with non-empty model_repo_payload.
        # Returns None if device did not push one — catalog seed will be deferred.
        self.model_repo_payload = self._capture_model_repo_payload(timeout=5.0)
        if self.model_repo_payload:
            logger.debug(
                "SessionManager: ModelRepo payload stored (%d bytes)",
                len(self.model_repo_payload),
            )
        else:
            logger.debug(
                "SessionManager: no ModelRepo payload captured — catalog seed will be deferred"
            )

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

    def _capture_model_repo_payload(self, timeout: float = 5.0) -> bytes | None:
        """Drain queue post-handshake looking for ModelRepoMessage with payload.

        Called once immediately after the 2s settle in _handshake().
        Returns raw model_repo_payload bytes if found, None if device did not
        push one (payload is optional — catalog seed is deferred if absent).

        Mirrors _recv_message but with key differences:
          - does NOT raise TimeoutError (returns None on miss)
          - accepts ANY message type; discards non-ModelRepo types
          - stops at the FIRST ModelRepoMessage with non-empty model_repo_payload

        Security (T-02-05): ParseFromString wrapped in except DecodeError: continue
          — malformed device frames are silently skipped (never crash).
        Security (T-02-06): deadline = time.monotonic() + timeout; loop exits when
          remaining <= 0 — cannot run forever.

        Args:
            timeout: Maximum wait in seconds (default 5.0).

        Returns:
            bytes of model_repo_payload if captured; None on timeout.
        """
        deadline = time.monotonic() + timeout
        pending_reports: list[bytes] = []

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                logger.debug(
                    "SessionManager: ModelRepo payload not received within %.1fs",
                    timeout,
                )
                return None

            per_call_timeout = min(0.5, remaining)

            try:
                report = self._transport.recv_queue_get(timeout=per_call_timeout)
            except queue.Empty:
                continue
            # DeviceLostError propagates — same as _recv_message

            pending_reports.append(report)

            parsed = FrameCodec.decode_single_report(report)
            if not parsed["is_last"]:
                continue

            # Full message received — decode it
            try:
                msg_type, payload = FrameCodec.decode_reports(pending_reports)
            except Exception as exc:
                logger.debug(
                    "SessionManager: frame decode error in capture: %s", exc
                )
                pending_reports = []
                continue

            pending_reports = []

            # Discard non-ModelRepo message types (loop continues)
            if msg_type != _MSG_MODEL_REPO:
                logger.debug(
                    "SessionManager: capture — skipping msg_type=%d", msg_type
                )
                continue

            proto_class = _MSG_CLASS_MAP.get(msg_type)
            if proto_class is None:
                continue

            msg = proto_class()
            try:
                msg.ParseFromString(payload)
            except DecodeError as exc:
                # T-02-05: skip malformed protobuf — never crash
                logger.debug(
                    "SessionManager: DecodeError on ModelRepoMessage in capture: %s", exc
                )
                continue

            if msg.model_repo_payload:
                logger.debug(
                    "SessionManager: ModelRepo payload captured (%d bytes)",
                    len(msg.model_repo_payload),
                )
                return bytes(msg.model_repo_payload)

            # Empty model_repo_payload field — keep draining
            logger.debug(
                "SessionManager: ModelRepoMessage received but model_repo_payload is empty"
            )
            continue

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

    def read_live_grid(self):
        """Read the current grid content without side effects.

        Alias for read_current_preset(). Used by write_preset() to check
        whether the target slot is occupied before writing.

        Returns:
            Preset_pb2.BinaryPreset instance containing the current preset.

        Raises:
            TimeoutError: If the device does not respond within 15 seconds.
            DeviceLostError: If the device is disconnected during the read.
        """
        return self.read_current_preset()

    def navigate_to_slot(self, slot: int, setlist_path: str = MY_PRESETS_PATH) -> None:
        """Load a preset slot into the grid (recall).

        Sends SetlistPositionMessage(UPDATE, folder_key=setlist_path, position=slot,
        is_factory=False). The device loads that slot's content into the live grid.
        Sleeps 500ms to let the device settle.

        Confirmed from pyquadcortex protocol captures: folder_key is the on-device
        filesystem path; position is bank*8 + letter (0=A … 7=H), zero-based.
        Example: Bank 28C = (28-1)*8 + 2 = 218.

        Args:
            slot: 0-255 linear slot index within the setlist.
            setlist_path: Device filesystem path of the setlist (default: My Presets).

        Raises:
            ValueError: If slot is out of 0-255 range.
        """
        if not (0 <= slot <= 255):
            raise ValueError(f"slot must be in 0-255, got {slot}")
        nav_msg = pa.SetlistPositionMessage(action=_ACTION_UPDATE)
        nav_msg.folder_key = setlist_path
        nav_msg.position = slot
        nav_msg.is_factory = False
        self._send_message(_MSG_SETLIST_POSITION, nav_msg)
        logger.debug("SessionManager: navigate_to_slot sent folder=%r position=%d", setlist_path, slot)
        time.sleep(0.5)

    def save_to_slot(self, preset_name: str, slot: int, setlist_path: str = MY_PRESETS_PATH) -> None:
        """Persist the current grid content to a named slot ("Save As").

        Sends FileMessage(CREATE, type=0) with the target folder and slot index.
        The device saves whatever is currently on the grid — no preset payload is
        sent. Confirmed from pyquadcortex protocol captures.

        Args:
            preset_name: Name to store (device may de-duplicate with _N suffix).
            slot: 0-255 linear slot index in the setlist.
            setlist_path: Device filesystem path of the setlist.
        """
        msg = pa.FileMessage(type=0)
        msg.folder.key = setlist_path
        msg.folder.is_factory = False
        entry = msg.folder.files.add()
        entry.index = slot
        entry.name = preset_name
        entry.instrument = 2  # Guitar — matches observed Cortex Control saves
        try:
            self._send_message(_MSG_FILE, msg)
        except Exception as exc:
            logger.warning("SessionManager: save_to_slot name=%r slot=%d failed: %s", preset_name, slot, exc)
        time.sleep(0.5)
        logger.debug("SessionManager: save_to_slot sent name=%r slot=%d", preset_name, slot)

    def delete_preset(self, slot: int, setlist_path: str = MY_PRESETS_PATH) -> None:
        """Delete a user preset from a slot on the device.

        Sends FileMessage(DELETE, type=0) targeting the slot by index.
        The device removes the preset file; the slot becomes empty.

        Args:
            slot: 0-255 linear slot index in My Presets.
            setlist_path: Device filesystem path of the setlist.
        """
        msg = pa.FileMessage(action=_ACTION_DELETE)
        msg.type = 0
        msg.folder.key = setlist_path
        msg.folder.is_factory = False
        entry = msg.folder.files.add()
        entry.index = slot
        self._send_message(_MSG_FILE, msg)
        time.sleep(0.5)
        logger.debug("SessionManager: delete_preset sent slot=%d", slot)

    def write_preset(self, graph, slot: int) -> None:
        """Write a PresetGraph to a specific user-preset slot ("My Presets").

        Three-step protocol confirmed from pyquadcortex source and hardware captures:
          1. navigate_to_slot  — SetlistPositionMessage loads target slot into grid
          2. GridMessage UPDATE — sends the new BinaryPreset onto the grid
          3. save_to_slot      — FileMessage CREATE persists grid to the target slot

        Only writes to My Presets (is_factory=False). Never touches factory presets.

        Per D-04: calls alive() first — raises DeviceLostError if device is gone.
        Does NOT read back after writing (Pitfall 4 — read-after-write stale values).

        Security (T-03-11): slot is bounds-checked before any device write.
        Never overwrites an occupied slot — raises SlotOccupiedError if the slot
        already has a preset (name != "").

        Args:
            graph: PresetGraph instance to write.
            slot: 0-255 linear index in My Presets (Bank N, preset A-H).
                  Position 0 = Bank 1A, 255 = Bank 32H.

        Raises:
            ValueError: If slot is not in the range 0-255 (T-03-11).
            DeviceLostError: If alive() probe returns False (device disconnected).
            SlotOccupiedError: If the target slot already contains a preset.
        """
        if not (0 <= slot <= 255):
            raise ValueError(f"slot must be in 0-255, got {slot}")

        from qcai.codec import ProtobufCodec
        from qcai.errors import SlotOccupiedError
        from qcai.proto import Preset_pb2

        # D-04: probe liveness before every write
        if not self.alive(timeout=2.0):
            raise DeviceLostError("Device disconnected — reconnect your QC and retry.")

        # Step 1: navigate so the target slot is active
        self.navigate_to_slot(slot)

        # Guard: refuse to overwrite an occupied slot
        current = self.read_live_grid()
        if current.name:
            bank_num = (slot // 8) + 1
            preset_letter = chr(65 + slot % 8)
            raise SlotOccupiedError(
                f"Slot {slot} (Bank {bank_num}{preset_letter}) already contains "
                f"'{current.name}' — choose an empty slot."
            )

        # Step 2: send each block as a sparse GridMessage — one message per block.
        # Include bypass state for that block in the same message so the QC
        # stores them together. The bypass field in BinaryPreset is per (row,col),
        # so we embed a single Bypass→ColBypass entry alongside the block hash.
        bypass_map = graph.bypass_state.rows  # {row: {col: [8 bools]}}
        for chain in graph.chains:
            row_bypass = bypass_map.get(chain.row, {})
            for block in chain.blocks:
                msg = pa.GridMessage(action=_ACTION_UPDATE)
                chain_proto = msg.preset.chains.add()
                chain_proto.row = chain.row
                model_proto = chain_proto.models.add()
                model_proto.column = block.column
                model_proto.hash = block.model_hash

                # Attach per-scene bypass for this column if we have it
                scene_bools = row_bypass.get(block.column)
                if scene_bools:
                    bp_msg = msg.preset.bypass.add()
                    bp_msg.row = chain.row
                    cb = bp_msg.colBypass.add()
                    cb.column = block.column
                    cb.sceneMode = True
                    for bypassed in scene_bools:
                        sb = cb.sceneBypass.add()
                        sb.bypass = bypassed

                self._send_message(pa.CortexMessageType.Grid, msg)
                time.sleep(0.1)
        logger.debug("SessionManager: grid blocks + bypass written for preset=%r slot=%d", graph.name, slot)

        # Send dedicated port routing messages — Pitfall 10: one field per message.
        # Combining in_portid and out_portid in the same GridMessage causes one to be
        # silently dropped. Send two separate messages per chain for multi-row routing.
        for chain in graph.chains:
            if chain.in_portid != 0:
                in_msg = pa.GridMessage(action=_ACTION_UPDATE)
                in_chain = in_msg.preset.chains.add()
                in_chain.row = chain.row
                in_chain.in_portid = chain.in_portid
                self._send_message(pa.CortexMessageType.Grid, in_msg)
                time.sleep(0.1)
            if chain.out_portid != 0:
                out_msg = pa.GridMessage(action=_ACTION_UPDATE)
                out_chain = out_msg.preset.chains.add()
                out_chain.row = chain.row
                out_chain.out_portid = chain.out_portid
                self._send_message(pa.CortexMessageType.Grid, out_msg)
                time.sleep(0.1)
        logger.debug("SessionManager: port routing messages sent")

        # Step 4: send dedicated SceneLabel messages — the QC uses these to persist
        # scene names, separate from BinaryPreset.scene_labels in the grid state.
        for i, label in enumerate(graph.scene_labels[:8]):
            if label:
                lmsg = pa.SceneLabelMessage(action=_ACTION_UPDATE)
                lmsg.index = i
                lmsg.label = label
                self._send_message(_MSG_SCENE_LABEL, lmsg)
                time.sleep(0.03)
        logger.debug("SessionManager: SceneLabel messages sent for %d scenes", graph.scene_labels.count("") and 0 or len([s for s in graph.scene_labels if s]))

        # Note: SceneColorMessage is intentionally NOT sent here.
        # Sending SceneColorMessage(color=1..8) overrides the QC's ARGB palette
        # conversion with tiny near-black values, turning off footswitch LEDs.
        # BinaryPreset.scene_colors=[1..8] in the GridMessage is enough — the
        # device converts palette indices to proper ARGB for the LED display.

        # Note: ModeMessage is intentionally NOT sent here.
        # ModeMessage(mode=1) activates Gig View (not Scene Mode), which crashes
        # Cortex Control. Scene Mode activates automatically on the QC when a
        # preset has scene labels, scene colors, and per-block bypass state.

        # Step 5: persist the grid to the target slot
        self.save_to_slot(graph.name, slot)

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
