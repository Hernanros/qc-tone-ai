"""Offline tests for SessionManager: 5-step handshake, alive() probe,
KeepAlive interval, DeviceLostError handling.

All tests use FakeSyncTransport — no real HID device required.
"""

import queue
import threading
import time

import pytest

from qcai.proto import ProductionAutomation_pb2 as pa
from qcai.framing import FrameCodec
from qcai.transport import DeviceLostError
from qcai.session import SessionManager


# ---------------------------------------------------------------------------
# FakeSyncTransport: captures sent messages; returns predefined replies
# ---------------------------------------------------------------------------

class FakeSyncTransport:
    """Minimal transport stub for offline SessionManager tests.

    Attributes:
        sent_types: list of int — message_type extracted from each _send_message
                    call, in order. Populated by the send() method via FrameCodec.
        replies: list of bytes — raw report(s) to return from recv_queue_get.
                 Each item is a bytes object (a 129-byte HID report) or a
                 DeviceLostError instance (sentinel). Items are consumed FIFO.
        send_event: threading.Event signalled on each send() call (for timing tests).
        send_count: int — total number of send() calls.
    """

    def __init__(self):
        self.sent_reports: list[bytes] = []   # raw report bytes
        self.sent_types: list[int] = []       # decoded message types in order
        self._replies: queue.Queue = queue.Queue()
        self.send_event = threading.Event()
        self.send_count = 0
        self._open = True

    def open(self):
        self._open = True

    def send(self, report: bytes) -> None:
        """Capture the report; decode message_type for ordering assertions."""
        if not self._open:
            return
        self.sent_reports.append(report)
        self.send_count += 1
        # Decode the message_type from the report (FrameCodec trailer at end).
        # For multi-report messages we decode incrementally via decode_single_report.
        parsed = FrameCodec.decode_single_report(report)
        # Only accumulate on FLAG_LAST — that's when we know the full message.
        # For single-report messages (FLAG_FIRST | FLAG_LAST) this fires immediately.
        if parsed["is_last"]:
            # Reconstruct all reports for this message by collecting since last FLAG_FIRST
            # For simplicity in tests: collect all reports sent so far for this message
            # Build the message from accumulated reports since last FIRST flag
            block_start = len(self.sent_reports) - 1
            while block_start > 0:
                r = self.sent_reports[block_start]
                p = FrameCodec.decode_single_report(r)
                if p["is_first"]:
                    break
                block_start -= 1
            msg_reports = self.sent_reports[block_start:]
            try:
                msg_type, _ = FrameCodec.decode_reports(msg_reports)
                self.sent_types.append(msg_type)
            except Exception:
                pass
        self.send_event.set()
        self.send_event.clear()

    def recv_queue_get(self, timeout: float) -> bytes:
        """Return next reply item or raise queue.Empty."""
        try:
            item = self._replies.get(block=True, timeout=timeout)
        except queue.Empty:
            raise queue.Empty
        if isinstance(item, DeviceLostError):
            raise item
        return item

    def close(self):
        self._open = False

    def queue_reply(self, item):
        """Queue a reply (bytes or DeviceLostError sentinel)."""
        self._replies.put(item)


# ---------------------------------------------------------------------------
# Helpers to build a fake reply report from a proto message
# ---------------------------------------------------------------------------

def _make_reply_reports(msg_type: int, proto_msg) -> list[bytes]:
    """Encode a proto message into 129-byte reports (as device would send)."""
    payload = proto_msg.SerializeToString()
    return FrameCodec.encode_message(msg_type, payload)


def _queue_reply(transport: FakeSyncTransport, msg_type: int, proto_msg) -> None:
    """Add all reports for a reply message to the transport's reply queue."""
    for report in _make_reply_reports(msg_type, proto_msg):
        transport.queue_reply(report)


# ---------------------------------------------------------------------------
# Handshake sequence tests
# ---------------------------------------------------------------------------

