"""Tests for catalog_parser: XML parsing, clone resolution, symbolic bounds.

Wave 0 stub — imports will fail until plan 02-02 implements qcai.catalog_parser.
Module-level skip guard: if qcai.catalog_parser is not yet implemented, all tests
in this file are skipped (not errored) at collection time.

Offline — no QC device required. Uses model_repo_mini.xml fixture bytes.
"""

import gzip
import io
import pathlib
import tarfile

import pytest

try:
    from qcai.catalog_parser import parse_model_repo_payload
    _PARSER_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    _PARSER_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not _PARSER_AVAILABLE,
    reason="qcai.catalog_parser not yet implemented (plan 02-02)",
)


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def _wrap_xml_as_payload(xml_bytes: bytes) -> bytes:
    """Wrap raw XML bytes in a gzip+tar archive (the format catalog_parser expects)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo(name="ModelRepo.xml")
        info.size = len(xml_bytes)
        tf.addfile(info, io.BytesIO(xml_bytes))
    return buf.getvalue()


@pytest.fixture
def mini_payload_with_clones():
    """Mini payload: contains a parent cab and a child cab that clones it."""
    xml_path = pathlib.Path(__file__).parent / "fixtures" / "model_repo_mini.xml"
    return _wrap_xml_as_payload(xml_path.read_bytes())


@pytest.fixture
def mini_payload_with_symbolic_bounds():
    """Mini payload: contains a parameter with a MIN_EQ_DB symbolic bound."""
    xml_path = pathlib.Path(__file__).parent / "fixtures" / "model_repo_mini.xml"
    return _wrap_xml_as_payload(xml_path.read_bytes())


# ---------------------------------------------------------------------------
# TestCloneResolution — clone inheritance produces correct parameter lists
# ---------------------------------------------------------------------------

class TestCloneResolution:
    """Two-pass clone resolution produces correct parameter lists."""

    def test_clone_resolution(self, mini_payload_with_clones):
        """KB-01: child model inherits parent params via clone resolution."""
        pytest.skip("catalog_parser not yet implemented — waiting for plan 02-02")


# ---------------------------------------------------------------------------
# TestSymbolicBounds — symbolic parameter bounds stored as NULL
# ---------------------------------------------------------------------------

class TestSymbolicBounds:
    """Symbolic parameter bounds stored as NULL min_val, not ValueError."""

    def test_symbolic_bounds_stored_as_null(self, mini_payload_with_symbolic_bounds):
        """KB-01: MIN_EQ_DB becomes symbolic_min='MIN_EQ_DB', min_val=None."""
        pytest.skip("catalog_parser not yet implemented — waiting for plan 02-02")
