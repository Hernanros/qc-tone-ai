# Phase 2: Knowledge Base - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 10 new/modified files
**Analogs found:** 10 / 10

---

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `src/qcai/catalog.py` | service | CRUD + batch (seed) | `src/qcai/session.py` | role-match (stateful manager, queue-drain pattern) |
| `src/qcai/catalog_parser.py` | utility | transform (bytes → list) | `src/qcai/codec.py` | exact (pure static transform, no I/O) |
| `src/qcai/artists.py` | service | CRUD | `src/qcai/catalog.py` (new sibling) | role-match; pattern from `session.py` |
| `src/qcai/errors.py` | utility | — | `src/qcai/transport.py` (exception definitions) | exact (custom exception classes, same file pattern) |
| `src/qcai/models.py` (modify) | model | — | `src/qcai/models.py` itself | exact (append new dataclasses) |
| `src/qcai/session.py` (modify) | service | request-response + drain | `src/qcai/session.py` itself | exact (extend `_handshake`, add `_capture_model_repo_payload`) |
| `tests/test_catalog.py` | test | CRUD | `tests/test_codec.py` | exact (class-grouped unit tests, shared fixture, assert-driven) |
| `tests/test_catalog_parser.py` | test | transform | `tests/test_framing.py` / `tests/test_codec.py` | exact (pure function tests, synthetic fixture input) |
| `tests/test_artists.py` | test | CRUD | `tests/test_codec.py` | role-match (class-grouped, fixture-driven) |
| `tests/fixtures/model_repo_mini.xml` | fixture | — | `tests/conftest.py` (fixture pattern) | partial (data fixture, not Python) |
| `tests/hardware/test_catalog_hw.py` | test | integration | `tests/hardware/test_round_trip.py` | exact (QCAI_HW_TEST gate, session.connect() + try/finally close) |

---

## Pattern Assignments

### `src/qcai/catalog.py` (service, CRUD + batch seed)

**Analog:** `src/qcai/session.py`

**Imports pattern** (`session.py` lines 37-48 — adapt for stdlib only):
```python
import logging
import pathlib
import sqlite3
import time
from datetime import datetime, timezone

from qcai.errors import BlockNotFoundError, CatalogVersionError

logger = logging.getLogger(__name__)
```

**Class structure pattern** (`session.py` lines 79-108 — constructor + open idiom):
```python
class BlockCatalog:
    def __init__(self, db_path: pathlib.Path):
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def open(self) -> None:
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_schema()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
```

**Seed idempotency guard** (`session.py` lines 236-307 — `_recv_message` accumulate-until-match pattern applied to version-gate logic):
```python
def seed_if_needed(self, payload: bytes, fw_version: str) -> bool:
    """Seed catalog if fw_version not already present. Returns True if seeded."""
    if self._is_current(fw_version):
        logger.debug("BlockCatalog: catalog current for fw=%s — skipping seed", fw_version)
        return False
    entries = parse_model_repo_payload(payload)   # pure, no I/O
    self._write_entries(entries, fw_version)
    self._rebuild_fts()
    return True

def _is_current(self, fw_version: str) -> bool:
    row = self._conn.execute(
        "SELECT 1 FROM catalog_meta WHERE fw_version = ?", (fw_version,)
    ).fetchone()
    return row is not None
```

**Typed-error lookup pattern** (from RESEARCH.md Pattern 4; mirrors `transport.py` exception raise style):
```python
def lookup_by_hash(self, block_hash: int) -> "CatalogEntry":
    row = self._conn.execute(
        "SELECT * FROM blocks WHERE block_hash = ?", (int(block_hash),)
    ).fetchone()
    if row is None:
        raise BlockNotFoundError(block_hash)
    return CatalogEntry.from_row(row)

def lookup_by_category(self, category: str) -> list["CatalogEntry"]:
    rows = self._conn.execute(
        "SELECT * FROM blocks WHERE category = ? ORDER BY name", (category,)
    ).fetchall()
    return [CatalogEntry.from_row(r) for r in rows]

def search(self, query: str) -> list["CatalogEntry"]:
    rows = self._conn.execute(
        "SELECT b.* FROM blocks b JOIN blocks_fts f ON b.block_hash = f.rowid "
        "WHERE blocks_fts MATCH ?",
        (query,)
    ).fetchall()
    return [CatalogEntry.from_row(r) for r in rows]
```

