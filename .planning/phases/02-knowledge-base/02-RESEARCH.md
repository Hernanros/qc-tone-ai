# Phase 2: Knowledge Base - Research

**Researched:** 2026-11-30
**Domain:** SQLite catalog seeding from QC device ModelRepo, Archetype plugin parameter schemas, artist tone vocabulary
**Confidence:** HIGH (catalog architecture), HIGH (Archetype parameters from official manuals), MEDIUM (seeding strategy details), LOW (exact wire parameter ranges for Archetypes)

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| KB-01 | Seed SQLite block catalog from live device on first run; subsequent runs skip seeding | ModelRepo READ → gzip+tar → ModelRepo.xml → parse → SQLite insert; version-gate controls re-seed |
| KB-02 | Archetype: Cory Wong as first-class block type with full parameter schema | Official Cory Wong X manual + live device inspection for hash/wire ranges |
| KB-03 | Archetype: Tim Henson as first-class block type with full parameter schema | Official Tim Henson X manual + live device inspection |
| KB-04 | Archetype: Plini as first-class block type with full parameter schema | Official Plini X manual + live device inspection |
| KB-05 | Archetype: John Mayer as first-class block type with full parameter schema | Official John Mayer X manual + live device inspection |
| KB-06 | Artist tone profile vocabulary covering 15+ guitarists across 5 tone categories | Curated author-written JSON; no device dependency |
</phase_requirements>

---

## Summary

The Quad Cortex's block catalog lives entirely on the device. It is delivered as a gzip+tar archive wrapping a single `ModelRepo.xml` file (~556 KB on CorOS 4.1), carried inside the opaque `ModelRepoMessage.model_repo_payload` bytes field. The handshake already triggers a ModelRepo READ in Phase 1 — Phase 2 captures that payload, decompresses it, parses the XML with stdlib `tarfile` + `xml.etree.ElementTree`, and writes the result into a SQLite database (`knowledge.db`). Every subsequent session fingerprints the firmware version; if the version matches the seeded version, the seed step is skipped entirely and the catalog loads in milliseconds from SQLite.

The four Archetype plugins (Cory Wong, Tim Henson, Plini, John Mayer) appear in the ModelRepo.xml alongside factory blocks — their model hashes are part of the device catalog, not a separate system. Because their exact wire-format parameter ranges can only be confirmed by live device inspection (and Archetype blocks appear only when the user is logged in and licenses are verified), their entries in the catalog are seeded from device data during first run. The plugin manuals provide parameter *names* from official documentation; the wire-format *ranges* (0.0–1.0 normalized) must be read from the device's ModelRepo.xml at seed time.

Artist profiles are entirely author-authored data (no device dependency). They are structured as JSON objects stored in a single SQLite table and contain tone vocabulary: preferred amp categories, style descriptors, and parameter hints that the AI layer uses in Phase 3.

**Primary recommendation:** Use the ModelRepo READ response from the handshake to seed the catalog on first run. Parse with stdlib modules (zero new dependencies). Store in SQLite with FTS5 for block lookup. Author Archetype parameter schemas from the manuals as a starting baseline, then augment with live wire ranges confirmed at seed time. Write artist profiles as YAML or JSON validated by a dataclass and inserted into SQLite.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| ModelRepo payload capture | Protocol Layer | — | SessionManager already receives this during handshake |
| ModelRepo.xml parsing | Knowledge Layer (BlockCatalog) | — | Pure data transformation; no transport needed post-capture |
| SQLite writes | Knowledge Layer (BlockCatalog) | — | Knowledge layer owns the persistent store |
| Block lookup by category/hash | Knowledge Layer (BlockCatalog) | — | AI layer queries; Knowledge layer answers |
| Archetype schema definition | Knowledge Layer (BlockCatalog) | — | Authored as first-class catalog entries, same schema as factory blocks |
| Artist profile storage | Knowledge Layer (ArtistProfiles) | — | Separate table, same knowledge.db file |
| Catalog version-gating | Knowledge Layer + Protocol Layer | — | Protocol reads firmware version; Knowledge layer decides re-seed |

---

## Standard Stack

### Core (all stdlib — zero new package dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| sqlite3 | stdlib (3.53.1 confirmed) | Block catalog + artist profiles persistent store | FTS5 confirmed available; no server process; synchronous API |
| tarfile | stdlib | Unpack gzip+tar wrapping ModelRepo.xml | The ModelRepo payload is a gzip+tar; tarfile handles both layers |
| xml.etree.ElementTree | stdlib | Parse ModelRepo.xml | 556 KB one-shot parse; lxml not needed at this scale |
| gzip | stdlib | Decompress outer gzip layer if present | Already used in codec.py for preset decompression |
| dataclasses | stdlib | CatalogEntry, ParamSpec, ArtistProfile data models | Already the project pattern (models.py) |
| json | stdlib | Artist profile blob serialization in SQLite | style_json column stores full profile as blob |
| pathlib | stdlib | knowledge.db path resolution | Standard project pattern |

[VERIFIED: Python 3.12 stdlib] All modules confirmed available via `uv run python -c "import sqlite3, tarfile, xml.etree.ElementTree, gzip"`.
[VERIFIED: sqlite3 version 3.53.1; FTS5 confirmed operational via test create.]

### No new package installs required

The existing pyproject.toml provides everything Phase 2 needs. No `uv add` commands in this phase.

---

## Package Legitimacy Audit

> Phase 2 installs no external packages. All implementation uses Python stdlib.

**No packages to audit.** Zero new additions to pyproject.toml or uv.lock.

---

## Architecture Patterns

### System Architecture Diagram

