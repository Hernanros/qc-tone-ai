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
        pytest.skip("qcai.artists not yet implemented — waiting for plan 02-04")

    def test_lookup_missing_raises(self, artist_profiles):
        """ArtistProfiles.lookup raises ArtistNotFoundError for unknown artist_id."""
        pytest.skip("qcai.artists not yet implemented — waiting for plan 02-04")