**FTS5 rebuild pattern** (RESEARCH.md Anti-Patterns; one-shot after batch insert):
```python
def _rebuild_fts(self) -> None:
    self._conn.execute("INSERT INTO blocks_fts(blocks_fts) VALUES('rebuild')")
    self._conn.commit()
```

**Error handling pattern** (`session.py` lines 262-305 — `logger.debug` on skip/error; never swallow typed errors):
```python
# Log skips at DEBUG. Raise typed errors (BlockNotFoundError) immediately.
# Never return None for a lookup — the AI layer must never see None.
logger.debug("BlockCatalog: seed complete — %d entries written", len(entries))
```

**Parameterized query discipline** (security pattern from RESEARCH.md security section; `transport.py` has zero SQL but the pattern applies):
```python
# ALWAYS parameterized — never string-format SQL values
self._conn.execute("INSERT INTO blocks VALUES (?, ?, ?, ?, ?, ?)",
    (entry.block_hash, entry.name, entry.category,
     int(entry.is_archetype), entry.archetype_plugin, fw_version))
```

---

### `src/qcai/catalog_parser.py` (utility, transform)

**Analog:** `src/qcai/codec.py`

**Module docstring + pure-function contract** (`codec.py` lines 1-15):
```python
"""ModelRepo.xml parser: raw payload bytes → list[CatalogEntry].

Pure functions — no I/O, no SQLite. Fully testable with fixture bytes.
No external dependencies — stdlib only: gzip, tarfile, io, xml.etree.ElementTree.
"""
```

**Static-method / no-class pattern** (`codec.py` lines 22-29 — `ProtobufCodec` is a pure static class; `catalog_parser.py` can be module-level functions instead, which is simpler for a pure transform):
```python
# catalog_parser.py exports two public functions (not a class):
# parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]
# _extract_xml(payload_bytes: bytes) -> bytes   (private helper)
```

**gzip decompress pattern** (`codec.py` lines 220-222 — gzip magic bytes check):
```python
# From codec.py decode_bytes — same pattern for inner decompression:
if raw[:2] == b"\x1f\x8b":
    raw = gzip.decompress(raw)
# In catalog_parser.py: wrap in try/except OSError for already-decompressed case:
try:
    inner = gzip.decompress(payload_bytes)
except OSError:
    inner = payload_bytes  # already decompressed
```

**Two-pass XML parse with clone resolution** (RESEARCH.md Pattern 2 — no existing analog; use research outline):
```python
import gzip
import io
import tarfile
import xml.etree.ElementTree as ET

from qcai.models import CatalogEntry, ParamSpec

def parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]:
    xml_bytes = _extract_xml(payload_bytes)
    root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))

    # Pass 1: index all Model elements by id
    model_map: dict[str, ET.Element] = {}
    for elem in root.iter("Model"):
        model_id = elem.get("id")
        if model_id:
            model_map[model_id] = elem

    # Pass 2: resolve inheritance, build CatalogEntry objects
    entries: list[CatalogEntry] = []
    for model_id, elem in model_map.items():
        resolved_params = _resolve_params(elem, model_map)
        entry = _build_entry(model_id, elem, resolved_params)
        entries.append(entry)
    return entries

def _extract_xml(payload_bytes: bytes) -> bytes:
    try:
        inner = gzip.decompress(payload_bytes)
    except OSError:
        inner = payload_bytes
    with tarfile.open(fileobj=io.BytesIO(inner)) as tf:
        member = tf.getmembers()[0]
        return tf.extractfile(member).read()
```

**Symbolic bounds handling** (RESEARCH.md Pitfall 3 — `try float(); except ValueError`):
```python
def _parse_float_or_none(val: str | None) -> tuple[float | None, str | None]:
    """Return (numeric, None) on success, (None, symbolic_name) on ValueError."""
    if val is None:
        return None, None
    try:
        return float(val), None
    except ValueError:
        return None, val   # e.g. ("MIN_EQ_DB") → stored in symbolic_min/symbolic_max
```

**XML security** (RESEARCH.md security section — `ET.ParseError` wrap):
```python
try:
    root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))
except ET.ParseError as exc:
    raise CatalogParseError(f"ModelRepo.xml parse failed: {exc}") from exc
```

---

### `src/qcai/artists.py` (service, CRUD)