```
SessionManager.connect()
  |-- Step 5: ModelRepo READ ---------> [QC Device]
  |                                          |
  |<---------- ModelRepoMessage.model_repo_payload (bytes: gzip+tar) ---
  |
  v
BlockCatalogSeeder.seed_from_payload(payload: bytes, fw_version: str)
  |-- gzip.decompress() OR tarfile.open()
  |-- Extract ModelRepo.xml (556 KB)
  |-- ET.parse() → iterate <Model> elements
  |-- For each Model: extract id/hash, name, category, params[]
  |-- INSERT INTO blocks / block_params (skip if fw_version matches)
  |
  v
knowledge.db  (SQLite, FTS5)
  |-- Table: blocks (block_hash, name, category, is_archetype, archetype_plugin, fw_version)
  |-- Table: block_params (block_hash, param_index, param_name, min_val, max_val, default_val, unit, type, enum_values_json)
  |-- Table: catalog_meta (fw_version, seeded_at)
  |-- Table: artists (artist_id, name, style_json)
  |-- Virtual: blocks_fts USING fts5(name, category, content=blocks)
  |
  v
BlockCatalog (query API)
  |-- lookup_by_hash(model_hash: int) → CatalogEntry | raises BlockNotFoundError
  |-- lookup_by_category(category: str) → list[CatalogEntry]
  |-- search(query: str) → list[CatalogEntry]   (uses FTS5)
  |-- list_categories() → list[str]
  |
ArtistProfiles (query API)
  |-- lookup(artist_id: str) → ArtistProfile | raises ArtistNotFoundError
  |-- search_by_name(partial: str) → list[ArtistProfile]
```

### Recommended Project Structure

```
src/qcai/
├── catalog.py          # BlockCatalog: SQLite queries, seed_from_payload()
├── catalog_parser.py   # parse_model_repo_xml(): bytes → list[CatalogEntry] (pure, no I/O)
├── artists.py          # ArtistProfiles: SQLite queries + built-in profile data
├── models.py           # (existing) + CatalogEntry, ParamSpec, ArtistProfile dataclasses
├── errors.py           # BlockNotFoundError, ArtistNotFoundError, CatalogVersionError (new)
└── data/
    └── artists.json    # Authored artist profile data (15+ entries)

tests/
├── test_catalog.py        # Unit tests for BlockCatalog queries (no live device)
├── test_catalog_parser.py # Unit tests for XML parsing using fixture payload
├── test_artists.py        # Unit tests for ArtistProfiles queries
└── fixtures/
    └── model_repo_mini.xml  # Minimal ModelRepo.xml with ~10 synthetic entries for offline tests
```

### Pattern 1: ModelRepo Payload Capture in SessionManager

The handshake already fires `ModelRepo READ` in Phase 1 (Step 5). The device responds — currently that response is received and discarded (session.py fire-and-forget after the 2s settle). Phase 2 captures it.

**What:** Modify `SessionManager.connect()` to store the ModelRepo payload bytes after the 2s settle, by draining the queue for a brief window and looking for a `ModelRepoMessage` with a non-empty `model_repo_payload`.

**When to use:** At `connect()` time, before `BlockCatalog` is initialized. Pass payload bytes + firmware version to `BlockCatalog.seed_if_needed()`.

```python
# Source: pyquadcortex protocol/catalog.py pattern + Phase 1 session.py
# Pattern: drain RX queue post-settle, capture ModelRepo payload bytes

def _capture_model_repo_payload(self, timeout: float = 5.0) -> bytes | None:
    """Drain queue post-handshake looking for ModelRepoMessage with payload.

    Returns raw payload bytes if found, None if device did not push one.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            report = self._transport.recv_queue_get(timeout=0.2)
        except queue.Empty:
            continue
        # Accumulate and decode using existing _recv_message logic variant
        # ... (abbreviated — full pattern mirrors _recv_message)
        # On ModelRepoMessage with model_repo_payload set: return payload bytes
    return None
```

**Key constraint:** The payload bytes are NOT stable across reads — pyquadcortex PR #80 notes "each read rotates a per-model blob token." Parse once, cache in SQLite. Never re-parse from a fresh read to compare.

### Pattern 2: ModelRepo.xml Parsing

The `ModelRepoMessage.model_repo_payload` bytes field contains a gzip-compressed tar archive. Inside is a single member: `ModelRepo.xml` (~556 KB for CorOS 4.1).

```python
# Source: pyquadcortex protocol/catalog.py + PR #80 findings [CITED: github.com/stokes-audio/pyquadcortex/pull/80]

import gzip, tarfile, io, xml.etree.ElementTree as ET

def parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]:
    """Parse raw ModelRepo payload bytes into a list of CatalogEntry objects.

    Pure function — no I/O, no SQLite. Testable with fixture bytes.

    The payload is a gzip+tar wrapping ModelRepo.xml:
      payload_bytes → gzip.decompress → tarfile member → ModelRepo.xml text

    Each <Model> element maps to one or more CatalogEntry rows:
      - Model.id (uint32 string in XML) = BlockGraph.model_hash
      - Model.name = human-readable block name
      - Model.category (inferred from XML structure or explicit attribute)
      - Model.params[] → list[ParamSpec]
    """
    # Step 1: gzip decompress
    try:
        inner = gzip.decompress(payload_bytes)
    except OSError:
        inner = payload_bytes  # already decompressed

    # Step 2: untar (single member: ModelRepo.xml)
    with tarfile.open(fileobj=io.BytesIO(inner)) as tf:
        member = tf.getmembers()[0]  # single member confirmed by PR #80
        xml_bytes = tf.extractfile(member).read()

    # Step 3: parse XML
    root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))
    entries = []
    for model_elem in root.iter("Model"):
        entries.extend(_parse_model_element(model_elem))
    return entries
```

**XML structure caveat:** ModelRepo.xml has an inheritance/clone system. Child models declare `clones` relationships and `replaces` entries that modify parent parameter lists. pyquadcortex PR #45 implemented clone resolution before building parameter tuples. The planner should allocate a task for clone resolution — a naïve flat parse will misidentify ~169 cab+reverb models. [CITED: github.com/stokes-audio/pyquadcortex/pull/45]

**Symbolic bounds caveat:** Some ModelRepo.xml ranges use symbolic names (`MIN_MIXER_DB`, `MIN_EQ_DB`) rather than numbers — approximately 90 parameters. These must be mapped to known constants or stored as NULL min/max with a symbolic_bound_name column. [CITED: pyquadcortex PR search results]

