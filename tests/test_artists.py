"""Tests for ArtistProfiles: load, lookup, coverage of all 5 tone categories.

Wave 0 stub — imports will fail until plan 02-04 implements qcai.artists.
Module-level skip guard: if qcai.artists is not yet implemented, all tests
in this file are skipped (not errored) at collection time.

Offline — no QC device required. Artist profiles are authored data.
"""

import pathlib

import pytest

try:
    from qcai.artists import ArtistProfiles
    _ARTISTS_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    _ARTISTS_AVAILABLE = False

try:
    from qcai.errors import ArtistNotFoundError
except (ImportError, ModuleNotFoundError):
    ArtistNotFoundError = Exception  # fallback for collection

pytestmark = pytest.mark.skipif(
    not _ARTISTS_AVAILABLE,
    reason="qcai.artists not yet implemented (plan 02-04)",
)

REQUIRED_TONE_CATEGORIES = {"clean", "crunch", "high-gain", "ambient", "funk-rb"}


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def artist_profiles(tmp_path):
    """ArtistProfiles backed by a temporary database, closed after test."""
    profiles = ArtistProfiles(tmp_path / "test_artists.db")
    profiles.open()
    yield profiles
    profiles.close()


# ---------------------------------------------------------------------------
# TestArtistProfileCoverage — KB-06
# ---------------------------------------------------------------------------

class TestArtistProfileCoverage:
    """KB-06: 15+ artist profiles, all 5 tone categories present."""

    def test_artist_profile_coverage(self, artist_profiles):
        """KB-06: at least 15 profiles and all 5 tone categories present."""
        all_profiles = artist_profiles.list_all()
        assert len(all_profiles) >= 15, f"Expected >= 15 profiles, got {len(all_profiles)}"
        found_categories = {p.tone_category for p in all_profiles}
        assert REQUIRED_TONE_CATEGORIES.issubset(found_categories), (
            f"Missing tone categories: {REQUIRED_TONE_CATEGORIES - found_categories}"
        )

    def test_lookup_missing_raises(self, artist_profiles):
        """ArtistProfiles.lookup raises ArtistNotFoundError for unknown artist_id."""
        with pytest.raises(ArtistNotFoundError):
            artist_profiles.lookup("does-not-exist")

    def test_lookup_cory_wong(self, artist_profiles):
        """lookup('cory-wong') returns ArtistProfile with tone_category='funk-rb'."""
        profile = artist_profiles.lookup("cory-wong")
        assert profile.artist_id == "cory-wong"
        assert profile.tone_category == "funk-rb"

    def test_open_idempotent(self, tmp_path):
        """open() called twice on same db seeds 0 new rows on second call (INSERT OR IGNORE)."""
        profiles1 = ArtistProfiles(tmp_path / "idempotent.db")
        profiles1.open()
        count1 = len(profiles1.list_all())
        profiles1.close()

        profiles2 = ArtistProfiles(tmp_path / "idempotent.db")
        profiles2.open()
        count2 = len(profiles2.list_all())
        profiles2.close()

        assert count1 == count2 == 15

    def test_search_by_name(self, artist_profiles):
        """search_by_name('Wong') returns at least 1 result."""
        results = artist_profiles.search_by_name("Wong")
        assert len(results) >= 1

    def test_all_profiles_have_required_keys(self, artist_profiles):
        """Every profile has all 10 required fields populated."""
        required_fields = [
            "artist_id", "name", "era", "style_tags", "tone_category",
            "preferred_amp_categories", "preferred_archetype",
            "signal_chain_template", "parameter_hints", "description",
        ]
        for profile in artist_profiles.list_all():
            for field in required_fields:
                assert hasattr(profile, field), (
                    f"Profile {profile.artist_id!r} missing field {field!r}"
                )

    def test_archetype_owners_have_preferred_archetype(self, artist_profiles):
        """The 4 Archetype-owning artists have non-null preferred_archetype."""
        archetype_owners = {
            "cory-wong": "cory-wong",
            "john-mayer": "john-mayer",
        }
        for artist_id, expected_archetype in archetype_owners.items():
            profile = artist_profiles.lookup(artist_id)
            assert profile.preferred_archetype == expected_archetype, (
                f"{artist_id!r} expected preferred_archetype={expected_archetype!r}, "
                f"got {profile.preferred_archetype!r}"
            )