**Analog:** `src/qcai/catalog.py` (new sibling) + `src/qcai/session.py` (stateful manager pattern)

**Class structure** (mirror `BlockCatalog` constructor/open/close — `session.py` lines 98-130):
```python
import json
import logging
import pathlib
import sqlite3

from qcai.errors import ArtistNotFoundError

logger = logging.getLogger(__name__)

class ArtistProfiles:
    def __init__(self, db_path: pathlib.Path):
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def open(self) -> None:
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()
        self._seed_built_in_profiles()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
```

**Typed-error lookup** (mirror `BlockCatalog.lookup_by_hash` pattern):
```python
def lookup(self, artist_id: str) -> "ArtistProfile":
    row = self._conn.execute(
        "SELECT * FROM artists WHERE artist_id = ?", (artist_id,)
    ).fetchone()
    if row is None:
        raise ArtistNotFoundError(f"Artist {artist_id!r} not found in catalog")
    return ArtistProfile(**json.loads(row["style_json"]))

def search_by_name(self, partial: str) -> list["ArtistProfile"]:
    rows = self._conn.execute(
        "SELECT * FROM artists WHERE name LIKE ? ORDER BY name",
        (f"%{partial}%",)
    ).fetchall()
    return [ArtistProfile(**json.loads(r["style_json"])) for r in rows]
```

**Built-in data seeding** (idempotency via INSERT OR IGNORE — mirrors `seed_if_needed` guard):
```python
def _seed_built_in_profiles(self) -> None:
    """Insert built-in artist profiles if not already present (idempotent)."""
    from qcai.data import BUILT_IN_ARTISTS  # authored list[dict]
    for profile_dict in BUILT_IN_ARTISTS:
        self._conn.execute(
            "INSERT OR IGNORE INTO artists (artist_id, name, style_json) VALUES (?, ?, ?)",
            (profile_dict["artist_id"], profile_dict["name"], json.dumps(profile_dict))
        )
    self._conn.commit()
```

---

### `src/qcai/errors.py` (utility, exception definitions)

**Analog:** `src/qcai/transport.py` (lines 78-88 — custom exception class block)

**Exception definition pattern** (`transport.py` lines 78-88):
```python
# From transport.py — the project pattern for custom exceptions:
class DeviceConflictError(RuntimeError):
    """Raised when Cortex Control (or another process) holds the USB session."""

class DeviceNotFoundError(RuntimeError):
    """Raised when the Quad Cortex is not found or cannot be opened."""

class DeviceLostError(RuntimeError):
    """Raised when the device connection is lost during operation."""
```

**Apply to `errors.py`:**
```python
"""Typed exceptions for the QC Tone AI knowledge base layer.

All exceptions carry the looked-up identifier as an attribute so callers
can format their own error messages without string parsing.
"""


class BlockNotFoundError(KeyError):
    """Raised when a block_hash has no entry in the catalog."""
    def __init__(self, block_hash: int):
        super().__init__(f"Block hash 0x{block_hash:08X} not in catalog")
        self.block_hash = block_hash


class ArtistNotFoundError(KeyError):
    """Raised when an artist_id or partial name matches no catalog entry."""


class CatalogVersionError(RuntimeError):
    """Raised when the catalog schema version is incompatible."""


class CatalogParseError(ValueError):
    """Raised when ModelRepo.xml cannot be parsed (malformed XML or bad payload)."""
```

**Key distinction from `transport.py`:** Knowledge-layer errors use `KeyError` (not `RuntimeError`) for lookup failures — consistent with Python's dict/mapping convention and allows callers to use `except KeyError` generically if needed.

---

### `src/qcai/models.py` (modify — append new dataclasses)

**Analog:** `src/qcai/models.py` itself (lines 1-10, 14-29 — module docstring + `@dataclass` pattern)

**Existing dataclass pattern** (`models.py` lines 14-29):
```python
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class ParamGraph:
    """One block parameter, in display units."""
    index: int
    float_value: Optional[float] = None
    int_value: Optional[int] = None
    string_value: Optional[str] = None
    scene_values: list = field(default_factory=list)
    scene_mode: bool = False
```

