"""Tests for qc search display format.

Covers CLI-02 — CliRunner regression test for search output format, numbered results,
and last_search.json persistence.

STRIDE mitigation T-05-10: tests patch qcai.cli._LAST_SEARCH_FILE to tmp_path so the
real ~/.qcai directory is never written.
"""
from __future__ import annotations

import json
import pathlib
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from qcai.cli import main
from qcai.cloud_models import CloudSearchResult


def test_search_displays_numbered_results(tmp_path: pathlib.Path) -> None:
    """qc search prints numbered results with name, stars, and persists last_search.json.

    Verifies CLI-02: search output format with two results, correct numbering,
    stars field visible, and last_search.json written to patched path.
    """
    last_search_path = tmp_path / "last_search.json"

    result1 = CloudSearchResult(
        id="p1",
        name="Plini Clean",
        author="plini",
        item_type="preset",
        stars=42,
        description="ambient",
    )
    result2 = CloudSearchResult(
        id="p2",
        name="Plini Crunch",
        author="plini",
        item_type="preset",
        stars=15,
        description="heavy",
    )

    runner = CliRunner()
    with patch("qcai.cli.CloudBrowser") as mock_cb_cls, \
         patch("qcai.cli._LAST_SEARCH_FILE", last_search_path):
        mock_browser = MagicMock()
        mock_cb_cls.return_value.__enter__.return_value = mock_browser
        mock_cb_cls.return_value.__exit__.return_value = False
        mock_browser.search.return_value = [result1, result2]
        result = runner.invoke(main, ["search", "plini"])

    assert result.exit_code == 0, (
        f"Expected exit 0, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    assert "[1] Plini Clean" in result.output, (
        f"Expected '[1] Plini Clean' in output; got {result.output!r}"
    )
    assert "Stars: 42" in result.output, (
        f"Expected 'Stars: 42' in output; got {result.output!r}"
    )
    assert last_search_path.exists(), "last_search.json must be written after search"
    data = json.loads(last_search_path.read_text(encoding="utf-8"))
    assert "Plini Clean" in str(data), (
        f"Expected 'Plini Clean' in persisted JSON; got {data!r}"
    )


def test_search_no_results() -> None:
    """qc search with no results prints 'No results found.' and exits 0."""
    runner = CliRunner()
    with patch("qcai.cli.CloudBrowser") as mock_cb_cls:
        mock_browser = MagicMock()
        mock_cb_cls.return_value.__enter__.return_value = mock_browser
        mock_cb_cls.return_value.__exit__.return_value = False
        mock_browser.search.return_value = []
        result = runner.invoke(main, ["search", "nothing"])

    assert result.exit_code == 0, (
        f"Expected exit 0, got {result.exit_code}.\nOutput: {result.output!r}"
    )
    assert "No results found." in result.output, (
        f"Expected 'No results found.' in output; got {result.output!r}"
    )
