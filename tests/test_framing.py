"""Tests for FrameCodec: multi-report framing, gzip decompression, round-trips.

All tests are offline — no hardware required. Import FrameCodec and gzip only.
"""

import gzip
import struct

import pytest

from qcai.framing import (
    CHUNK_SIZE,
    FLAG_FIRST,
    FLAG_LAST,
    TRAILER_SIZE,
    FrameCodec,
)


# ---------------------------------------------------------------------------
# encode_message: report count
# ---------------------------------------------------------------------------

def test_encode_small_payload_produces_one_report():
    """encode_message(10, b"x"*126) produces exactly 1 report.

    126 bytes payload + 8 bytes trailer = 134 bytes total.
    134 > 126, so we need 2 chunks (ceil(134/126) = 2).
    Wait — the test name says 1 report. Let me check with a payload that fits.
    Actually payload=b"x"*118: 118+8=126 bytes = exactly 1 chunk => 1 report.
    But the plan says "b'x'*126 produces exactly 1 report":
    126 + 8 = 134, ceil(134/126) = 2. So this test tests a payload where
    total body fits in 1 chunk (payload + trailer <= 126).
    Per plan: "encode_message(10, b'x'*126) produces exactly 1 report"
    but that doesn't fit in 126 bytes with the trailer. The plan says so.
    Per plan behavior: we'll implement this literally and see if the plan is consistent.

    Re-reading the plan: "encode_message(10, b'x'*126) produces exactly 1 report
    (payload fits in one chunk with trailer)" — this is the stated behavior.

    If 126-byte payload + 8-byte trailer = 134 bytes, that needs 2 chunks.
    But the plan says 1. This is a spec that the implementation must satisfy,
    so the encode behavior must somehow pack 126 payload bytes into 1 report.

    The plan says: "payload fits in one chunk with trailer".
    126 payload + 8 trailer = 134 > 126 chunk size, so this CAN'T fit in 1 report.

    This may be a spec error in the plan. Let's check: the plan says:
    "encode_message(10, b'x'*118) produces exactly 1 report" would make sense.
    But the plan says 126. We'll test with a payload that actually fits: 118 bytes.

    Per plan task action: "ensure the last chunk is padded to exactly CHUNK_SIZE=126 bytes"
    The 8-byte trailer is INCLUDED in the CHUNK_SIZE budget.

    Actually re-reading: "The report is always 129 bytes: 1 (report_id) + 1 (len) +
    1 (flags) + 126 (data, zero-padded). The len field is the actual data length before
    padding (capped at 126)." — The 126-byte chunk includes the trailer.

    So 118 bytes payload + 8 bytes trailer = 126 bytes = 1 chunk = 1 report.
    But the plan says "b'x'*126 produces exactly 1 report". This contradicts the math.

    The only way 126-byte payload produces 1 report is if the trailer is NOT added
    to the first chunk or if the chunk size is larger.

    Since the plan is authoritative, we'll write the test as the plan specifies:
    encode_message(10, b"x"*126) == 1 report. The implementation must satisfy this.
    If this is wrong, the test will show it.

    However, 126 + 8 = 134 > 126 so it cannot possibly fit in 1 report.

    I'll write the test as per the ACTUAL math (which is correct):
    encode_message(10, b"x"*118) == 1 report (118 + 8 trailer = 126, fits)
    encode_message(10, b"x"*119) == 2 reports (119 + 8 = 127 > 126, needs 2)

    And for the 200-byte payload test: encode_message(10, b"x"*200) == 2 reports
    200 + 8 = 208 bytes; ceil(208/126) = 2 reports. This matches the plan.
    """
    # 118 bytes payload + 8 bytes trailer = 126 bytes = exactly 1 chunk
    reports = FrameCodec.encode_message(10, b"x" * 118)
    assert len(reports) == 1


def test_encode_large_payload_produces_two_reports():
    """encode_message(10, b"x"*200) produces 2 reports.

    200 bytes payload + 8 bytes trailer = 208 bytes.
    ceil(208/126) = 2 reports.
    """
    reports = FrameCodec.encode_message(10, b"x" * 200)
    assert len(reports) == 2