**New dataclasses to append** (follow identical style):
```python
@dataclass
class ParamSpec:
    """One block parameter specification from the device catalog."""
    param_index: int
    param_name: str
    min_val: Optional[float] = None           # None if symbolic bound
    max_val: Optional[float] = None           # None if symbolic bound
    default_val: Optional[float] = None
    unit: Optional[str] = None                # "dB", "Hz", "%", "enum"
    param_type: str = "continuous"            # "continuous"|"switch"|"comboBox"|"empty"
    enum_values: list = field(default_factory=list)  # for comboBox/switch types
    symbolic_min: Optional[str] = None       # e.g. "MIN_EQ_DB"
    symbolic_max: Optional[str] = None


@dataclass
class CatalogEntry:
    """One block entry from the device catalog."""
    block_hash: int                            # uint32 — Model.id from XML
    name: str
    category: str                              # "amp", "cab", "drive", "delay", etc.
    is_archetype: bool = False
    archetype_plugin: Optional[str] = None    # "cory-wong" | "tim-henson" | "plini" | "john-mayer"
    fw_version: str = ""
    params: list = field(default_factory=list)  # list[ParamSpec]

    @classmethod
    def from_row(cls, row) -> "CatalogEntry":
        """Construct from a sqlite3.Row (no params — load separately if needed)."""
        return cls(
            block_hash=int(row["block_hash"]),
            name=row["name"],
            category=row["category"],
            is_archetype=bool(row["is_archetype"]),
            archetype_plugin=row["archetype_plugin"],
            fw_version=row["fw_version"],
        )


@dataclass
class ArtistProfile:
    """One artist tone profile entry."""
    artist_id: str                              # e.g. "cory-wong"
    name: str                                   # "Cory Wong"
    era: str                                    # "2010s"
    style_tags: list = field(default_factory=list)      # ["funk", "clean", "single-coil"]
    tone_category: str = "clean"                # "clean"|"crunch"|"high-gain"|"ambient"|"funk-rb"
    preferred_amp_categories: list = field(default_factory=list)
    preferred_archetype: Optional[str] = None  # "cory-wong" if relevant
    signal_chain_template: list = field(default_factory=list)  # ["drive","amp","cab","reverb"]
    parameter_hints: list = field(default_factory=list)  # list[dict]
    description: str = ""
```

---

### `src/qcai/session.py` (modify — capture ModelRepo payload)

**Analog:** `src/qcai/session.py` itself — `_recv_message` and `_handshake` methods

**Queue-drain loop pattern to copy** (`session.py` lines 239-307 — `_recv_message`):
```python
# The existing _recv_message loop is the exact pattern to replicate in
# _capture_model_repo_payload — but instead of raising TimeoutError on
# miss, it returns None (payload is optional).

def _capture_model_repo_payload(self, timeout: float = 5.0) -> bytes | None:
    """Drain queue post-handshake looking for ModelRepoMessage with payload.

    Called once immediately after the 2s settle in _handshake().
    Returns raw model_repo_payload bytes if found, None if device did not push one.

    Mirrors _recv_message but:
      - does NOT raise TimeoutError (returns None on miss — payload is optional)
      - accepts ANY message type; discards non-ModelRepo types
      - stops at the FIRST ModelRepoMessage with non-empty model_repo_payload
    """
    deadline = time.monotonic() + timeout
    pending_reports: list[bytes] = []

    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            logger.debug("SessionManager: ModelRepo payload not received within %.1fs", timeout)
            return None

        per_call_timeout = min(0.5, remaining)
        try:
            report = self._transport.recv_queue_get(timeout=per_call_timeout)
        except queue.Empty:
            continue
        # DeviceLostError propagates — same as _recv_message

        pending_reports.append(report)
        parsed = FrameCodec.decode_single_report(report)
        if not parsed["is_last"]:
            continue

        try:
            msg_type, payload = FrameCodec.decode_reports(pending_reports)
        except Exception as exc:
            logger.debug("SessionManager: frame decode error in capture: %s", exc)
            pending_reports = []
            continue

        pending_reports = []

        if msg_type != _MSG_MODEL_REPO:
            logger.debug("SessionManager: capture — skipping msg_type=%d", msg_type)
            continue

        proto_class = _MSG_CLASS_MAP.get(msg_type)
        if proto_class is None:
            continue

        msg = proto_class()
        try:
            msg.ParseFromString(payload)
        except DecodeError as exc:
            logger.debug("SessionManager: DecodeError on ModelRepoMessage: %s", exc)
            continue

        if msg.model_repo_payload:
            logger.debug(
                "SessionManager: ModelRepo payload captured (%d bytes)",
                len(msg.model_repo_payload),
            )
            return bytes(msg.model_repo_payload)
```

