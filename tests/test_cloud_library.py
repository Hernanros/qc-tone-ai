"""Tests for CloudLibrary.

CloudLibrary handles local file I/O for ~/.qcai/cloud/ (D-01, D-02).
Flat directory structure: presets/*.pb, captures/*.json.
"""
from __future__ import annotations

import pytest

from qcai.cloud_models import CloudPreset


@pytest.mark.skip(reason="Wave 2 implements CloudLibrary.save_preset")
def test_save_flat_structure():
    """CloudLibrary.save_preset() writes .pb to flat presets/ directory."""
    from qcai.cloud_library import CloudLibrary  # noqa: F401
    p = CloudPreset(id="x", name="Plexi", author="a", item_type="preset")
    assert p.id == "x"
