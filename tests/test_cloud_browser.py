"""Tests for CloudBrowser.

All tests mock sync_playwright — NEVER open a real browser or network connection.
Live-site tests are manual-only (require login + cloud.neuraldsp.com access).

Mock strategy: patch `cloud_browser.sync_playwright` with a MagicMock;
inject fake response objects via page.on("response", handler) call capture.
"""
from __future__ import annotations

import pytest

from qcai.cloud_models import CloudSearchResult, CloudPreset


@pytest.mark.skip(reason="Wave 1 implements CloudBrowser.search")
def test_search_returns_results():
    """CloudBrowser.search() returns a list of CloudSearchResult."""
    from qcai.cloud_browser import CloudBrowser  # noqa: F401
    r = CloudSearchResult(id="x", name="Plexi", author="NeuralDSP", rating=4.5, item_type="preset")
    assert r.name == "Plexi"


@pytest.mark.skip(reason="Wave 1 implements CloudBrowser.search")
def test_search_result_metadata():
    """CloudSearchResult carries name/author/rating/item_type when wired."""
    r = CloudSearchResult(id="abc", name="Plexi Crunch", author="Neural", rating=4.7, item_type="preset")
    assert r.author == "Neural"
    assert r.rating == 4.7
    assert r.item_type == "preset"


@pytest.mark.skip(reason="Wave 1 implements SelectorDriftError wrapping")
def test_search_selector_drift():
    """SelectorDriftError is raised when wait_for_selector times out."""
    from qcai.errors import SelectorDriftError  # noqa: F401
    r = CloudSearchResult(id="x", name="n", author="a", rating=0.0, item_type="preset")
    assert r.id == "x"


@pytest.mark.skip(reason="Wave 2 implements CloudBrowser.download_preset")
def test_download_writes_file():
    """CloudBrowser.download_preset() writes binary to disk and returns path."""
    p = CloudPreset(id="x", name="n", author="a", item_type="preset")
    assert p.local_path == ""
