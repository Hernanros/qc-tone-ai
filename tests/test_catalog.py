"""Tests for BlockCatalog: seed_if_needed, lookup, FTS5 search, Archetype coverage.

Wave 0 stub — imports will fail until plan 02-03 implements qcai.catalog.
Module-level skip guard: if qcai.catalog is not yet implemented, all tests
in this file are skipped (not errored) at collection time.

Offline tests — no QC device required. Uses model_repo_mini.xml fixture bytes.
"""

import gzip
import io
import pathlib
import tarfile

import pytest

try:
    from qcai.catalog import BlockCatalog
    _CATALOG_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    _CATALOG_AVAILABLE = False

from qcai.errors import BlockNotFoundError

pytestmark = pytest.mark.skipif(
    not _CATALOG_AVAILABLE,
    reason="qcai.catalog not yet implemented (plan 02-03)",
)


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mini_payload():
    """Load model_repo_mini.xml and wrap in gzip+tar bytes.

    Produces bytes matching the gzip+tar(ModelRepo.xml) format that
    catalog_parser.parse_model_repo_payload() will decompress.
    """
    xml_path = pathlib.Path(__file__).parent / "fixtures" / "model_repo_mini.xml"
    xml_bytes = xml_path.read_bytes()

    # Build a gzip-compressed tar archive with one member: ModelRepo.xml
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo(name="ModelRepo.xml")
        info.size = len(xml_bytes)
        tf.addfile(info, io.BytesIO(xml_bytes))

    return buf.getvalue()


@pytest.fixture
def tmp_catalog(tmp_path):
    """BlockCatalog backed by a temporary file, closed after test."""
    catalog = BlockCatalog(tmp_path / "test_knowledge.db")
    catalog.open()
    yield catalog
    catalog.close()


@pytest.fixture
def seeded_catalog(tmp_catalog, mini_payload):
    """BlockCatalog that has been seeded with the mini fixture payload."""
    tmp_catalog.seed_if_needed(mini_payload, "4.1.0-test")
    return tmp_catalog


# ---------------------------------------------------------------------------
# TestCatalogSeed — KB-01: idempotent seeding
# ---------------------------------------------------------------------------

class TestCatalogSeed:
    """BlockCatalog.seed_if_needed: first run seeds, second run skips."""

    def test_seed_idempotent(self, tmp_catalog, mini_payload):
        """KB-01: first call seeds; second call with same fw_version is a no-op."""
        seeded = tmp_catalog.seed_if_needed(mini_payload, "4.1.0-test")
        assert seeded is True
        seeded_again = tmp_catalog.seed_if_needed(mini_payload, "4.1.0-test")
        assert seeded_again is False

    def test_lookup_by_category_amp(self, seeded_catalog):
        """KB-01: FTS5 lookup_by_category('amp') returns results after seed."""
        results = seeded_catalog.lookup_by_category("amp")
        assert len(results) > 0


# ---------------------------------------------------------------------------
# TestCatalogLookup — typed-error contract
# ---------------------------------------------------------------------------

class TestCatalogLookup:
    """BlockCatalog typed-error contract: lookup missing hash raises, never None."""

    def test_lookup_missing_hash_raises(self, seeded_catalog):
        """Missing block_hash raises BlockNotFoundError, not None or KeyError."""
        with pytest.raises(BlockNotFoundError):
            seeded_catalog.lookup_by_hash(0xDEADBEEF)


# ---------------------------------------------------------------------------
# TestArchetypeBlocks — KB-02 through KB-05
# ---------------------------------------------------------------------------

class TestArchetypeBlocks:
    """Archetype plugin blocks appear in catalog with correct is_archetype flag."""

    def test_archetype_cory_wong(self, seeded_catalog):
        """KB-02: Cory Wong block present in catalog; is_archetype=True."""
        pytest.skip("catalog not yet implemented — waiting for plan 02-03")

    def test_archetype_tim_henson(self, seeded_catalog):
        """KB-03: Tim Henson block present in catalog; is_archetype=True."""
        pytest.skip("catalog not yet implemented — waiting for plan 02-03")

    def test_archetype_plini(self, seeded_catalog):
        """KB-04: Plini block present in catalog; is_archetype=True."""
        pytest.skip("catalog not yet implemented — waiting for plan 02-03")

    def test_archetype_john_mayer(self, seeded_catalog):
        """KB-05: John Mayer block present in catalog; is_archetype=True."""
        pytest.skip("catalog not yet implemented — waiting for plan 02-03")
