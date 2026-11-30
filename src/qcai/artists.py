"""ArtistProfiles: SQLite-backed manager for artist tone profile data.

Loads 15 built-in artist profiles from the bundled artists.json at import time
and seeds them into a SQLite artists table on first open(). All built-in profiles
are inserted with INSERT OR IGNORE so open() is fully idempotent.

No external dependencies — stdlib only: json, logging, pathlib, sqlite3.
"""

import json
import logging
import pathlib
import sqlite3

from qcai.errors import ArtistNotFoundError
from qcai.models import ArtistProfile

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level: load built-in artist data at import time
# ---------------------------------------------------------------------------

_DATA_FILE = pathlib.Path(__file__).parent / "data" / "artists.json"
_BUILT_IN_ARTISTS: list[dict] = json.loads(_DATA_FILE.read_text())


# ---------------------------------------------------------------------------
# ArtistProfiles manager
# ---------------------------------------------------------------------------

class ArtistProfiles:
    """Stateful SQLite-backed manager for artist tone profiles.

    Usage::

        profiles = ArtistProfiles(db_path)
        profiles.open()
        try:
            artist = profiles.lookup("cory-wong")
        finally:
            profiles.close()

    open() is idempotent — calling it twice on the same database will not
    duplicate rows because all inserts use INSERT OR IGNORE.
    """

    def __init__(self, db_path: pathlib.Path) -> None:
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def open(self) -> None:
        """Connect to the database, create schema, and seed built-in profiles."""
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()
        self._seed_built_in_profiles()

    def close(self) -> None:
        """Close the database connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # ------------------------------------------------------------------
    # Public query API
    # ------------------------------------------------------------------

    def lookup(self, artist_id: str) -> ArtistProfile:
        """Return the ArtistProfile for the given artist_id.

        Raises:
            ArtistNotFoundError: If no artist with that artist_id exists.
        """
        row = self._conn.execute(
            "SELECT * FROM artists WHERE artist_id = ?",
            (artist_id,),
        ).fetchone()
        if row is None:
            raise ArtistNotFoundError(f"Artist {artist_id!r} not found in catalog")
        return ArtistProfile(**json.loads(row["style_json"]))

    def search_by_name(self, partial: str) -> list[ArtistProfile]:
        """Return profiles whose name contains *partial* (case-insensitive LIKE).

        Returns an empty list if no matches.
        """
        rows = self._conn.execute(
            "SELECT * FROM artists WHERE name LIKE ? ORDER BY name",
            (f"%{partial}%",),
        ).fetchall()
        return [ArtistProfile(**json.loads(r["style_json"])) for r in rows]

    def list_all(self) -> list[ArtistProfile]:
        """Return all artist profiles ordered by name."""
        rows = self._conn.execute(
            "SELECT * FROM artists ORDER BY name",
        ).fetchall()
        return [ArtistProfile(**json.loads(r["style_json"])) for r in rows]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _ensure_schema(self) -> None:
        """Create the artists table if it does not exist."""
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS artists (
                artist_id  TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                style_json TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def _seed_built_in_profiles(self) -> None:
        """Insert the 15 built-in profiles with INSERT OR IGNORE (idempotent)."""
        inserted = 0
        for profile_dict in _BUILT_IN_ARTISTS:
            cursor = self._conn.execute(
                "INSERT OR IGNORE INTO artists (artist_id, name, style_json) VALUES (?, ?, ?)",
                (
                    profile_dict["artist_id"],
                    profile_dict["name"],
                    json.dumps(profile_dict),
                ),
            )
            inserted += cursor.rowcount
        self._conn.commit()
        logger.debug(
            "ArtistProfiles: seeded %d new profiles (%d built-in total)",
            inserted,
            len(_BUILT_IN_ARTISTS),
        )