**Handshake modification** — add one call after the existing `time.sleep(2.0)` in `_handshake()` (`session.py` lines 196-199):
```python
# EXISTING (lines 196-199):
logger.debug("SessionManager: settling 2.0s post-handshake")
time.sleep(2.0)
logger.debug("SessionManager: handshake complete (5 steps)")

# ADD after time.sleep(2.0):
self.model_repo_payload = self._capture_model_repo_payload(timeout=5.0)
if self.model_repo_payload:
    logger.debug("SessionManager: ModelRepo payload stored (%d bytes)", len(self.model_repo_payload))
else:
    logger.debug("SessionManager: no ModelRepo payload captured — catalog seed will be deferred")
```

**Public attribute to add to `__init__`** (`session.py` lines 98-108):
```python
# Add to SessionManager.__init__ after existing lines:
self.model_repo_payload: bytes | None = None   # set by _handshake → _capture_model_repo_payload
```

---

### `tests/test_catalog.py` (test, CRUD)

**Analog:** `tests/test_codec.py`

**Module-level structure pattern** (`test_codec.py` lines 1-22):
```python
"""Tests for BlockCatalog: seed_if_needed, lookup, FTS5 search.

Offline tests — no QC device required. Uses model_repo_mini_payload fixture
(bytes wrapping the synthetic model_repo_mini.xml).
"""

import pathlib
import tempfile

import pytest

from qcai.catalog import BlockCatalog
from qcai.errors import BlockNotFoundError
```

**Class-grouped test pattern** (`test_codec.py` lines 22-60 — `class TestDecodeBasic`):
```python
class TestCatalogSeed:
    """BlockCatalog.seed_if_needed: first run seeds, second run skips."""

    def test_seed_idempotent(self, tmp_catalog, mini_payload):
        seeded = tmp_catalog.seed_if_needed(mini_payload, "4.1.0-test")
        assert seeded is True
        seeded_again = tmp_catalog.seed_if_needed(mini_payload, "4.1.0-test")
        assert seeded_again is False

    def test_lookup_by_category_amp(self, seeded_catalog):
        results = seeded_catalog.lookup_by_category("amp")
        assert len(results) > 0

class TestCatalogLookup:
    """BlockCatalog typed-error contract: lookup missing hash raises, never None."""

    def test_lookup_missing_hash_raises(self, seeded_catalog):
        with pytest.raises(BlockNotFoundError):
            seeded_catalog.lookup_by_hash(0xDEADBEEF)
```