### Pattern 3: SQLite Schema with FTS5

```sql
-- Source: ARCHITECTURE.md Phase 1 research + project CLAUDE.md

CREATE TABLE IF NOT EXISTS catalog_meta (
    fw_version TEXT PRIMARY KEY,  -- e.g., "4.1.0-d14e"
    seeded_at TEXT NOT NULL       -- ISO8601 timestamp
);

CREATE TABLE IF NOT EXISTS blocks (
    block_hash    INTEGER PRIMARY KEY,  -- Model.id from XML = BlockGraph.model_hash
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,        -- "amp", "cab", "drive", "delay", etc.
    is_archetype  INTEGER NOT NULL DEFAULT 0,  -- 1 if from an Archetype plugin
    archetype_plugin TEXT,              -- "cory-wong", "tim-henson", "plini", "john-mayer"
    fw_version    TEXT NOT NULL,        -- firmware version that produced this entry
    FOREIGN KEY (fw_version) REFERENCES catalog_meta(fw_version)
);

CREATE TABLE IF NOT EXISTS block_params (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    block_hash    INTEGER NOT NULL REFERENCES blocks(block_hash),
    param_index   INTEGER NOT NULL,     -- wire index (position in params list)
    param_name    TEXT NOT NULL,        -- human name from ModelRepo.xml
    min_val       REAL,                 -- NULL if symbolic bound
    max_val       REAL,                 -- NULL if symbolic bound
    default_val   REAL,
    unit          TEXT,                 -- "dB", "Hz", "%", "enum", etc.
    param_type    TEXT,                 -- "continuous", "switch", "comboBox", "empty"
    enum_values   TEXT,                 -- JSON array for discrete options; NULL for continuous
    symbolic_min  TEXT,                 -- e.g. "MIN_EQ_DB" if numeric not available
    symbolic_max  TEXT
);

-- FTS5 for name/category search
CREATE VIRTUAL TABLE IF NOT EXISTS blocks_fts USING fts5(
    name, category,
    content=blocks,
    content_rowid=block_hash
);

-- Artist profiles
CREATE TABLE IF NOT EXISTS artists (
    artist_id   TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    style_json  TEXT NOT NULL   -- full ArtistProfile as JSON blob
);
```

**Version-gate query:**
```python
def is_catalog_current(conn: sqlite3.Connection, fw_version: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM catalog_meta WHERE fw_version = ?", (fw_version,)
    ).fetchone()
    return row is not None
```

### Pattern 4: BlockCatalog API (typed errors, no silent None)

Success criterion #5 requires that a lookup for a non-existent block ID returns a typed error, never None.

```python
# errors.py
class BlockNotFoundError(KeyError):
    """Raised when a block_hash has no entry in the catalog."""
    def __init__(self, block_hash: int):
        super().__init__(f"Block hash 0x{block_hash:08X} not in catalog")
        self.block_hash = block_hash

class ArtistNotFoundError(KeyError):
    """Raised when an artist_id or name has no entry."""

# catalog.py
def lookup_by_hash(self, block_hash: int) -> CatalogEntry:
    row = self._conn.execute(
        "SELECT * FROM blocks WHERE block_hash = ?", (block_hash,)
    ).fetchone()
    if row is None:
        raise BlockNotFoundError(block_hash)
    return CatalogEntry.from_row(row)
```

### Pattern 5: Archetype Block Handling Strategy