class TestHandshakeSequence:
    """Verify that connect() runs all 5 handshake steps in correct order."""

    def _make_session_with_replies(self):
        """Create a SessionManager backed by FakeSyncTransport with correct replies."""
        transport = FakeSyncTransport()
        # Pre-queue Version reply for step 2
        version_reply = pa.VersionMessage(
            action=pa.MessageAction.READ,
            app_fw_version="4.0.1",
        )
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)
        # Pre-queue ModelRepo reply for step 5
        model_repo_reply = pa.ModelRepoMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_reply)

        session = SessionManager(transport=transport)
        return session, transport

    def test_handshake_sends_five_messages(self):
        """connect() sends exactly 5 distinct messages (by message type)."""
        session, transport = self._make_session_with_replies()
        # Patch sleep to avoid 2s wait
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert len(transport.sent_types) == 5

    def test_handshake_step1_reset_comms_buffers(self):
        """Step 1 is ResetCommsBuffers (type 52)."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert transport.sent_types[0] == pa.CortexMessageType.ResetCommsBuffers  # 52

    def test_handshake_step2_version_read(self):
        """Step 2 is Version (type 10) — the READ request."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert transport.sent_types[1] == pa.CortexMessageType.Version  # 10

    def test_handshake_step3_version_update(self):
        """Step 3 is Version (type 10) — the UPDATE announcement."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert transport.sent_types[2] == pa.CortexMessageType.Version  # 10

    def test_handshake_step4_connection(self):
        """Step 4 is Connection (type 49)."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert transport.sent_types[3] == pa.CortexMessageType.Connection  # 49

    def test_handshake_step5_model_repo_read(self):
        """Step 5 is ModelRepo READ (type 51)."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        assert transport.sent_types[4] == pa.CortexMessageType.ModelRepo  # 51

    def test_handshake_full_order(self):
        """Full handshake order: [52, 10, 10, 49, 51]."""
        session, transport = self._make_session_with_replies()
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()
        expected = [
            pa.CortexMessageType.ResetCommsBuffers,  # 52
            pa.CortexMessageType.Version,             # 10
            pa.CortexMessageType.Version,             # 10
            pa.CortexMessageType.Connection,          # 49
            pa.CortexMessageType.ModelRepo,           # 51
        ]
        assert transport.sent_types == expected

    def test_handshake_device_lost_raises(self):
        """connect() re-raises DeviceLostError if device is lost during handshake."""
        transport = FakeSyncTransport()
        # Queue a DeviceLostError sentinel instead of a Version reply
        transport.queue_reply(DeviceLostError("device gone"))
        session = SessionManager(transport=transport)
        with pytest.raises(DeviceLostError):
            session.connect()


# ---------------------------------------------------------------------------
# alive() probe tests
# ---------------------------------------------------------------------------

class TestAliveProbr:
    """Verify alive() returns True/False correctly and never raises."""

    def test_alive_returns_true_when_reply_received(self):
        """alive() returns True when mock transport delivers a Version reply."""
        transport = FakeSyncTransport()
        version_reply = pa.VersionMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)

        session = SessionManager(transport=transport)
        result = session.alive(timeout=0.5)
        assert result is True

    def test_alive_returns_false_on_timeout(self):
        """alive() returns False when no reply is delivered (TimeoutError)."""
        transport = FakeSyncTransport()
        # No reply queued — recv_queue_get will raise queue.Empty → TimeoutError

        session = SessionManager(transport=transport)
        # Use a very short timeout to keep tests fast
        result = session.alive(timeout=0.05)
        assert result is False

    def test_alive_returns_false_on_device_lost(self):
        """alive() returns False when DeviceLostError is raised by transport."""
        transport = FakeSyncTransport()
        # Queue a DeviceLostError sentinel
        transport.queue_reply(DeviceLostError("device gone"))

        session = SessionManager(transport=transport)
        result = session.alive(timeout=0.5)
        assert result is False

    def test_alive_never_raises(self):
        """alive() must never raise any exception — it is a probe."""
        transport = FakeSyncTransport()
        # No reply — will timeout

        session = SessionManager(transport=transport)
        try:
            result = session.alive(timeout=0.05)
        except Exception as exc:
            pytest.fail(f"alive() raised an exception: {exc!r}")
        # Must be bool
        assert isinstance(result, bool)

    def test_alive_does_not_raise_on_exception(self):
        """alive() catches all exceptions and returns False."""
        class BrokenTransport(FakeSyncTransport):
            def recv_queue_get(self, timeout):
                raise RuntimeError("internal chaos")
        transport = BrokenTransport()
        session = SessionManager(transport=transport)
        result = session.alive(timeout=0.1)
        assert result is False


# ---------------------------------------------------------------------------
# _recv_message: skip non-matching message types
# ---------------------------------------------------------------------------

class TestRecvMessageSkipNonMatching:
    """Verify _recv_message skips non-matching messages."""

    def test_recv_skips_wrong_type_then_matches(self):
        """_recv_message delivers messages until it finds the expected type."""
        transport = FakeSyncTransport()

        # Queue a KeepAlive message first (wrong type)
        ka_msg = pa.KeepAliveMessage(action=pa.MessageAction.UPDATE)
        _queue_reply(transport, pa.CortexMessageType.KeepAlive, ka_msg)

        # Queue a Version message (correct type)
        version_reply = pa.VersionMessage(action=pa.MessageAction.READ, app_fw_version="4.0.1")
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)

        session = SessionManager(transport=transport)
        # _recv_message is now a pure transport-based call
        result = session._recv_message(expected_type=pa.CortexMessageType.Version, timeout=1.0)
        assert result is not None
        # Verify we got the VersionMessage (not the KeepAlive)
        assert isinstance(result, pa.VersionMessage)


# ---------------------------------------------------------------------------
# KeepAlive interval test
# ---------------------------------------------------------------------------

class TestKeepAliveInterval:
    """Verify KeepAlive thread sends at least 2 messages within 500ms."""

    def test_keepalive_interval(self):
        """KeepAlive thread fires at ~200ms; at least 2 sends in 500ms."""
        transport = FakeSyncTransport()

        # We use a threading.Event to count sends from the KeepAlive thread.
        # FakeSyncTransport.send_count tracks all sends.
        # Pre-queue replies for the handshake (Version + ModelRepo)
        version_reply = pa.VersionMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)
        model_repo_reply = pa.ModelRepoMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_reply)

        session = SessionManager(transport=transport)

        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()

        # At this point the KeepAlive thread is running.
        # Record the send count baseline (from handshake steps).
        baseline_count = transport.send_count

        # Wait 500ms for KeepAlive to fire
        time.sleep(0.500)

        # At 200ms interval, expect at least 2 KeepAlive sends in 500ms.
        # We filter for KeepAlive message type specifically.
        keepalive_sends = sum(
            1 for t in transport.sent_types[5:]  # skip the 5 handshake messages
            if t == pa.CortexMessageType.KeepAlive
        )
        assert keepalive_sends >= 2, (
            f"Expected >= 2 KeepAlive sends in 500ms, got {keepalive_sends}. "
            f"sent_types={transport.sent_types}"
        )

        # Clean up
        session.close()

    def test_keepalive_stops_after_close(self):
        """close() stops the KeepAlive thread within 1.5 seconds."""
        transport = FakeSyncTransport()
        version_reply = pa.VersionMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)
        model_repo_reply = pa.ModelRepoMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_reply)

        session = SessionManager(transport=transport)

        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()

        ka_thread = session._ka_thread
        assert ka_thread is not None
        assert ka_thread.is_alive()

        session.close()

        # Thread should stop within 1.5s (join_timeout=1.0 + margin)
        ka_thread.join(timeout=1.5)
        assert not ka_thread.is_alive(), "KeepAlive thread did not stop after close()"

    def test_stop_event_set_before_join(self):
        """close() sets stop_event before joining the thread."""
        transport = FakeSyncTransport()
        version_reply = pa.VersionMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)
        model_repo_reply = pa.ModelRepoMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_reply)

        session = SessionManager(transport=transport)

        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()

        # Verify stop_event exists and is a threading.Event
        assert hasattr(session, "_stop_event")
        assert isinstance(session._stop_event, threading.Event)

        # After connect, stop_event is NOT set
        assert not session._stop_event.is_set()

        session.close()

        # After close, stop_event IS set
        assert session._stop_event.is_set()


# ---------------------------------------------------------------------------
# model_repo_payload attribute and _capture_model_repo_payload method
# ---------------------------------------------------------------------------

class TestModelRepoPayload:
    """SessionManager.model_repo_payload attribute and capture method tests."""

    def test_model_repo_payload_attribute_exists_on_init(self):
        """__init__ sets model_repo_payload to None before connect()."""
        transport = FakeSyncTransport()
        session = SessionManager(transport=transport)
        assert hasattr(session, "model_repo_payload")
        assert session.model_repo_payload is None

    def test_capture_returns_none_on_timeout(self):
        """_capture_model_repo_payload returns None when no ModelRepo message arrives."""
        transport = FakeSyncTransport()
        session = SessionManager(transport=transport)
        # No replies queued — should return None on timeout (not raise)
        result = session._capture_model_repo_payload(timeout=0.05)
        assert result is None

    def test_capture_returns_none_does_not_raise(self):
        """_capture_model_repo_payload never raises TimeoutError — returns None."""
        transport = FakeSyncTransport()
        session = SessionManager(transport=transport)
        try:
            result = session._capture_model_repo_payload(timeout=0.05)
        except Exception as exc:
            pytest.fail(f"_capture_model_repo_payload raised: {exc!r}")
        assert result is None

    def test_capture_discards_non_model_repo_messages(self):
        """_capture_model_repo_payload discards non-ModelRepo message types."""
        transport = FakeSyncTransport()
        # Queue a KeepAlive message (wrong type) — should be discarded
        ka_msg = pa.KeepAliveMessage(action=pa.MessageAction.UPDATE)
        _queue_reply(transport, pa.CortexMessageType.KeepAlive, ka_msg)
        # No ModelRepo follows — should time out and return None
        session = SessionManager(transport=transport)
        result = session._capture_model_repo_payload(timeout=0.05)
        assert result is None

    def test_capture_returns_bytes_when_model_repo_payload_found(self):
        """_capture_model_repo_payload returns bytes when ModelRepoMessage arrives."""
        transport = FakeSyncTransport()
        # Build a ModelRepoMessage with a non-empty model_repo_payload
        fake_payload = b"\x01\x02\x03\x04payload"
        model_repo_msg = pa.ModelRepoMessage(
            action=pa.MessageAction.READ,
            model_repo_payload=fake_payload,
        )
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_msg)
        session = SessionManager(transport=transport)
        result = session._capture_model_repo_payload(timeout=1.0)
        assert result is not None
        assert isinstance(result, bytes)
        assert result == fake_payload

    def test_model_repo_payload_set_after_connect(self):
        """After connect(), model_repo_payload is bytes or None (not unset)."""
        transport = FakeSyncTransport()
        # Pre-queue Version reply for step 2
        version_reply = pa.VersionMessage(
            action=pa.MessageAction.READ,
            app_fw_version="4.0.1",
        )
        _queue_reply(transport, pa.CortexMessageType.Version, version_reply)
        # Pre-queue ModelRepo reply for step 5
        model_repo_reply = pa.ModelRepoMessage(action=pa.MessageAction.READ)
        _queue_reply(transport, pa.CortexMessageType.ModelRepo, model_repo_reply)
        # No ModelRepo payload queued during capture window → should be None

        session = SessionManager(transport=transport)
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            session.connect()

        # model_repo_payload is set (either bytes or None) — never raises, never unset
        assert hasattr(session, "model_repo_payload")
        # With no ModelRepo payload queued, it stays None
        assert session.model_repo_payload is None
        session.close()


# ---------------------------------------------------------------------------
# write_preset slot argument — Wave 2 (plan 03-03)
# ---------------------------------------------------------------------------

class TestWritePresetSlotArg:
    """write_preset(graph, slot=N) bounds-checks the slot argument (T-03-11)."""

    def _make_session(self):
        """Return a SessionManager backed by FakeSyncTransport."""
        transport = FakeSyncTransport()
        return SessionManager(transport=transport), transport

    def test_write_preset_default_slot_backward_compat(self):
        """write_preset(graph) with no slot arg still works — backward compat (Test 1).

        Verifies that the new slot param defaults to 0 and the existing
        signature remains compatible. Uses alive=False path so no real
        codec/transport call is needed.
        """
        from unittest.mock import MagicMock, patch
        from qcai.models import PresetGraph

        graph = PresetGraph(name="test")
        session, transport = self._make_session()

        # Patch alive() to return False → raises DeviceLostError
        # This is the expected path for offline tests: no real USB device.
        # The test just verifies the signature accepts the call without TypeError.
        with patch.object(session, "alive", return_value=False):
            from qcai.transport import DeviceLostError
            with pytest.raises(DeviceLostError):
                session.write_preset(graph)  # no slot arg — backward compat

    def test_write_preset_explicit_slot_accepted(self):
        """write_preset(graph, slot=48) passes slot through without TypeError (Test 2).

        When alive() returns False (offline), DeviceLostError is raised before
        the slot is used — but the signature must accept slot=48 without error.
        """
        from unittest.mock import patch
        from qcai.models import PresetGraph
        from qcai.transport import DeviceLostError

        graph = PresetGraph(name="test")
        session, transport = self._make_session()

        with patch.object(session, "alive", return_value=False):
            with pytest.raises(DeviceLostError):
                session.write_preset(graph, slot=48)  # slot argument accepted

    def test_write_preset_negative_slot_raises_value_error(self):
        """write_preset(graph, slot=-1) raises ValueError (bounds check, Test 3)."""
        from qcai.models import PresetGraph

        graph = PresetGraph(name="test")
        session, transport = self._make_session()

        with pytest.raises(ValueError) as exc_info:
            session.write_preset(graph, slot=-1)
        assert "-1" in str(exc_info.value) or "slot" in str(exc_info.value).lower()

    def test_write_preset_slot_above_max_raises_value_error(self):
        """write_preset(graph, slot=256) raises ValueError (bounds check, Test 4)."""
        from qcai.models import PresetGraph

        graph = PresetGraph(name="test")
        session, transport = self._make_session()

        with pytest.raises(ValueError) as exc_info:
            session.write_preset(graph, slot=256)
        assert "256" in str(exc_info.value) or "slot" in str(exc_info.value).lower()

    def test_write_preset_signature_has_default_zero(self):
        """write_preset signature has slot: int = 0 (Test 5 — inspect signature)."""
        import inspect
        from qcai.session import SessionManager

        sig = inspect.signature(SessionManager.write_preset)
        params = sig.parameters
        assert "slot" in params, "write_preset must have a 'slot' parameter"
        slot_param = params["slot"]
        assert slot_param.default == 0, (
            f"write_preset slot default must be 0, got {slot_param.default!r}"
        )
