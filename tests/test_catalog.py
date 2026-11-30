"""Tests for BlockCatalog: seed_if_needed, lookup, FTS5 search, Archetype coverage.

Offline tests — no QC device required. Uses model_repo_mini.xml fixture bytes.
"""

import io
import pathlib
import tarfile

import pytest

from qcai.catalog import BlockCatalog
from qcai.errors import BlockNotFoundError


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
        # model_repo_mini.xml id=9001: "Cory Wong The Clean Machine"
        entry = seeded_catalog.lookup_by_hash(9001)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "cory-wong"

    def test_archetype_tim_henson(self, seeded_catalog):
        """KB-03: Tim Henson block present in catalog; is_archetype=True."""
        # model_repo_mini.xml id=9002: "Tim Henson Roses"
        entry = seeded_catalog.lookup_by_hash(9002)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "tim-henson"

    def test_archetype_plini(self, seeded_catalog):
        """KB-04: Plini block present in catalog; is_archetype=True."""
        # model_repo_mini.xml id=9003: "Plini Clean"
        entry = seeded_catalog.lookup_by_hash(9003)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "plini"

    def test_archetype_john_mayer(self, seeded_catalog):
        """KB-05: John Mayer block present in catalog; is_archetype=True."""
        # model_repo_mini.xml id=9004: "John Mayer Smooth Operator"
        entry = seeded_catalog.lookup_by_hash(9004)
        assert entry.is_archetype is True
        assert entry.archetype_plugin == "john-mayer"

    def test_fts_search_returns_results(self, seeded_catalog):
        """FTS5 search('clean') returns results after seed — blocks_fts rebuilt."""
        results = seeded_catalog.search("clean")
        assert len(results) > 0

    def test_list_categories_returns_categories(self, seeded_catalog):
        """list_categories() returns a non-empty list of category strings."""
        categories = seeded_catalog.list_categories()
        assert "amp" in categories
        assert len(categories) > 1

    def test_close_and_reopen(self, tmp_path, mini_payload):
        """close() sets _conn to None; open() again reconnects without error."""
        catalog = BlockCatalog(tmp_path / "reopen_test.db")
        catalog.open()
        catalog.seed_if_needed(mini_payload, "4.1.0-test")
        catalog.close()
        assert catalog._conn is None
        catalog.open()  # Should not raise
        results = catalog.lookup_by_category("amp")
        assert len(results) > 0
        catalog.close()
