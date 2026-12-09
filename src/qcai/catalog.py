"""BlockCatalog: stateful SQLite manager for the QC block knowledge base.

Seeds from live device ModelRepo payload (via catalog_parser), then answers
typed queries. All lookups raise typed errors (BlockNotFoundError) on miss —
never return None.

Usage:
    catalog = BlockCatalog(path / "knowledge.db")
    catalog.open()                                   # creates schema if needed
    catalog.seed_if_needed(payload_bytes, fw_version)
    entry = catalog.lookup_by_hash(0x12345678)
    results = catalog.search("clean")
    catalog.close()

Security (T-02-02): All INSERT/SELECT statements use tuple parameters
  cursor.execute(sql, (val, ...)) — never f-string or % SQL formatting.
  Verified by grep gate in plan acceptance criteria.
"""

import importlib.resources
import json
import logging
import pathlib
import sqlite3
from datetime import datetime, timezone

from qcai.catalog_parser import parse_model_repo_payload
from qcai.errors import BlockNotFoundError
from qcai.models import CatalogEntry, ParamSpec

logger = logging.getLogger(__name__)


class BlockCatalog:
    """Stateful SQLite manager for the QC block catalog.

    Lifecycle:
        1. __init__(db_path) — store path, conn is None
        2. open()            — connect, create schema (idempotent)
        3. seed_if_needed()  — seed from payload bytes if fw_version new
        4. lookup_*/search() — query methods
        5. close()           — disconnect; open() may be called again

    Thread safety: single-threaded use only. Do not share across threads.
    """

    def __init__(self, db_path: pathlib.Path) -> None:
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def open(self) -> None:
        """Connect to the SQLite database and create the schema if needed."""
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_schema()
        logger.debug("BlockCatalog: opened %s", self._db_path)

    def close(self) -> None:
        """Close the database connection. Sets _conn to None."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None
            logger.debug("BlockCatalog: closed")

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def _create_schema(self) -> None:
        """Create all tables and the FTS5 virtual table if they do not exist."""
        assert self._conn is not None

        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS catalog_meta (
                fw_version TEXT PRIMARY KEY,
                seeded_at  TEXT NOT NULL
            )
        """)

        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS blocks (
                block_hash            INTEGER PRIMARY KEY,
                name                  TEXT NOT NULL,
                category              TEXT NOT NULL,
                is_archetype          INTEGER NOT NULL DEFAULT 0,
                archetype_plugin      TEXT,
                fw_version            TEXT NOT NULL,
                simulates             TEXT,
                simulates_manufacturer TEXT
            )
        """)
        # Migrate existing databases that predate the simulates columns.
        for col in ("simulates", "simulates_manufacturer"):
            try:
                self._conn.execute(f"ALTER TABLE blocks ADD COLUMN {col} TEXT")
            except sqlite3.OperationalError:
                pass  # column already exists

        # Migrate existing databases: add `available` column and mark blocks
        # from unowned archetype plugins as unavailable so the LLM never picks them.
        try:
            self._conn.execute(
                "ALTER TABLE blocks ADD COLUMN available INTEGER NOT NULL DEFAULT 1"
            )
        except sqlite3.OperationalError:
            pass  # column already exists
        self._apply_availability_flags()

        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS block_params (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                block_hash   INTEGER NOT NULL REFERENCES blocks(block_hash),
                param_index  INTEGER NOT NULL,
                param_name   TEXT NOT NULL,
                min_val      REAL,
                max_val      REAL,
                default_val  REAL,
                unit         TEXT,
                param_type   TEXT,
                enum_values  TEXT,
                symbolic_min TEXT,
                symbolic_max TEXT
            )
        """)

        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS artists (
                artist_id  TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                style_json TEXT NOT NULL
            )
        """)

        # FTS5 virtual table — content=blocks means FTS mirrors the blocks table.
        # Must be rebuilt manually after INSERTs (see _rebuild_fts).
        self._conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS blocks_fts
            USING fts5(name, category, content=blocks, content_rowid=block_hash)
        """)

        self._conn.commit()
        logger.debug("BlockCatalog: schema ready")

    # Archetype plugins NOT owned by the user. Blocks whose names start with
    # these prefixes are marked available=0 so they are never selected by the LLM.
    # Owned archetypes (Plini, Cory Wong, Tim Henson, John Mayer) are excluded.
    _UNOWNED_ARCHETYPE_PREFIXES = (
        "Rabea ",
        "Nolly ",
        "Misha ",
        "Petrucci ",
        "Gojira ",
        "Victor Squid",
    )

    def _apply_availability_flags(self) -> None:
        """Mark blocks from unowned archetypes as available=0. Idempotent."""
        assert self._conn is not None
        for prefix in self._UNOWNED_ARCHETYPE_PREFIXES:
            self._conn.execute(
                "UPDATE blocks SET available = 0 WHERE name LIKE ? AND available != 0",
                (prefix + "%",),
            )
        self._conn.commit()

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------

    def seed_if_needed(self, payload: bytes, fw_version: str) -> bool:
        """Seed catalog from payload bytes if fw_version is not already seeded.

        Idempotent: a second call with the same fw_version returns False
        without re-writing the database.

        Args:
            payload: Raw ModelRepo payload bytes (gzip+tar wrapping ModelRepo.xml).
            fw_version: Firmware version string used as the idempotency key.

        Returns:
            True if seeding was performed; False if skipped (already current).
        """
        if self._is_current(fw_version):
            logger.debug(
                "BlockCatalog: catalog current for fw=%s — skipping seed", fw_version
            )
            return False

        entries = parse_model_repo_payload(payload)
        self._write_entries(entries, fw_version)
        self._enrich_simulates()
        self._rebuild_fts()
        logger.debug(
            "BlockCatalog: seed complete — %d entries written for fw=%s",
            len(entries),
            fw_version,
        )
        return True

    def _is_current(self, fw_version: str) -> bool:
        """Return True if fw_version already has a row in catalog_meta."""
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT 1 FROM catalog_meta WHERE fw_version = ?",
            (fw_version,),
        ).fetchone()
        return row is not None

    def _write_entries(self, entries: list, fw_version: str) -> None:
        """Write CatalogEntry list to blocks and block_params tables in one transaction.

        Security (T-02-02): all SQL uses tuple parameters — no f-strings or %
        formatting in SQL values.
        """
        assert self._conn is not None

        seeded_at = datetime.now(timezone.utc).isoformat()

        self._conn.execute(
            "INSERT OR REPLACE INTO catalog_meta (fw_version, seeded_at) VALUES (?, ?)",
            (fw_version, seeded_at),
        )

        for entry in entries:
            self._conn.execute(
                "INSERT OR REPLACE INTO blocks "
                "(block_hash, name, category, is_archetype, archetype_plugin, fw_version, "
                "simulates, simulates_manufacturer) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    int(entry.block_hash),
                    entry.name,
                    entry.category,
                    int(entry.is_archetype),
                    entry.archetype_plugin,
                    fw_version,
                    entry.simulates,
                    entry.simulates_manufacturer,
                ),
            )

            for param in entry.params:
                self._conn.execute(
                    "INSERT INTO block_params "
                    "(block_hash, param_index, param_name, min_val, max_val, "
                    "default_val, unit, param_type, enum_values, symbolic_min, symbolic_max) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        int(entry.block_hash),
                        param.param_index,
                        param.param_name,
                        param.min_val,
                        param.max_val,
                        param.default_val,
                        param.unit,
                        param.param_type,
                        ",".join(param.enum_values) if param.enum_values else None,
                        param.symbolic_min,
                        param.symbolic_max,
                    ),
                )

        self._conn.commit()

    def _rebuild_fts(self) -> None:
        """Rebuild the FTS5 content table index after seeding.

        FTS5 content=blocks tables are NOT auto-updated on INSERT; must
        be rebuilt manually (RESEARCH.md Pitfall 5 / Anti-Patterns).
        """
        assert self._conn is not None
        self._conn.execute("INSERT INTO blocks_fts(blocks_fts) VALUES('rebuild')")
        self._conn.commit()
        logger.debug("BlockCatalog: FTS5 index rebuilt")

    def _enrich_simulates(self) -> None:
        """Populate simulates/simulates_manufacturer from block_simulates.json.

        Does an exact-name match between catalog block names and the JSON keys,
        then bulk-UPDATEs only rows where the JSON has an entry. Rows with no
        match keep NULL (original design / no real-world counterpart).
        """
        assert self._conn is not None
        try:
            pkg = importlib.resources.files("qcai.data")
            raw = (pkg / "block_simulates.json").read_text(encoding="utf-8")
        except Exception:
            # Fall back to path-relative load for editable installs.
            data_dir = pathlib.Path(__file__).parent / "data"
            raw = (data_dir / "block_simulates.json").read_text(encoding="utf-8")

        mapping: dict = json.loads(raw)
        mapping.pop("_note", None)

        updates = [
            (entry["simulates"], entry["manufacturer"], name)
            for name, entry in mapping.items()
            if isinstance(entry, dict)
        ]
        self._conn.executemany(
            "UPDATE blocks SET simulates = ?, simulates_manufacturer = ? WHERE name = ?",
            updates,
        )
        matched = self._conn.execute(
            "SELECT COUNT(*) FROM blocks WHERE simulates IS NOT NULL"
        ).fetchone()[0]
        self._conn.commit()
        logger.debug(
            "BlockCatalog: simulates enrichment — %d/%d blocks matched", matched, len(updates)
        )

    # ------------------------------------------------------------------
    # Lookup / search
    # ------------------------------------------------------------------

    def _load_params(self, block_hash: int) -> list[ParamSpec]:
        """Load all ParamSpec rows for a given block_hash from block_params.

        Args:
            block_hash: The block's integer hash.

        Returns:
            list[ParamSpec] sorted by param_index; empty list if none stored.
        """
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT * FROM block_params WHERE block_hash = ? ORDER BY param_index",
            (int(block_hash),),
        ).fetchall()
        params = []
        for row in rows:
            enum_raw = row["enum_values"]
            enum_values = [v.strip() for v in enum_raw.split(",") if v.strip()] if enum_raw else []
            params.append(ParamSpec(
                param_index=row["param_index"],
                param_name=row["param_name"],
                min_val=row["min_val"],
                max_val=row["max_val"],
                default_val=row["default_val"],
                unit=row["unit"],
                param_type=row["param_type"] or "continuous",
                enum_values=enum_values,
                symbolic_min=row["symbolic_min"],
                symbolic_max=row["symbolic_max"],
            ))
        return params

    def _entry_with_params(self, row) -> CatalogEntry:
        """Build a CatalogEntry from a blocks row and load its params.

        Args:
            row: sqlite3.Row from the blocks table.

        Returns:
            CatalogEntry with params populated from block_params table.
        """
        entry = CatalogEntry.from_row(row)
        entry.params = self._load_params(entry.block_hash)
        return entry

    def lookup_by_hash(self, block_hash: int) -> CatalogEntry:
        """Look up a block by its uint32 model hash, including its params.

        Args:
            block_hash: Integer model hash (from BlockGraph.model_hash or XML id).

        Returns:
            CatalogEntry for the matching block, with params populated.

        Raises:
            BlockNotFoundError: If no block with this hash exists in the catalog.
        """
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT * FROM blocks WHERE block_hash = ?",
            (int(block_hash),),
        ).fetchone()
        if row is None:
            raise BlockNotFoundError(block_hash)
        return self._entry_with_params(row)

    def lookup_by_category(self, category: str) -> list[CatalogEntry]:
        """Return all blocks in a given category, ordered by name, with params.

        Args:
            category: Category string (e.g. "amp", "cab", "drive").

        Returns:
            list[CatalogEntry] with params populated — may be empty if category
            not in catalog.
        """
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT * FROM blocks WHERE category = ? AND available = 1 ORDER BY name",
            (category,),
        ).fetchall()
        return [self._entry_with_params(r) for r in rows]

    def search(self, query: str) -> list[CatalogEntry]:
        """Full-text search across block names and categories using FTS5.

        Args:
            query: FTS5 query string (e.g. "clean", "cory wong").

        Returns:
            list[CatalogEntry] with params populated — matching blocks; empty if
            no matches.
        """
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT b.* FROM blocks b "
            "JOIN blocks_fts f ON b.block_hash = f.rowid "
            "WHERE blocks_fts MATCH ? AND b.available = 1",
            (query,),
        ).fetchall()
        return [self._entry_with_params(r) for r in rows]

    def list_categories(self) -> list[str]:
        """Return distinct categories present in the catalog, ordered alphabetically.

        Returns:
            list[str] — category strings (e.g. ["amp", "cab", "delay", ...]).
        """
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT DISTINCT category FROM blocks ORDER BY category"
        ).fetchall()
        return [row[0] for row in rows]

    def iter_all(self):
        """Iterate over all blocks in the catalog, ordered by block_hash.

        Returns:
            Iterator[CatalogEntry] — all blocks without params (names, categories,
            and simulates fields populated). Params are omitted for performance —
            this method is used to build system prompt text, not to validate params.

        Note:
            Does not load params (no JOIN to block_params). For full CatalogEntry
            with params, use lookup_by_hash() on specific hashes.
        """
        assert self._conn is not None
        rows = self._conn.execute(
            "SELECT * FROM blocks ORDER BY block_hash"
        ).fetchall()
        for row in rows:
            yield CatalogEntry.from_row(row)
