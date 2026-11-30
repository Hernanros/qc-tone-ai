"""Tests for catalog_parser: XML parsing, clone resolution, symbolic bounds.

Offline — no QC device required. Uses model_repo_mini.xml fixture bytes.
"""

import io
import pathlib
import tarfile

import pytest

from qcai.catalog_parser import parse_model_repo_payload
from qcai.errors import CatalogParseError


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


@pytest.fixture
def mini_payload():
    """Full mini payload wrapping model_repo_mini.xml."""
    xml_path = pathlib.Path(__file__).parent / "fixtures" / "model_repo_mini.xml"
    return _wrap_xml_as_payload(xml_path.read_bytes())


# ---------------------------------------------------------------------------
# TestCloneResolution — clone inheritance produces correct parameter lists
# ---------------------------------------------------------------------------

class TestCloneResolution:
    """Two-pass clone resolution produces correct parameter lists."""

    def test_clone_resolution(self, mini_payload_with_clones):
        """KB-01: child model inherits parent params via clone resolution."""
        entries = parse_model_repo_payload(mini_payload_with_clones)
        child = next(e for e in entries if e.name == "Cab Child Clone")
        # Child clones parent (2001) which has 3 params; child only overrides index 0.
        # After clone resolution the child must have all 3 params (not just 1).
        assert len(child.params) == 3, (
            f"Clone resolution must inherit parent params; got {len(child.params)}"
        )

    def test_child_param_override(self, mini_payload_with_clones):
        """KB-01: child model overrides specific parent param values."""
        entries = parse_model_repo_payload(mini_payload_with_clones)
        child = next(e for e in entries if e.name == "Cab Child Clone")
        room_level = next(p for p in child.params if p.param_name == "Room Level")
        # Child overrides Room Level default to 0.5 (parent has 0.0)
        assert room_level.default_val == 0.5, (
            f"Child Room Level default must be 0.5 (overridden); got {room_level.default_val}"
        )

    def test_parent_params_intact(self, mini_payload_with_clones):
        """KB-01: parent model params are not affected by clone resolution."""
        entries = parse_model_repo_payload(mini_payload_with_clones)
        parent = next(e for e in entries if e.name == "Cab Parent")
        assert len(parent.params) == 3
        room_level = next(p for p in parent.params if p.param_name == "Room Level")
        assert room_level.default_val == 0.0, "Parent default must be 0.0 (unchanged)"


# ---------------------------------------------------------------------------
# TestSymbolicBounds — symbolic parameter bounds stored as NULL
# ---------------------------------------------------------------------------

class TestSymbolicBounds:
    """Symbolic parameter bounds stored as NULL min_val, not ValueError."""

    def test_symbolic_bounds_stored_as_null(self, mini_payload_with_symbolic_bounds):
        """KB-01: MIN_EQ_DB becomes symbolic_min='MIN_EQ_DB', min_val=None."""
        entries = parse_model_repo_payload(mini_payload_with_symbolic_bounds)
        sym_param = next(
            p for e in entries for p in e.params if p.symbolic_min is not None
        )
        assert sym_param.min_val is None
        assert sym_param.symbolic_min == "MIN_EQ_DB"

    def test_numeric_bounds_stored_as_float(self, mini_payload_with_symbolic_bounds):
        """Numeric min/max are stored as float, not symbolic."""
        entries = parse_model_repo_payload(mini_payload_with_symbolic_bounds)
        amp = next(e for e in entries if e.name == "Test Clean Amp")
        gain = next(p for p in amp.params if p.param_name == "Gain")
        assert gain.min_val == 0.0
        assert gain.max_val == 1.0
        assert gain.symbolic_min is None
        assert gain.symbolic_max is None


# ---------------------------------------------------------------------------
# TestArchetypeDetection — Archetype blocks produce is_archetype=True
# ---------------------------------------------------------------------------

class TestArchetypeDetection:
    """Archetype block names produce is_archetype=True with correct plugin slug."""

    def test_cory_wong_detected(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        entry = next(e for e in entries if "Cory Wong" in e.name)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "cory-wong"

    def test_tim_henson_detected(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        entry = next(e for e in entries if "Tim Henson" in e.name)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "tim-henson"

    def test_plini_detected(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        entry = next(e for e in entries if "Plini" in e.name)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "plini"

    def test_john_mayer_detected(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        entry = next(e for e in entries if "John Mayer" in e.name)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "john-mayer"

    def test_non_archetype_not_flagged(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        entry = next(e for e in entries if e.name == "Test Clean Amp")
        assert entry.is_archetype is False
        assert entry.archetype_plugin is None


# ---------------------------------------------------------------------------
# TestErrorHandling — malformed input raises CatalogParseError
# ---------------------------------------------------------------------------

class TestErrorHandling:
    """CatalogParseError raised for bad input, not unhandled exceptions."""

    def test_malformed_xml_raises_catalog_parse_error(self):
        """Garbage bytes raise CatalogParseError (not ET.ParseError or OSError)."""
        with pytest.raises(CatalogParseError):
            parse_model_repo_payload(b"not xml garbage")

    def test_oversized_payload_raises_before_parse(self):
        """Payload > 2 MB raises CatalogParseError before attempting parse."""
        with pytest.raises(CatalogParseError, match="too large"):
            parse_model_repo_payload(bytes(3_000_001))


# ---------------------------------------------------------------------------
# TestFullParse — parse_model_repo_payload end-to-end
# ---------------------------------------------------------------------------

class TestFullParse:
    """parse_model_repo_payload returns expected list of CatalogEntry objects."""

    def test_returns_list_of_entries(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        assert isinstance(entries, list)
        assert len(entries) >= 10, f"Expected >= 10 entries; got {len(entries)}"

    def test_all_entries_have_block_hash(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        for e in entries:
            assert isinstance(e.block_hash, int), f"block_hash must be int; got {type(e.block_hash)}"

    def test_all_entries_have_name(self, mini_payload):
        entries = parse_model_repo_payload(mini_payload)
        for e in entries:
            assert isinstance(e.name, str) and e.name, f"Entry must have non-empty name"
