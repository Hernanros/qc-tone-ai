"""HID report framing for the Quad Cortex USB protocol.

FrameCodec encodes protobuf messages into 129-byte HID output reports
and decodes incoming 129-byte HID input reports back to messages.

Wire format (confirmed from USBPcap captures — 15,675 messages):
  Report layout: [report_id 1B][len 1B][flags 1B][data 126B, zero-padded]
  Total: 129 bytes (report-ID byte included, as hidapi returns it)

  Trailer (8 bytes, appended to protobuf payload before chunking):
    [message_type uint32 LE][encrypted u8][compressed u8][device_bytes 2B]
    Host always sends zeros for encrypted, compressed, device_bytes.

Source: stokes-audio/pyquadcortex framing.py (read verbatim 2026-11-30)
"""

import gzip
import struct


# Module-level constants (confirmed from pyquadcortex/protocol/framing.py)
REPORT_SIZE = 128      # body bytes per report (report-ID byte is SEPARATE)
OUT_REPORT_ID = 0x02   # host -> device
IN_REPORT_ID = 0x01    # device -> host
FLAG_FIRST = 0x40      # bit set on first fragment
FLAG_LAST = 0x80       # bit set on last fragment
CHUNK_SIZE = 126       # REPORT_SIZE - 2 (len byte + flags byte)
TRAILER_SIZE = 8       # appended to protobuf payload before chunking


class FrameCodec:
    """Pure utility class for HID report framing.

    All methods are static — no state, no I/O.
    """

    @staticmethod
    def encode_message(message_type: int, payload: bytes) -> list:
        """Frame one protobuf message into one or more 129-byte HID output reports.

        Args:
            message_type: CortexMessageType integer value.
            payload: Serialized protobuf bytes.

        Returns:
            List of 129-byte bytes objects ready to write to the HID device.
        """
        # Build 8-byte trailer: message_type uint32 LE + 4 zero bytes
        # (encrypted=0, compressed=0, device_bytes=0x0000 — host always sends zeros)
        trailer = struct.pack("<I", message_type) + b"\x00\x00\x00\x00"
        body = payload + trailer

        # Chunk body into CHUNK_SIZE=126 pieces
        chunks = [body[i : i + CHUNK_SIZE] for i in range(0, len(body), CHUNK_SIZE)]

        reports = []
        num_chunks = len(chunks)
        for i, chunk in enumerate(chunks):
            flags = (FLAG_FIRST if i == 0 else 0) | (
                FLAG_LAST if i == num_chunks - 1 else 0
            )
            # Pad chunk to exactly CHUNK_SIZE bytes
            padded = chunk + bytes(CHUNK_SIZE - len(chunk))
            # Build 129-byte report: [OUT_REPORT_ID][len(chunk)][flags][padded_data]
            report = bytes([OUT_REPORT_ID, len(chunk), flags]) + padded
            reports.append(report)

        return reports

    @staticmethod
    def decode_reports(reports: list) -> tuple:
        """Decode a list of 129-byte HID input reports into (message_type, payload).

        Args:
            reports: List of 129-byte bytes objects from the HID device.
                     Reports must be in order. Accumulation stops at FLAG_LAST.

        Raises:
            ValueError: If FLAG_FIRST is set on a non-first report (mid-stream
                        reset detection — indicates a corrupted or dropped message).

        Returns:
            Tuple of (message_type: int, payload: bytes).
            If the payload starts with gzip magic bytes (0x1f 0x8b),
            it is automatically decompressed.
        """
        body = bytearray()
        is_first_report = True

        for report in reports:
            if len(report) < 3:
                continue
            # Index 0: report-ID byte (strip it)
            # Index 1: len byte — number of data bytes in this chunk
            # Index 2: flags byte
            data_len = report[1]
            flags = report[2]

            # T-03-01: mid-stream FLAG_FIRST reset detection
            if (flags & FLAG_FIRST) and not is_first_report:
                raise ValueError(
                    "Unexpected FLAG_FIRST mid-stream — previous message was not "
                    "completed. Session state may be corrupted."
                )

            is_first_report = False

            # Data bytes start at index 3
            chunk = report[3 : 3 + data_len]
            body.extend(chunk)
            if flags & FLAG_LAST:
                break

        # Strip the 8-byte trailer from the accumulated body
        if len(body) < TRAILER_SIZE:
            return (0, b"")

        trailer = bytes(body[-TRAILER_SIZE:])
        payload = bytes(body[: len(body) - TRAILER_SIZE])

        # First 4 bytes of trailer = message_type uint32 LE
        message_type = struct.unpack("<I", trailer[:4])[0]

        # Decompress if gzip magic bytes present (magic bytes 0x1f 0x8b)
        if payload[:2] == b"\x1f\x8b":
            payload = gzip.decompress(payload)

        return (message_type, payload)

    @staticmethod
    def decode_single_report(report: bytes) -> dict:
        """Parse one 129-byte report into a structured dict.

        Used by the RX thread to accumulate reports incrementally without
        buffering full report lists.

        Args:
            report: A single 129-byte HID input report.

        Returns:
            Dict with keys:
                report_id  (int): The report-ID byte (index 0).
                data_len   (int): Number of valid data bytes in this chunk.
                flags      (int): Raw flags byte.
                data      (bytes): The actual data bytes (data_len bytes).
                is_first  (bool): True if FLAG_FIRST is set.
                is_last   (bool): True if FLAG_LAST is set.
        """
        if len(report) < 3:
            return {
                "report_id": 0,
                "data_len": 0,
                "flags": 0,
                "data": b"",
                "is_first": False,
                "is_last": False,
            }

        report_id = report[0]
        data_len = report[1]
        flags = report[2]
        data = bytes(report[3 : 3 + data_len])

        return {
            "report_id": report_id,
            "data_len": data_len,
            "flags": flags,
            "data": data,
            "is_first": bool(flags & FLAG_FIRST),
            "is_last": bool(flags & FLAG_LAST),
        }
