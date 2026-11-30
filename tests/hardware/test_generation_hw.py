"""Hardware tests for the Phase 3 AI generation pipeline.

These tests require a connected Quad Cortex device AND a valid ANTHROPIC_API_KEY.
They are skipped in CI and local runs unless HW_TESTS=1 is set.

Wave 0 scope: gated placeholder only.
Wave 3 (plan 03-04) adds real end-to-end hardware generation tests.
"""

import os

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("HW_TESTS") != "1",
    reason="Hardware tests require HW_TESTS=1 and connected QC device",
)


def test_hw_gated_placeholder():
    """Wave 0 placeholder — Wave 3 (plan 03-04) adds real hardware generation test."""
    assert True  # Wave 3 (plan 03-04) adds real hardware test