Archetype blocks appear in ModelRepo.xml as normal Model entries alongside factory blocks. They are present in the XML regardless of whether the user owns the license (the payload is "firmware fact, not a license fact" — pyquadcortex PR #80). However, they only appear on the device grid when the user is authenticated to Neural DSP with valid licenses.

**Strategy:** Mark Archetype entries with `is_archetype=1` and `archetype_plugin="cory-wong"` etc. during the XML parse step, using the block name as the discriminator (names like "Cory Wong Wah", "The Clean Machine", etc. are recognizable). The XML likely also has a category attribute or vendor grouping. Confirm discriminator logic from live device inspection.

**Parameter schema bootstrapping:** The manual-derived parameter names (documented in this research) serve as the author's understanding of what parameters exist. The *wire-indexed* parameter list (position 0 = what knob, position 1 = what knob) must come from ModelRepo.xml itself. These may not match the manual order. Trust the XML's parameter index sequence; use the manual names only as human-readable confirmation.

### Anti-Patterns to Avoid

- **Re-parsing ModelRepo.xml every session:** Payload bytes rotate per read; parse once and persist to SQLite.
- **Using `SELECT ... RETURNING NULL` for missing blocks:** Use typed exceptions. The AI layer must never silently receive None for a block lookup.
- **Storing Archetype parameters only:** Archetype blocks need the same schema as factory blocks. No special-casing in the DB schema.
- **Skipping clone resolution:** A naïve flat parse of ModelRepo.xml misassigns ~169 models' parameter lists (cabs and some reverbs). Must implement clone resolution before inserting to DB. [CITED: github.com/stokes-audio/pyquadcortex/pull/45]
- **Hand-coding block hashes:** Block hashes come from the device. Never invent them. If the device is unavailable at test time, use a fixture payload.
- **FTS5 triggers for the content table:** FTS5 `content=blocks` tables require manual trigger upkeep or explicit rebuild. Use `INSERT INTO blocks_fts(blocks_fts) VALUES('rebuild')` after seeding, not auto-trigger.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Full-text block search | Custom LIKE queries | SQLite FTS5 (stdlib) | Proper tokenization, ranking, partial match; FTS5 confirmed in sqlite 3.53.1 |
| gzip+tar extraction | Manual byte-walking | stdlib `gzip` + `tarfile` | Standard multi-layer decompression; already used in codec.py for gzip |
| XML parsing | Manual regex/string parsing | `xml.etree.ElementTree` | 556 KB document, structured; ET handles it in one pass |
| JSON serialization for blobs | Custom encoding | stdlib `json` | Artist profiles are plain dicts; json.dumps/loads is correct |
| Parameter clone resolution | Skip it / treat as bug | Implement per pyquadcortex PR #45 | Affects ~169 models (169 cabs + 4 reverbs); wrong params = hallucination-class errors in AI layer |

**Key insight:** This entire phase is stdlib. Zero new PyPI packages. The only "external" knowledge is the device's own XML payload.

---

## Archetype Plugin Parameter Schemas

> These parameter names are sourced from official Neural DSP manuals. Wire-indexed parameter positions
> must be confirmed from ModelRepo.xml during live device seeding. Treat name lists as HIGH confidence;
> treat default ranges as ASSUMED until confirmed from device XML.

### Archetype: Cory Wong X — Block Inventory

[CITED: neuraldsp.com/device-list + Cory Wong X Manual v1.0.0]

QC blocks exposed per category:

**Wah:** Cory Wong Wah
**Filter:** Cory Wong The Postal Service (Envelope Filter)
**Compressor:** Cory Wong The 4th Position Compressor
**Overdrive:** Cory Wong The Tuber, Cory Wong The Big Rig Overdrive
**Amps:** D.I. Funk Console, The Clean Machine, The Amp Snob
**Cabinets:** Three dedicated cab blocks (Cab 1 Mono, Cab 1 Stereo, Cab 2, Cab 3 options)
**Modulation:** The 80s
**Delay:** Delay-y-y
**Reverb:** The Wash (+ shimmer variant)

**Amp parameter names by block:**

| Block | Control Names |
|-------|--------------|
| D.I. Funk Console | Lows, Mids, Highs (with Frequency Switches), High Pass (20–250 Hz), Low Pass (2 kHz–17 kHz), Output |
| The Clean Machine | Gain, Bass, Middle, Treble, Presence, Bright Switch, Output |
| The Amp Snob | Gain, Bass, Middle, Treble, Presence, Master, Output |

**Range note:** High Pass: 20–250 Hz, Low Pass: 2–17 kHz — these are confirmed from the Cory Wong manual. [CITED: manuals.plus Cory Wong X manual summary] All other ranges: [ASSUMED] until confirmed from device ModelRepo.xml.

### Archetype: Tim Henson X — Block Inventory

[CITED: neuraldsp.com/manual/archetype-tim-henson-x]

QC blocks per category:

**Pre-FX:** Boost, Compressor, Overdrive
**Amps:** Roses (clean/acoustic), Cherubs (rhythm, 2-channel), Pink (lead)
**Cabinets:** Three dedicated cab blocks
**Pitch:** Multivoicer (harmonizer — unique to Tim Henson)
**Post-FX:** Chorus, Delay (with Ping Pong/Tape modes), Reverb (with shimmer)

**Amp parameter names:**

| Block | Control Names |
|-------|--------------|
| Roses | Gain, Bass, Mid, Treble, Presence, Blend (acoustic mix), Output, Power Switch |
| Cherubs | Gain, Channel Switch (Ch1/Ch2), Bass, Mid, Treble, Presence, Output, Power Switch |
| Pink | Gain, Channel Switch, Bass, Mid, Treble, Presence, Master, Output, Power Switch |

**Multivoicer (unique block):** Tuning Selector, Key, Scale, Voicing, Quantize Switch, up to 4 Voices each with Pitch/Level/Pan/Detune/Delay sliders, Global Pan/Level/Detune/Delay, Unisons, Width, Tone, Output. [CITED: neuraldsp.com/manual/archetype-tim-henson-x]

### Archetype: Plini X — Block Inventory

[CITED: downloads.neuraldsp.com Plini X manual + tonemirror.so/amps/neural-dsp-archetype-plini-x]

QC blocks per category:

**Pre-FX:** Compressor (virtual-analog bus), Octaver (blends octaves above and below), Drive (with fuzz switch), Pre Delay
**Amps:** Clean (with Blend knob), Crunch, Lead
**Cabinets:** Cab block (with 6 positionable virtual microphones + dual IR slots)
**Post-FX:** Chorus (vintage + spatial modes), Delay (tape saturation + modulation), Reverb (Space + Decay controls, multi-dimensional)

**Amp parameter names (all three amps share base set):**

| Block | Control Names |
|-------|--------------|
| Clean | Gain, Bright Switch, Bass, Mid, Treble, Master, Presence, Output, Blend (direct input mix) |
| Crunch | Gain, Bright Switch, Bass, Mid, Treble, Master, Presence, Output |
| Lead | Gain, Bright Switch, Bass, Mid, Treble, Master, Presence, Output |
| Cab | Position, Distance, Mic Level, Pan, Room Send Switches, Room Level, Phase, Room Size |

Each amp also has a 9-band graphic EQ. [CITED: tonemirror.so Plini X page]

### Archetype: John Mayer X — Block Inventory

[CITED: neuraldsp.com/manual/archetype-john-mayer-x]

QC blocks per category:

**Pre-FX:** Justa Boost, Antelope Filter, Halfman OD, Tealbreaker OD, Millipede Delay
**Verb/Trem:** Harmonic Tremolo, Spring Reverb
**Amps:** Smooth Operator (1964 Fender Vibroverb-style), Headroom Hero (Dumble SSS-style), Signature 83 (Two-Rock-style), Three-In-One (blend mode)
**Cabinets:** Three dedicated cab blocks
**EQ/Comp:** 4-Band Semi-Parametric EQ, Compressor
**Post-FX:** Dream Delay, Studio Verb

**Amp parameter names:**

| Block | Control Names |
|-------|--------------|
| Smooth Operator | Bright Switch, Volume, Bass, Treble, Output, Bypass |
| Headroom Hero | FET/NOR Input Switch, Bright Switch, Mid Switch, Gain, Bass, Middle, Treble, Master, Output, Bypass |
| Signature 83 | Bright Switch, EQ-1/EQ-2 Switch, Gain, Bass, Mid, Treble, Pres, Master, Output, Bypass |
| Three-In-One | Gain (global input), Smooth Operator Level, Headroom Hero Level, Signature 83 Level, Output, Room Send, Room Size, Bypass |

**Notable:** John Mayer X has the most complex amp topology — the Three-In-One mode blends three amps simultaneously, each with its own level control. This requires separate `block_hash` entries per sub-mode in the catalog, or a single entry with an enum parameter for active amp selection. Confirm from ModelRepo.xml.

---

## Artist Profile Vocabulary (KB-06)

**15+ guitarists required, spanning 5 tone categories.**

Artist profiles are authored data, not device data. Schema:

```python
@dataclass
class ArtistProfile:
    artist_id: str           # e.g., "jimi-hendrix"
    name: str                # "Jimi Hendrix"
    era: str                 # "1960s"
    style_tags: list[str]    # ["blues", "psychedelic", "single-coil"]
    tone_category: str       # "clean" | "crunch" | "high-gain" | "ambient" | "funk-rb"
    preferred_amp_categories: list[str]   # ["amp"] block categories to prioritize
    preferred_archetype: str | None       # "cory-wong" if relevant
    signal_chain_template: list[str]      # ["drive", "amp", "cab", "reverb"]
    parameter_hints: list[dict]           # [{block_category, param_name, target_range, rationale}]
    description: str                      # 1-2 sentences for AI context
```

**Proposed 15-artist list covering all 5 categories:**

| Tone Category | Artist | Style Notes |
|--------------|--------|-------------|
| clean | John Mayer (SRV era) | Fender-style clean, single coil, light compression — John Mayer X amp |
| clean | Cory Wong | Funky clean, tight compression, slight overdrive — Cory Wong X amp |
| clean | Nile Rodgers | Studio clean, very tight, no reverb, funk rhythm |
| crunch | Eric Clapton | British crunch, mid-forward, slight breakup |
| crunch | Stevie Ray Vaughan | Texas blues, single coil into Fender, edge of breakup |
| crunch | Gary Clark Jr. | Blues crunch, wide dynamic range |
| high-gain | Plini | Modern prog, hi-gain lead, complex reverb — Plini X amp |
| high-gain | Tim Henson | Modern polyphonic, clean/hi-gain split, harmonizer — Tim Henson X amp |
| high-gain | Guthrie Govan | Fusion hi-gain, clean separation, complex chain |
| high-gain | Tosin Abasi | Extended range, tight low end, modern metal |
| ambient | Plini (ambient side) | Ambient clean, shimmer reverb, long decay |
| ambient | Animals as Leaders | Ambient + heavy, complex routing |
| ambient | David Gilmour | Pink Floyd, lush reverb, clean to crunch |
| funk-rb | Cory Wong (funk side) | Tight funk, wah, clean compression, single coil |
| funk-rb | Nile Rodgers (funk side) | Super tight, rhythm-locked, no reverb |

> This is a proposed starting list. The 15 entries cover all 5 required categories. User can expand. [ASSUMED] — exact artist selection is author's prerogative, confirmed at discuss-phase.

---

## Common Pitfalls

### Pitfall 1: ModelRepo Payload Bytes Are Not Stable Across Reads

**What goes wrong:** A developer reads the ModelRepo payload twice and gets different bytes each time. If the system tries to verify the seed by comparing raw bytes to a stored hash, it always concludes "needs re-seeding."
**Why it happens:** pyquadcortex PR #80: "each read rotates a per-model blob token" — the outer envelope bytes differ even when firmware/catalog content is identical. [CITED: github.com/stokes-audio/pyquadcortex/pull/80]
**How to avoid:** Parse once at seeding. Use `catalog_meta.fw_version` as the idempotency key, not a hash of the payload bytes.
**Warning signs:** Catalog is re-seeded every session even when no firmware update occurred.

### Pitfall 2: Skipping Clone Resolution = Wrong Parameter Lists for ~169 Models

**What goes wrong:** A naïve flat parse of ModelRepo.xml reads each `<Model>` element's own `<Param>` children and ignores `clones`/`replaces` inheritance. Result: 169 cab models and 4 reverb models get wrong parameter lists (they inherit from parents and only define overrides).
**Why it happens:** ModelRepo.xml uses an inheritance system where child models declare a `clones` attribute pointing to a parent model ID, then list only the parameters that differ. [CITED: github.com/stokes-audio/pyquadcortex/pull/45]
**How to avoid:** Two-pass XML parse: first pass builds a hash→element map; second pass resolves inheritance before extracting final param lists.
**Warning signs:** Cab blocks show 0 parameters, or only 1–2 parameters instead of the expected mic/room controls.

### Pitfall 3: Symbolic Bounds in ModelRepo.xml Cause NULL Range Columns

**What goes wrong:** Approximately 90 parameters in ModelRepo.xml have `min` or `max` attributes that are symbolic names (`MIN_MIXER_DB`, `MIN_EQ_DB`) rather than numbers. Parsing these as `float()` raises `ValueError`.
**Why it happens:** Firmware uses symbolic constants for some parameter ranges that resolve through a lookup table the XML does not fully export. [CITED: pyquadcortex PR #74 search findings]
**How to avoid:** Try `float(val)` → on `ValueError`, store NULL in `min_val`/`max_val` and store the string in `symbolic_min`/`symbolic_max`. Document the known symbolic names and their approximate real values.
**Warning signs:** `ValueError: could not convert string to float: 'MIN_EQ_DB'` during seeding.

### Pitfall 4: Archetype Blocks Absent When Device Is Not Logged In

**What goes wrong:** Seeding is attempted before the user has authenticated to Neural DSP on the device. Archetype blocks appear in ModelRepo.xml but cannot be placed on the grid. The catalog seeds them correctly — but on the device they show as "unavailable."
**Why it happens:** Archetype licenses are verified per-device via Neural DSP account. The blocks exist in the firmware catalog regardless of license state.
**How to avoid:** The catalog seeding proceeds normally — Archetype entries get seeded like any other block. The `is_archetype=1` flag helps the AI layer decide whether to treat the block as "conditionally available." A live device check (`qc read` showing the block in an actual preset) is the definitive confirmation. Document this in `success_criteria` for KB-02 through KB-05.
**Warning signs:** `lookup_by_category("amp")` returns Archetype amps but device rejects presets containing them with a silent "block unavailable" state.

### Pitfall 5: FTS5 Content Table Requires Manual Rebuild

**What goes wrong:** `blocks_fts` is a `content=blocks` FTS5 table (the external content table pattern). After an INSERT into `blocks`, the FTS index is NOT automatically updated unless triggers are defined or a manual rebuild is called.
**Why it happens:** FTS5 `content=` tables trade auto-update for smaller storage. Without a trigger, text search returns stale or empty results.
**How to avoid:** After seeding completes, call `INSERT INTO blocks_fts(blocks_fts) VALUES('rebuild')`. Or define triggers. The rebuild approach is simpler for a one-shot seeding flow.
**Warning signs:** `SELECT * FROM blocks_fts WHERE blocks_fts MATCH 'amp'` returns 0 rows after seeding.

### Pitfall 6: `model_hash` Is uint32 — Python's `int` Handles It; SQLite `INTEGER` Does Too

**What goes wrong:** A developer stores model_hash as Python `int`, passes it to SQLite as a signed 64-bit integer — no issue. But if compared to the protobuf `uint32` value from `BlockGraph.model_hash` without matching types, `0xDEADBEEF` (3,735,928,559 as unsigned) might appear as a large positive int in one place and behave oddly in comparisons.
**Why it happens:** Python int is arbitrary precision; protobuf uint32 is always unsigned. SQLite INTEGER is signed 64-bit.
**How to avoid:** Store `block_hash` as `INTEGER` in SQLite. Always pass `int(model_hash)` from the protobuf field. Never cast to signed int32 in Python.

---

## Code Examples

### Seeding Check + Seed Flow

```python
# Source: pyquadcortex catalog.py pattern + Phase 1 session.py patterns [ASSUMED — project-specific]

class BlockCatalog:
    def __init__(self, db_path: pathlib.Path):
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def open(self) -> None:
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")  # concurrent reads during seed
        self._create_schema()

    def seed_if_needed(self, payload: bytes, fw_version: str) -> bool:
        """Seed the catalog from payload bytes if fw_version is not already seeded.

        Returns True if seeding was performed, False if skipped.
        """
        if self._is_current(fw_version):
            return False
        entries = parse_model_repo_payload(payload)  # pure, no I/O
        self._write_entries(entries, fw_version)
        self._rebuild_fts()
        return True

    def _is_current(self, fw_version: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM catalog_meta WHERE fw_version = ?", (fw_version,)
        ).fetchone()
        return row is not None

    def lookup_by_hash(self, block_hash: int) -> "CatalogEntry":
        row = self._conn.execute(
            "SELECT * FROM blocks WHERE block_hash = ?", (int(block_hash),)
        ).fetchone()
        if row is None:
            raise BlockNotFoundError(block_hash)
        return CatalogEntry.from_row(row)

    def lookup_by_category(self, category: str) -> list["CatalogEntry"]:
        rows = self._conn.execute(
            "SELECT * FROM blocks WHERE category = ? ORDER BY name",
            (category,)
        ).fetchall()
        return [CatalogEntry.from_row(r) for r in rows]

    def _rebuild_fts(self) -> None:
        self._conn.execute("INSERT INTO blocks_fts(blocks_fts) VALUES('rebuild')")
        self._conn.commit()
```

### ModelRepo.xml Two-Pass Parse (Outline)

```python
# Source: pyquadcortex PR #45 clone resolution pattern [CITED: github.com/stokes-audio/pyquadcortex/pull/45]

def parse_model_repo_payload(payload_bytes: bytes) -> list[CatalogEntry]:
    xml_bytes = _extract_xml(payload_bytes)
    root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))

    # Pass 1: index all Model elements by id
    model_map: dict[str, ET.Element] = {}
    for elem in root.iter("Model"):
        model_id = elem.get("id")
        if model_id:
            model_map[model_id] = elem

    # Pass 2: resolve inheritance and build CatalogEntry objects
    entries = []
    for model_id, elem in model_map.items():
        resolved_params = _resolve_params(elem, model_map)
        entry = _build_entry(model_id, elem, resolved_params)
        entries.append(entry)
    return entries

def _resolve_params(
    elem: ET.Element, model_map: dict[str, ET.Element]
) -> list[ParamSpec]:
    """Resolve clone inheritance before building param list."""
    clone_id = elem.get("clones")
    if clone_id and clone_id in model_map:
        parent_params = _resolve_params(model_map[clone_id], model_map)
        # Apply child's replaces entries
        return _apply_replaces(parent_params, elem)
    # Base case: read own params
    return _parse_own_params(elem)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hard-coded block hash tables | Seeded from live device ModelRepo.xml | pyquadcortex PR #44 (CorOS 4.1) | Catalog auto-updates on firmware bump; no hand-maintenance |
| Parameter floors from hand-measured table | Floors derived from device catalog `min_string` field | pyquadcortex PR #66 | Eliminates 189 missing floor values; catalog is authoritative |
| Archetype blocks as unknown entities | Archetype blocks as first-class ModelRepo.xml entries (CorOS 4.1+) | CorOS 4.1.0 release | 4 Archetype plugins exposed as normal QC blocks |

**Deprecated/outdated:**
- Hardcoded `units.FLOOR_WIRE` lookup table in pyquadcortex: replaced by device catalog floor derivation (PR #66). Do not replicate.
- CorOS 3.x block hashes: incompatible with 4.x. This project targets 4.x only (confirmed from Phase 1 research).

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | ModelRepo payload is received during the Phase 1 handshake settle window and can be captured by draining the RX queue | Architecture Patterns / Pattern 1 | If device doesn't push ModelRepo spontaneously, need an explicit ModelRepo READ request |
| A2 | Archetype blocks appear in ModelRepo.xml regardless of license state ("firmware fact, not license fact") | Pitfall 4 | If Archetype blocks only appear when licensed, seeding on an un-licensed device produces an incomplete catalog |
| A3 | ModelRepo.xml root structure uses `<Model id="...">` XML elements with `<Param>` children | Architecture Patterns / Pattern 2 | XML schema differs → parser needs rework |
| A4 | `clones` attribute name is exactly that in the XML (not `clone`, `parent`, `base`) | Pattern 2 / clone resolution | Wrong attribute name → clone resolution silently skips all cabs, wrong param lists |
| A5 | Archetype block names in ModelRepo.xml are human-readable and include the artist name (e.g., "Cory Wong Wah") | Archetype schemas | Names are opaque IDs → need a separate name-to-is_archetype mapping table |
| A6 | The 15-artist profile list adequately covers all 5 tone categories | Artist Profile Vocabulary | User disagrees with artist selection — easily resolved at discuss/verify |
| A7 | Archetype: Tim Henson X amp names on QC are "Roses", "Cherubs", "Pink" (from the X plugin) rather than the original "Clean", "Crunch", "Lead" naming | Tim Henson X schema | Names differ in ModelRepo.xml → lookup by name in Archetype detection fails |
| A8 | Archetype: John Mayer X blocks include "Three-In-One" as a distinct QC block entry | John Mayer X schema | Three-In-One might be a preset-level template rather than a block; check ModelRepo.xml |

---

## Open Questions

1. **How is the ModelRepo payload delivered post-handshake?**
   - What we know: Step 5 of the handshake sends `ModelRepo READ`. Phase 1 fire-and-forgets the response (2s settle). The payload arrives during that settle window.
   - What's unclear: Does it arrive as a single `ModelRepoMessage` message type (51) or as a `GridMessage` or other type? The `_recv_message` drain loop in Phase 2 must look for the right type.
   - Recommendation: Instrument `_recv_message` during the 2s settle to log all received message types. Confirm ModelRepo payload arrives as `CortexMessageType.ModelRepo = 51`.

2. **Are Archetype blocks in ModelRepo.xml before license verification?**
   - What we know: pyquadcortex PR #80 says the payload is "firmware fact, not a fact about this unit."
   - What's unclear: Whether unlicensed Archetype blocks appear as normal entries or are marked with a license flag.
   - Recommendation: During Phase 2 seeding task, dump the raw XML and grep for "Cory Wong". If present regardless of login state, confirmed. If absent, add a post-login re-seed step.

3. **What is the exact XML tag/attribute structure for a Model's category?**
   - What we know: pyquadcortex's catalog produces categories like "amp", "cab", "drive", "delay". Likely from an attribute or parent element in the XML.
   - What's unclear: Whether `category` is an explicit XML attribute or derived from a parent `<Category>` element.
   - Recommendation: Dump the first 100 lines of a live ModelRepo.xml to confirm structure before writing the parser.

4. **Do Archetype blocks' parameter wire indices match plugin UI parameter order?**
   - What we know: Manual-sourced parameter names (Gain, Bass, etc.) describe the UI. Wire indices come from ModelRepo.xml param positions.
   - What's unclear: Whether `param_index=0` = Gain on "The Clean Machine" or some other internal ordering.
   - Recommendation: This is a live-device-only question. The Phase 2 seeding task should dump the parsed params for one Archetype block and cross-check manually with the device.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | All | ✓ | 3.12.13 | — |
| sqlite3 (stdlib) | BlockCatalog | ✓ | 3.53.1 | — |
| FTS5 extension | Block search | ✓ | confirmed | — |
| tarfile (stdlib) | ModelRepo parse | ✓ | stdlib | — |
| xml.etree (stdlib) | ModelRepo parse | ✓ | stdlib | — |
| gzip (stdlib) | ModelRepo decompress | ✓ | stdlib | — |
| Live QC Device | ModelRepo seed | depends on hardware verify checkpoint | — | Use committed fixture payload (pyquadcortex pattern) |

**Missing dependencies with no fallback:**
- None for offline work. The only hardware dependency is the live device for initial seeding.

**Missing dependencies with fallback:**
- Live QC device: If unavailable, tests use a synthetic `model_repo_mini.xml` fixture with 10 synthetic block entries covering all categories. Seeding tests with real payload require `QCAI_HW_TEST=1` gate (same pattern as Phase 1 round-trip test).

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (confirmed in pyproject.toml) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/ -x -q --ignore=tests/hardware` |
| Full suite command | `uv run pytest tests/ -x -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| KB-01 | First run seeds catalog; second run skips seeding | unit | `pytest tests/test_catalog.py::test_seed_idempotent -x` | Wave 0 |
| KB-01 | FTS5 `lookup_by_category("amp")` returns results after seed | unit | `pytest tests/test_catalog.py::test_lookup_by_category_amp -x` | Wave 0 |
| KB-02 | Cory Wong blocks appear in catalog with correct category | unit | `pytest tests/test_catalog.py::test_archetype_cory_wong -x` | Wave 0 |
| KB-03 | Tim Henson blocks appear in catalog | unit | `pytest tests/test_catalog.py::test_archetype_tim_henson -x` | Wave 0 |
| KB-04 | Plini blocks appear in catalog | unit | `pytest tests/test_catalog.py::test_archetype_plini -x` | Wave 0 |
| KB-05 | John Mayer blocks appear in catalog | unit | `pytest tests/test_catalog.py::test_archetype_john_mayer -x` | Wave 0 |
| KB-05 | lookup for missing hash raises `BlockNotFoundError` (not None) | unit | `pytest tests/test_catalog.py::test_lookup_missing_hash_raises -x` | Wave 0 |
| KB-06 | 15 artist profiles load; all 5 tone categories present | unit | `pytest tests/test_artists.py::test_artist_profile_coverage -x` | Wave 0 |
| KB-01 | parse_model_repo_payload correctly handles clone inheritance | unit | `pytest tests/test_catalog_parser.py::test_clone_resolution -x` | Wave 0 |
| KB-01 | Symbolic bound values stored as NULL (not ValueError) | unit | `pytest tests/test_catalog_parser.py::test_symbolic_bounds_stored_as_null -x` | Wave 0 |

**Hardware-gated:**

| Req ID | Behavior | Test Type | Gate |
|--------|----------|-----------|------|
| KB-01 | Live device seeds catalog with real ModelRepo payload | integration | `QCAI_HW_TEST=1 pytest tests/hardware/test_catalog_hw.py` |
| KB-02–05 | Archetype blocks present in live device catalog | integration | `QCAI_HW_TEST=1 pytest tests/hardware/test_catalog_hw.py` |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/ -x -q --ignore=tests/hardware`
- **Per wave merge:** `uv run pytest tests/ -x -q --ignore=tests/hardware`
- **Phase gate:** Full suite including hardware tests if device available, then `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_catalog.py` — covers KB-01 through KB-05
- [ ] `tests/test_catalog_parser.py` — covers XML parsing, clone resolution, symbolic bounds
- [ ] `tests/test_artists.py` — covers KB-06
- [ ] `tests/fixtures/model_repo_mini.xml` — 10-entry synthetic ModelRepo.xml with entries for all block categories + 4 Archetype entries
- [ ] `src/qcai/errors.py` — `BlockNotFoundError`, `ArtistNotFoundError`
- [ ] `tests/hardware/test_catalog_hw.py` — hardware-gated catalog seed test

---

## Security Domain

> `security_enforcement` not explicitly disabled in config.json — section required.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | Catalog is local-only; no auth layer |
| V3 Session Management | No | Local SQLite; no session tokens |
| V4 Access Control | No | Single-user personal tool |
| V5 Input Validation | Yes | ModelRepo.xml from device — treat as untrusted bytes; use `ET.fromstring` with error handling |
| V6 Cryptography | No | No sensitive data persisted |

### Known Threat Patterns for SQLite + XML Parsing

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Malformed XML in ModelRepo.xml | Tampering | Wrap `ET.fromstring()` in try/except `ET.ParseError`; log and raise `CatalogParseError` |
| SQL injection via block name strings from XML | Tampering | Always use parameterized queries `cursor.execute(sql, (val,))` — never string formatting |
| Billion laughs / XML entity expansion | Denial of Service | Python's `xml.etree.ElementTree` does NOT expand external entities by default; safe for this use case |
| Oversized XML payload (device compromise) | Tampering | 556 KB is known-good size; log a warning if payload exceeds 2 MB before parsing |

---

## Sources

### Primary (HIGH confidence)
- pyquadcortex PR #80 — ModelRepo payload is gzip+tar wrapping ModelRepo.xml; committed fixture at ~46 KB compressed, ~556 KB decompressed; payload bytes not stable across reads [CITED: github.com/stokes-audio/pyquadcortex/pull/80]
- pyquadcortex PR #45 — Clone resolution required before parameter tuple building; affects ~169 cabs + 4 reverbs; child models use `clones` attribute and `replaces` entries [CITED: github.com/stokes-audio/pyquadcortex/pull/45]
- pyquadcortex PR #66 — Device catalog contains parameter floor values; `min_string` indicates off-position; symbolic bounds exist [CITED: github.com/stokes-audio/pyquadcortex/pull/66]
- pyquadcortex PR #74 — 527 parameters across 113 fixed option lists; `hidden="true"` and `type` attributes; `rotarySwitch`, `switch`, `comboBox`, `empty` widget types [CITED: github.com/stokes-audio/pyquadcortex/pull/74]
- Neural DSP official device list — Archetype QC block names confirmed [CITED: neuraldsp.com/device-list]
- Neural DSP John Mayer X manual — All amp/effect parameter names [CITED: neuraldsp.com/manual/archetype-john-mayer-x]
- Neural DSP Tim Henson X manual — All amp/effect parameter names [CITED: neuraldsp.com/manual/archetype-tim-henson-x]
- SQLite FTS5 — Available in sqlite 3.53.1 (project venv confirmed) [VERIFIED: uv run python FTS5 test]

### Secondary (MEDIUM confidence)
- Plini X parameters — from tonemirror.so + official Plini X manual PDF (binary; control names extracted via WebSearch cross-reference) [CITED: downloads.neuraldsp.com/file/archetype-plini-x-installers]
- Cory Wong X parameters — from WebSearch cross-reference of manuals.plus summaries + neuraldsp.com/device-list [CITED: neuraldsp.com/device-list; manuals.plus Cory Wong X manual summary]
- 633-device catalog count on CorOS 4.1 (up from 533 on 4.0) — from pyquadcortex PR search results [CITED: github.com/stokes-audio/pyquadcortex — PR search results]
- ModelRepo.xml block hash = `Model.hash` in protobuf preset (block identity confirmed) — from pyquadcortex changelog + PR #80 [CITED: github.com/stokes-audio/pyquadcortex/pull/80]

### Tertiary (LOW confidence / ASSUMED)
- Archetype block names in ModelRepo.xml include artist name strings (e.g. "Cory Wong Wah") — plausible but unconfirmed from live XML dump [ASSUMED]
- ModelRepo payload is pushed spontaneously during the 2s handshake settle window without requiring a second explicit READ [ASSUMED]
- XML tag/attribute names for category and clone relationship fields [ASSUMED — will be confirmed by dumping live XML]

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all stdlib; FTS5 confirmed available; zero new packages
- Architecture (catalog seeding): HIGH — based on pyquadcortex PR #80 direct evidence of gzip+tar+XML structure
- Architecture (clone resolution): HIGH — pyquadcortex PR #45 documents it concretely
- Archetype parameter names: HIGH for John Mayer X and Tim Henson X (direct from official online manuals); MEDIUM for Plini X and Cory Wong X (PDF binary; names confirmed via cross-reference)
- Archetype wire-index order: LOW — must be confirmed from live ModelRepo.xml dump
- Artist profile vocabulary: MEDIUM — author selection; plausible but requires user confirmation

**Research date:** 2026-11-30
**Valid until:** 2026-12-30 (catalog schema is stable; Archetype wire-index details need live confirmation during Phase 2 execution)