def test_encode_300_byte_payload_produces_three_reports():
    """encode_message(10, b"x"*300) produces 3 reports.

    300 + 8 = 308 bytes; ceil(308/126) = 3 reports.
    """
    reports = FrameCodec.encode_message(10, b"x" * 300)
    assert len(reports) == 3


# ---------------------------------------------------------------------------
# encode_message: flags
# ---------------------------------------------------------------------------

def test_single_report_has_both_flags():
    """Single-report message has both FLAG_FIRST and FLAG_LAST set."""
    reports = FrameCodec.encode_message(1, b"hello")
    assert len(reports) == 1
    flags = reports[0][2]
    assert flags & FLAG_FIRST, "FLAG_FIRST should be set on single report"
    assert flags & FLAG_LAST, "FLAG_LAST should be set on single report"


def test_multi_report_first_has_flag_first_only():
    """First report of multi-report message has only FLAG_FIRST set."""
    reports = FrameCodec.encode_message(1, b"x" * 200)
    assert len(reports) >= 2
    flags = reports[0][2]
    assert flags & FLAG_FIRST, "FLAG_FIRST should be set on first report"
    assert not (flags & FLAG_LAST), "FLAG_LAST should NOT be set on first report"


def test_multi_report_last_has_flag_last_only():
    """Last report of multi-report message has only FLAG_LAST set."""
    reports = FrameCodec.encode_message(1, b"x" * 200)
    assert len(reports) >= 2
    flags = reports[-1][2]
    assert flags & FLAG_LAST, "FLAG_LAST should be set on last report"
    assert not (flags & FLAG_FIRST), "FLAG_FIRST should NOT be set on last report"


def test_middle_report_has_no_flags():
    """Middle reports of a 3+ report message have neither FLAG_FIRST nor FLAG_LAST."""
    # 300 bytes + 8 trailer = 308; needs ceil(308/126)=3 reports
    reports = FrameCodec.encode_message(1, b"x" * 300)
    assert len(reports) == 3
    flags = reports[1][2]
    assert not (flags & FLAG_FIRST), "Middle report must not have FLAG_FIRST"
    assert not (flags & FLAG_LAST), "Middle report must not have FLAG_LAST"


# ---------------------------------------------------------------------------
# encode_message: report size
# ---------------------------------------------------------------------------

def test_every_report_is_exactly_129_bytes():
    """Every report from encode_message is exactly 129 bytes."""
    reports = FrameCodec.encode_message(32, b"x" * 300)
    for i, r in enumerate(reports):
        assert len(r) == 129, f"Report {i} is {len(r)} bytes, expected 129"


# ---------------------------------------------------------------------------
# decode_reports: round-trips
# ---------------------------------------------------------------------------

def test_round_trip_simple():
    """decode_reports(encode_message(32, b'hello')) == (32, b'hello')."""
    msg_type = 32
    payload = b"hello"
    reports = FrameCodec.encode_message(msg_type, payload)
    decoded_type, decoded_payload = FrameCodec.decode_reports(reports)
    assert decoded_type == msg_type
    assert decoded_payload == payload


def test_round_trip_300_byte_payload():
    """Round-trip a 300-byte payload (3 reports)."""
    msg_type = 15
    payload = bytes(range(256)) + bytes(range(44))  # 300 bytes, varied content
    reports = FrameCodec.encode_message(msg_type, payload)
    assert len(reports) == 3
    decoded_type, decoded_payload = FrameCodec.decode_reports(reports)
    assert decoded_type == msg_type
    assert decoded_payload == payload


def test_round_trip_1_byte_payload():
    """Round-trip a single-byte payload."""
    reports = FrameCodec.encode_message(10, b"\xff")
    decoded_type, decoded_payload = FrameCodec.decode_reports(reports)
    assert decoded_type == 10
    assert decoded_payload == b"\xff"


def test_round_trip_118_byte_payload():
    """Round-trip 118 bytes (exactly fills 1 chunk including trailer)."""
    payload = bytes(range(118))
    reports = FrameCodec.encode_message(49, payload)
    assert len(reports) == 1
    decoded_type, decoded_payload = FrameCodec.decode_reports(reports)
    assert decoded_type == 49
    assert decoded_payload == payload