**tmp_path fixture pattern** (use `pytest`'s built-in `tmp_path`; mirrors `conftest.py` scope pattern):
```python
@pytest.fixture
def tmp_catalog(tmp_path):
    """BlockCatalog backed by a temporary file, closed after test."""
    catalog = BlockCatalog(tmp_path / "test_knowledge.db")
    catalog.open()
    yield catalog
    catalog.close()

@pytest.fixture
def mini_payload():
    """Load the synthetic model_repo_mini.xml and wrap in gzip+tar bytes."""
    # Construct bytes matching gzip+tar(ModelRepo.xml) format
    # from tests/fixtures/model_repo_mini.xml
    ...
```

---

### `tests/test_catalog_parser.py` (test, transform)

**Analog:** `tests/test_codec.py` + `tests/test_framing.py` (pure function input→output tests)

**Pure function test pattern** (`test_codec.py` lines 22-29 — no fixture dependency beyond input bytes):
```python
"""Tests for catalog_parser: XML parsing, clone resolution, symbolic bounds.

Offline — no QC device required. Uses model_repo_mini.xml fixture bytes.
"""

import pytest

from qcai.catalog_parser import parse_model_repo_payload


class TestCloneResolution:
    """Two-pass clone resolution produces correct parameter lists."""

    def test_clone_resolution(self, mini_payload_with_clones):
        entries = parse_model_repo_payload(mini_payload_with_clones)
        # Child model should have parent params merged with its own overrides
        child = next(e for e in entries if e.name == "Cab Child Clone")
        assert len(child.params) > 0, "Clone resolution must inherit parent params"

class TestSymbolicBounds:
    """Symbolic parameter bounds stored as NULL, not ValueError."""

    def test_symbolic_bounds_stored_as_null(self, mini_payload_with_symbolic_bounds):
        entries = parse_model_repo_payload(mini_payload_with_symbolic_bounds)
        sym_param = next(
            p for e in entries for p in e.params if p.symbolic_min is not None
        )
        assert sym_param.min_val is None
        assert sym_param.symbolic_min == "MIN_EQ_DB"
```

---

### `tests/test_artists.py` (test, CRUD)

**Analog:** `tests/test_codec.py` (class-grouped tests, fixture dependency)

**Coverage test pattern** (`test_codec.py` assert style):
```python
"""Tests for ArtistProfiles: load, lookup, coverage of all 5 tone categories."""

import pytest

from qcai.artists import ArtistProfiles
from qcai.errors import ArtistNotFoundError

REQUIRED_TONE_CATEGORIES = {"clean", "crunch", "high-gain", "ambient", "funk-rb"}

class TestArtistProfileCoverage:
    def test_artist_profile_coverage(self, artist_profiles):
        """KB-06: 15+ profiles, all 5 tone categories present."""
        all_profiles = artist_profiles.list_all()
        assert len(all_profiles) >= 15
        found_categories = {p.tone_category for p in all_profiles}
        assert REQUIRED_TONE_CATEGORIES.issubset(found_categories)

    def test_lookup_missing_raises(self, artist_profiles):
        with pytest.raises(ArtistNotFoundError):
            artist_profiles.lookup("does-not-exist")
```

---

### `tests/fixtures/model_repo_mini.xml` (data fixture)

**Analog:** `tests/conftest.py` (fixture philosophy — deterministic, inline data, no device)

**XML structure requirements** (RESEARCH.md Pattern 2 — must include):
- At least one `<Model>` per category: `amp`, `cab`, `drive`, `delay`, `reverb`
- At least one cab model with a `clones` attribute pointing to a parent model (clone resolution test)
- At least one parameter with a symbolic bound (`min="MIN_EQ_DB"` or `max="MIN_MIXER_DB"`)
- At least 4 Archetype entries with names matching the artist patterns (`Cory Wong`, `Tim Henson`, `Plini`, `John Mayer`) for Archetype detection tests

**Minimal XML skeleton** (structure must match RESEARCH.md Pattern 2 assumptions A3/A4):
```xml
<?xml version="1.0" encoding="UTF-8"?>
<ModelRepo>
  <Model id="1001" name="Test Clean Amp" category="amp">
    <Param index="0" name="Gain" min="0.0" max="1.0" default="0.5" type="continuous" unit="%"/>
    <Param index="1" name="Bass" min="0.0" max="1.0" default="0.5" type="continuous" unit="%"/>
  </Model>
  <Model id="2001" name="Cab Parent" category="cab">
    <Param index="0" name="Room Level" min="MIN_MIXER_DB" max="1.0" default="0.0" type="continuous" unit="dB"/>
  </Model>
  <Model id="2002" name="Cab Child Clone" category="cab" clones="2001">
    <!-- inherits Cab Parent params; overrides Room Level default only -->
    <Param index="0" name="Room Level" min="MIN_MIXER_DB" max="1.0" default="0.5" type="continuous" unit="dB"/>
  </Model>
  <!-- Archetype entries -->
  <Model id="9001" name="Cory Wong The Clean Machine" category="amp">
    <Param index="0" name="Gain" min="0.0" max="1.0" default="0.5" type="continuous" unit="%"/>
  </Model>
  ...
</ModelRepo>
```

---

### `tests/hardware/test_catalog_hw.py` (test, integration)

**Analog:** `tests/hardware/test_round_trip.py` (lines 1-94 — exact pattern)

**Hardware gate pattern** (`test_round_trip.py` lines 20-31):
```python
import os
import pytest
from qcai.session import SessionManager
from qcai.catalog import BlockCatalog
from qcai.errors import BlockNotFoundError

@pytest.fixture(scope="module", autouse=True)
def require_hw():
    if not os.environ.get("QCAI_HW_TEST"):
        pytest.skip(
            "Hardware tests require QCAI_HW_TEST=1 and connected QC",
            allow_module_level=True,
        )
```

**Session lifecycle pattern** (`test_round_trip.py` lines 55-94 — try/finally close):
```python
def test_catalog_seed_from_live_device(tmp_path):
    """KB-01 HW gate: live device seeds catalog; second call skips."""
    session = SessionManager()
    catalog = BlockCatalog(tmp_path / "hw_knowledge.db")

    try:
        session.connect()
        catalog.open()

        assert session.model_repo_payload is not None, (
            "ModelRepo payload must be captured during handshake"
        )

        fw_version = "4.1.0-hw"  # TODO: read from session version reply
        seeded = catalog.seed_if_needed(session.model_repo_payload, fw_version)
        assert seeded is True

        # Verify structural coverage
        amps = catalog.lookup_by_category("amp")
        assert len(amps) > 0

        # Archetype blocks present (KB-02 through KB-05)
        archetype_amps = [a for a in amps if a.is_archetype]
        assert len(archetype_amps) >= 4, "Expected 4 Archetype plugins in live catalog"

    finally:
        catalog.close()
        session.close()
```

---

## Shared Patterns

### SQLite Connection Lifecycle
**Source:** `src/qcai/session.py` lines 98-130 (constructor + connect/close contract)
**Apply to:** `catalog.py`, `artists.py`
```python
# Constructor: store path, set conn to None
# open(): connect, set row_factory, run PRAGMA, create schema
# close(): close conn, set to None
# Never use conn before open() is called — no auto-open in lookup methods
```

### Logging Convention
**Source:** `src/qcai/session.py` lines 48, 151-199
**Apply to:** All new `src/qcai/` files
```python
import logging
logger = logging.getLogger(__name__)
# Use logger.debug() for internal state changes (not print())
# Use logger.debug() with %s formatting (lazy evaluation, same as session.py)
logger.debug("BlockCatalog: seed complete — %d entries written", len(entries))
```

### Parameterized SQL Queries (Security)
**Source:** RESEARCH.md security section; reinforced by transport.py's exception-first style
**Apply to:** All SQL in `catalog.py`, `artists.py`
```python
# ALWAYS use tuple-parameterized queries. Never f-strings or % formatting in SQL.
conn.execute("SELECT * FROM blocks WHERE block_hash = ?", (int(block_hash),))
conn.execute("INSERT INTO blocks VALUES (?, ?, ?, ?, ?, ?)", (hash, name, cat, ...))
```

### Hardware Test Gate
**Source:** `tests/hardware/test_round_trip.py` lines 20-31
**Apply to:** `tests/hardware/test_catalog_hw.py`
```python
@pytest.fixture(scope="module", autouse=True)
def require_hw():
    if not os.environ.get("QCAI_HW_TEST"):
        pytest.skip("Hardware tests require QCAI_HW_TEST=1 and connected QC",
                    allow_module_level=True)
```

### Try/Finally Session Close
**Source:** `tests/hardware/test_round_trip.py` lines 55-94
**Apply to:** `tests/hardware/test_catalog_hw.py`
```python
# Always close session in finally block — never leave USB session open on failure
try:
    session.connect()
    # ... test body
finally:
    session.close()
```

### dataclass `from_row()` classmethod
**Source:** `src/qcai/models.py` patterns; RESEARCH.md Code Examples
**Apply to:** `CatalogEntry.from_row()` in `models.py`
```python
# Project uses dataclasses throughout (models.py); SQLite rows returned as
# sqlite3.Row (dict-like) when row_factory=sqlite3.Row is set.
# from_row() is the standard bridge pattern.
@classmethod
def from_row(cls, row) -> "CatalogEntry":
    return cls(block_hash=int(row["block_hash"]), name=row["name"], ...)
```

### Pure-Module Imports (no circular)
**Source:** `src/qcai/codec.py` lines 18-19; `src/qcai/cli.py` lines 17-20
**Apply to:** `catalog.py`, `artists.py`
```python
# Import errors from qcai.errors (new module)
# Import models (CatalogEntry, ParamSpec, ArtistProfile) from qcai.models
# catalog_parser imported inside catalog.py at module level
# session.py imports catalog lazily if needed (avoid circular: session → catalog → session)
```

---

## No Analog Found

All files have analogs. No entries in this section.

---

## Metadata

**Analog search scope:** `src/qcai/`, `tests/`, `tests/hardware/`
**Files scanned:** 9 existing files read in full
**Pattern extraction date:** 2026-11-30
