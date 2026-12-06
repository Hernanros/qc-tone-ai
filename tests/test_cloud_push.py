"""Tests for cloud preset push to Quad Cortex device.

`qc push` reads a downloaded .pb file and writes it to the QC via SessionManager.
Wave 3 integrates CloudBrowser, CloudLibrary, and SessionManager for the full
cloud-to-device roundtrip.
"""
from __future__ import annotations

import pytest

from qcai.cloud_models import CloudPreset


@pytest.mark.skip(reason="Wave 3 implements qc push for cloud preset files")
def test_push_preset_roundtrip():
    """qc push <path> sends cloud preset binary to QC device slot."""
    p = CloudPreset(id="x", name="Plexi", author="a", item_type="preset", local_path="/tmp/plexi.pb")
    assert p.local_path == "/tmp/plexi.pb"