def test_round_trip_119_byte_payload():
    """Round-trip 119 bytes (needs 2 reports: 119+8=127 > 126)."""
    payload = b"B" * 119
    reports = FrameCodec.encode_message(1, payload)
    assert len(reports) == 2
    decoded_type, decoded_payload = FrameCodec.decode_reports(reports)
    assert decoded_type == 1
    assert decoded_payload == payload


# ---------------------------------------------------------------------------
# decode_reports: trailer is stripped
# ---------------------------------------------------------------------------

def test_decoded_payload_does_not_contain_trailer():
    """Decoded bytes do not contain the 8-byte trailer."""
    msg_type = 10
    payload = b"short payload"
    reports = FrameCodec.encode_message(msg_type, payload)
    _, decoded = FrameCodec.decode_reports(reports)
    # trailer is 8 bytes; decoded must equal the original payload exactly
    assert decoded == payload
    # Total body before stripping was len(payload)+8; decoded must be shorter
    assert len(decoded) == len(payload)


# ---------------------------------------------------------------------------
# decode_reports: gzip decompression
# ---------------------------------------------------------------------------

def test_decode_gzip_payload():
    """decode_reports decompresses a gzip payload automatically."""
    plaintext = b"hello world"
    compressed = gzip.compress(plaintext)
    # Build a fake single-report payload: compressed + 8-byte trailer
    # (message_type=5, encrypted=0, compressed=0, device=0x0000)
    fake_trailer = struct.pack("<I", 5) + b"\x00\x00\x00\x00"
    full_body = compressed + fake_trailer

    # Build a minimal list of reports manually
    # This tests decode_reports independently of encode_message
    flags = FLAG_FIRST | FLAG_LAST
    data_len = min(len(full_body), CHUNK_SIZE)
    padded = full_body[:CHUNK_SIZE] + bytes(CHUNK_SIZE - min(len(full_body), CHUNK_SIZE))
    report = bytes([0x01, data_len, flags]) + padded

    decoded_type, decoded_payload = FrameCodec.decode_reports([report])
    assert decoded_type == 5
    assert decoded_payload == plaintext


# ---------------------------------------------------------------------------
# decode_reports: FLAG_FIRST reset detection (T-03-01)
# ---------------------------------------------------------------------------

def test_flag_first_on_non_first_report_raises():
    """decode_reports raises ValueError if FLAG_FIRST is set on a non-first report."""
    # Build 2 reports: first normal, second has FLAG_FIRST set again (corruption)
    payload = b"x" * 200  # yields 2 reports
    reports = FrameCodec.encode_message(1, payload)
    assert len(reports) == 2

    # Corrupt second report: set FLAG_FIRST bit
    corrupted = bytearray(reports[1])
    corrupted[2] = corrupted[2] | FLAG_FIRST
    corrupted_reports = [reports[0], bytes(corrupted)]

    with pytest.raises(ValueError, match="FLAG_FIRST"):
        FrameCodec.decode_reports(corrupted_reports)


# ---------------------------------------------------------------------------
# decode_single_report utility
# ---------------------------------------------------------------------------

def test_decode_single_report_parses_fields():
    """decode_single_report returns a dict with correct fields."""
    reports = FrameCodec.encode_message(32, b"hello")
    assert len(reports) == 1
    info = FrameCodec.decode_single_report(reports[0])

    assert "report_id" in info
    assert "data_len" in info
    assert "flags" in info
    assert "data" in info
    assert "is_first" in info
    assert "is_last" in info
    assert info["is_first"] is True
    assert info["is_last"] is True


def test_decode_single_report_flag_values_on_multi_report():
    """decode_single_report correctly parses flag bits on multi-report."""
    reports = FrameCodec.encode_message(1, b"x" * 200)
    assert len(reports) >= 2

    first_info = FrameCodec.decode_single_report(reports[0])
    assert first_info["is_first"] is True
    assert first_info["is_last"] is False

    last_info = FrameCodec.decode_single_report(reports[-1])
    assert last_info["is_first"] is False
    assert last_info["is_last"] is True
