# Architecture Patterns

**Domain:** AI-powered guitar preset builder for Neural DSP Quad Cortex (macOS, personal use)
**Researched:** 2026-11-29
**Confidence:** HIGH (protocol layer), MEDIUM (AI knowledge layer), HIGH (component boundaries)

---

## Recommended Architecture

The system is a four-layer stack with strict downward dependencies. Each layer has one job and talks only to the layer directly below it.

```
┌─────────────────────────────────────────────────────────────┐
│  4. INTERFACE LAYER                                         │
│     CLI entrypoint  |  future GUI hook                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  3. AI LAYER                                                │
│     ToneDirector: text→ToneSpec                             │
│     ArtistStyler: artist name→style constraints             │
│     BlockPlanner: ToneSpec→PresetGraph                      │
│     CloudScraper: Cortex Cloud→preset snapshots             │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  2. KNOWLEDGE LAYER                                         │
│     BlockCatalog: canonical block definitions               │
│     ArtistProfiles: parameterized style profiles            │
│     IRLibrary: impulse response metadata                    │
│     PresetGraphModel: internal signal chain representation  │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  1. PROTOCOL LAYER                                          │
│     HIDTransport: raw USB-HID framing                       │
│     SessionManager: exclusive session + KeepAlive           │
│     ProtobufCodec: encode/decode BinaryPreset               │
│     CloudBrowser: Puppeteer Cortex Cloud automation         │
└─────────────────────────────────────────────────────────────┘
                           │
                     [Quad Cortex]
                     [Cortex Cloud]
```

**Data flows downward** (AI instructs Protocol). **State flows upward** (Protocol reports device state to Knowledge, Knowledge informs AI decisions). The AI layer never touches USB bytes; the Protocol layer never knows about artists.

---

## Component Boundaries

### Layer 1: Protocol Layer

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `HIDTransport` | Open/close USB HID interface 5 (VID 0x152A, PID 0x880A). Send/receive raw HID frames. Handle the 64-byte packet chunking required by the wire format. | `SessionManager` only |
| `SessionManager` | Establish/tear down exclusive session. Send periodic KeepAlive heartbeat. Detect Cortex Control conflicts. Manage connection state machine (DISCONNECTED → HANDSHAKING → ACTIVE → CLOSING). | `HIDTransport`, `ProtobufCodec` |
| `ProtobufCodec` | Encode `PresetGraph` → `BinaryPreset` protobuf bytes. Decode device responses → domain objects. Handle gzip compression layer. Negotiate schema against device CorOS version. | `SessionManager`, Knowledge Layer |
| `CloudBrowser` | Launch Puppeteer, authenticate to Cortex Cloud, search/browse presets, extract preset metadata and download links. Operates independently of USB session (no device required). | AI Layer directly |

**Critical constraint:** Only one process may hold the HID session. The `SessionManager` must check for Cortex Control before opening and must expose a clean `disconnect()` for graceful shutdown. Treat connection state as a resource guarded by a mutex-equivalent.

### Layer 2: Knowledge Layer

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `BlockCatalog` | Authoritative store of every block type (factory + 4 Archetype plugins). Schema: `{blockId, name, category, parameters[{name, min, max, default, unit, type}], isArchetype, archetypePlugin}`. Queried by AI layer. Source: extracted from device catalog + plugin manuals. | AI Layer |
| `ArtistProfiles` | Parameterized tone descriptions for known artists. Schema: `{artistId, name, era, style, signalChainTemplate, blockPreferences[{category, reasoning}], parameterHints[{blockCategory, paramName, targetRange, rationale}]}`. Not raw presets — stylistic constraints with reasoning. | AI Layer |
| `IRLibrary` | Catalog of available impulse responses with metadata (speaker type, mic position, cabinet brand, character descriptor). Used by AI when selecting cab blocks. | AI Layer |
| `PresetGraphModel` | TypeScript type definitions for the internal representation of a preset (see Data Model section below). The canonical intermediate format. | Protocol Layer (serialization), AI Layer (construction) |

**Storage decision:** Use a single SQLite file (`knowledge.db`) with better-sqlite3. No vector embeddings needed at MVP scale — the block catalog is small (<500 rows), artist profiles are <100 entries, and fuzzy text search with SQLite FTS5 is sufficient. Add sqlite-vec later if semantic search over large Cortex Cloud scrapes becomes necessary.

### Layer 3: AI Layer

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `ToneDirector` | Accepts free-text tone description ("warm jazz clean with subtle chorus") and returns a `ToneSpec` — a vendor-neutral intent object. Uses LLM structured output with Zod schema. Never writes protobuf. | Knowledge Layer (block lookup), LLM API |
| `ArtistStyler` | Accepts artist name + optional song/era qualifier. Returns style constraints that augment `ToneSpec` — block category preferences, parameter ranges, reasoning. | `ArtistProfiles`, LLM API |
| `BlockPlanner` | Converts `ToneSpec` + style constraints into a `PresetGraph` by selecting specific QC blocks, assigning grid positions (row/column), and setting parameter values within allowed ranges. Validates against `BlockCatalog` constraints before returning. | `BlockCatalog`, `PresetGraphModel` |
| `CloudScraper` | High-level orchestration over `CloudBrowser`. Accepts search queries, returns structured preset metadata. Optionally downloads presets for analysis/import. | `CloudBrowser` |

**LLM contract:** `ToneDirector` and `ArtistStyler` produce structured outputs only — no free-form preset XML or protobuf. The LLM writes intent; deterministic code translates intent to blocks. This prevents hallucinated block IDs or out-of-range parameter values from reaching the device.

### Layer 4: Interface Layer

A thin CLI (Node.js, commander or yargs) that wires the other layers together. No business logic here. Subcommands:

- `build "text description"` → calls ToneDirector → BlockPlanner → ProtobufCodec → writes to device
- `artist "John Mayer" --song "Gravity"` → calls ArtistStyler → ToneDirector → BlockPlanner → write
- `cloud search "ambient clean"` → calls CloudScraper → displays results
- `import <preset-file>` → reads .ndsp file → decodes → writes to slot

---

## Data Model: PresetGraph (Internal Representation)

This is the central intermediate format. Everything above Layer 1 uses this; only `ProtobufCodec` ever touches raw protobuf.

```typescript
// The QC grid: 4 rows × 8 columns
type GridPosition = { row: 0 | 1 | 2 | 3; column: 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 };

// A single block instance on the grid
interface BlockInstance {
  instanceId: string;           // local uuid, not device id
  blockId: string;              // matches BlockCatalog.blockId (device hash)
  position: GridPosition;
  bypass: boolean;
  params: Record<string, number | string>;  // paramName → value in display units
  sceneOverrides?: Record<SceneId, Partial<BlockInstance['params']>>;
}

// Signal routing: how rows connect
interface RouteEdge {
  fromRow: number;
  toRow: number;
  gainDb?: number;
}

// Split/merge routing blocks
interface SplitPoint {
  atColumn: number;
  fromRow: number;
  toRows: number[];
  type: 'stereo' | 'parallel';
}

interface MergePoint {
  atColumn: number;
  intoRow: number;
  fromRows: number[];
  mixBalance?: number;  // 0=A only, 1=B only, 0.5=equal
}

// Top-level preset
interface PresetGraph {
  name: string;
  tempo: number;
  activeScene: SceneId;
  blocks: BlockInstance[];
  splits: SplitPoint[];
  merges: MergePoint[];
  routes: RouteEdge[];
  metadata: {
    generatedFrom?: string;    // the original text prompt
    artistProfile?: string;    // artist id if derived from profile
    confidenceScore?: number;  // AI self-rating 0-1
  };
}
```

**Key design decisions:**
- Parameters are stored in **display units** (dB, Hz, %, named options) not normalized 0–1 wire values. `ProtobufCodec` does the normalization. This keeps the AI layer human-readable and debuggable.
- The model is **declarative not positional** — the AI declares what goes where and what parameters to use. `ProtobufCodec` handles the byte-offset directory the QC uses internally.
- Splits/merges are explicit objects, not implicit from row topology. This matches how `pyquadcortex` and `qc-web-ai-tone-builder` discovered the grid actually works.

---

## Abstraction Boundary: Protocol vs. Knowledge

The clearest lesson from `tonepush` (the Line 6 open-source editor) is: **the codec layer must have zero I/O and zero domain knowledge.** `ProtobufCodec` takes a `PresetGraph` and returns `Uint8Array`. It knows nothing about artists or tone quality.

The boundary is enforced by what crosses it:

```
Knowledge Layer                    Protocol Layer
─────────────────────              ──────────────────────
PresetGraph (typed TS)    →        BinaryPreset (Uint8Array)
BlockDefinition[]         →        (used only during codec init)
                          ←        DeviceCatalog (block hash registry)
                          ←        ConnectionState enum
```

The `DeviceCatalog` crosses upward once at session start. It maps device-internal block hashes to human-readable block IDs. `BlockCatalog` in the Knowledge Layer augments this with parameter specs not present in the device catalog.

---

## Data Flow: Text → Device

```
User: "Frusciante-style clean tone, single coil bridge pickup"
  │
  ▼
ToneDirector
  ├── Calls LLM with: system prompt (tone curriculum) + user text + ToneSpec schema
  ├── Receives: ToneSpec { style:"clean", brightness:"bright", compression:"light",
  │             ampFamily:"Fender", reverbType:"spring", chorusDepth:"none" }
  └── Validates schema (Zod)
  │
  ▼
ArtistStyler (invoked if artist detected)
  ├── Looks up "Frusciante" → ArtistProfile
  ├── Augments ToneSpec with style constraints:
  │   { preferredAmpBlocks:["Fender-style clean"], compressorTarget:"1176-style",
  │     midsEmphasis:"slightly scooped", brightSwitch:true }
  └── Returns augmented ToneSpec
  │
  ▼
BlockPlanner
  ├── Queries BlockCatalog: "Fender-style clean amps available" → [block IDs]
  ├── Builds grid assignment: row 0 = main chain, row 1 = parallel wet
  ├── Selects blocks: Input → Compressor(col 1) → Amp(col 3) → Cab(col 4) → Reverb(col 6) → Output
  ├── Sets parameters within catalog-validated ranges
  └── Returns PresetGraph (validated)
  │
  ▼
ProtobufCodec
  ├── Maps BlockInstance.blockId → device hash (via DeviceCatalog)
  ├── Converts display-unit params → normalized wire values
  ├── Encodes to BinaryPreset protobuf
  └── Gzips payload
  │
  ▼
SessionManager → HIDTransport → [Quad Cortex]
```

---

## How Existing Editors Architecture This

Research on `tonepush` (Line 6 HX open-source editor), `pyquadcortex`, `patchbridge`, and `qc-web-ai-tone-builder` reveals a consistent three-tier pattern used by every serious reverse-engineered editor:

| Tier | tonepush name | pyquadcortex name | This project |
|------|--------------|-------------------|-------------|
| Transport | `hx-usb` crate | `protocol` namespace | `HIDTransport` |
| Pure codec | `hx-proto` crate (no I/O) | `protocol/proto/` | `ProtobufCodec` |
| Domain model | `tonepush-cli` / `tonepush-gui` | `pyquadcortex` namespace | Knowledge + AI layers |

The consistent lesson: **keep the codec pure** (no I/O, no business logic). `tonepush` documents this explicitly: `hx-proto` can be "reused from a test, a capture decoder, or an Android shim without dragging a transport along."

The `d-led/guitar-modeler-mcp` project adds the AI-to-preset translation pattern and validates that **device-agnostic AI core + per-device backend** is the right decomposition. Their validation guards (level checking, parameter range enforcement) belong in `BlockPlanner`, not in the LLM prompt.

---

## Knowledge Base Storage Pattern

**Use SQLite with better-sqlite3, not JSON files.**

Rationale: The block catalog needs fast lookup by category, by blockId, by archetypePlugin. Artist profiles need partial-name search. Neither justifies a full vector database, but both are awkward as flat JSON.

Schema sketch:
```sql
-- Block catalog
CREATE TABLE blocks (
  block_id TEXT PRIMARY KEY,    -- device hash
  name TEXT NOT NULL,
  category TEXT NOT NULL,       -- "amp", "cab", "drive", "delay", etc.
  is_archetype INTEGER,
  archetype_plugin TEXT         -- "cory-wong", "tim-henson", etc.
);

CREATE TABLE block_params (
  block_id TEXT REFERENCES blocks(block_id),
  param_name TEXT NOT NULL,
  param_min REAL,
  param_max REAL,
  param_default REAL,
  param_unit TEXT,              -- "dB", "Hz", "%", "enum"
  enum_values TEXT              -- JSON array for discrete options
);

-- Artist profiles
CREATE TABLE artists (
  artist_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  style_json TEXT NOT NULL      -- full ArtistProfile as JSON blob
);

-- FTS index for block search
CREATE VIRTUAL TABLE blocks_fts USING fts5(name, category, content=blocks);

-- Cortex Cloud preset metadata (populated by CloudScraper)
CREATE TABLE cloud_presets (
  preset_id TEXT PRIMARY KEY,
  title TEXT,
  author TEXT,
  tags TEXT,                    -- JSON array
  downloaded_at TEXT,
  raw_json TEXT                 -- full API response
);
```

The `style_json` column stores the full `ArtistProfile` as a blob. Only query it by artist_id (exact match after FTS lookup on name). This avoids premature normalization while keeping search performant.

---

## Scalability Considerations

| Concern | Personal use (now) | Light sharing (later) |
|---------|-------------------|----------------------|
| DB size | SQLite file, <10 MB | Same — SQLite handles this |
| LLM calls | Direct API calls, synchronous | Add request queue |
| USB session | Single process, single device | No change needed |
| Cortex Cloud scraping | On-demand Puppeteer | Add caching layer, rate limiting |
| Knowledge updates | Manual block catalog refresh after CorOS update | Script to re-derive from device catalog |

---

## Anti-Patterns to Avoid

### Anti-Pattern 1: LLM Writes Protobuf Directly
**What goes wrong:** LLM generates block IDs that don't exist, parameter values outside valid ranges, or incorrect wire-format encoding. Corrupt bytes sent to device.
**Instead:** LLM writes only `ToneSpec` (vendor-neutral intent). `BlockPlanner` translates to valid QC blocks. `ProtobufCodec` handles binary.

### Anti-Pattern 2: Codec Has Business Logic
**What goes wrong:** You need to test the codec in isolation, or reuse it in a different tool. Business logic (e.g., "always add input gate") leaks into serialization, making the codec untestable independently.
**Instead:** `ProtobufCodec` is a pure function: `PresetGraph → Uint8Array` and `Uint8Array → PresetGraph`. No decisions, no defaults.

### Anti-Pattern 3: Knowledge Base as Static JSON Files
**What goes wrong:** Block lookup by multiple criteria requires loading everything into memory. Artist profile search is O(n). Adding indexing means rewriting file I/O.
**Instead:** SQLite from day one. better-sqlite3 is synchronous and has no server process — same operational simplicity as JSON files but with real query capability.

### Anti-Pattern 4: AI Layer Opens USB Directly
**What goes wrong:** Session lifecycle is managed inconsistently. Cortex Control can interrupt mid-generation. No clear point to close the session on error.
**Instead:** `SessionManager` owns the connection. AI layer receives a `DeviceSession` handle with explicit `open()` / `close()` / `write(preset)` methods. Session lifecycle is decoupled from preset generation.

### Anti-Pattern 5: Hardcoding Archetype Block IDs
**What goes wrong:** CorOS updates change block hashes. Your catalog is stale and preset writes fail silently or crash.
**Instead:** Derive block IDs from the device catalog on first connection (the QC reports its own block registry). Persist as `knowledge.db` rows. Re-derive after firmware updates.

---

## Build Order

Dependencies are strict: each phase requires the phase below to be complete.

### Phase 1: Protocol Foundation (prerequisite for everything)
Build in this order within the phase:
1. `HIDTransport` — raw HID open/read/write, no framing
2. `ProtobufCodec` (decode-only first) — load `.proto` definitions from qc-mcp, parse device responses
3. `SessionManager` — session handshake, KeepAlive loop, clean disconnect
4. Verification: connect, read current preset, decode it, print block list

**Gate:** You can round-trip a preset off the device and back. Without this, nothing else is testable.

### Phase 2: Knowledge Foundation
Build in this order:
1. SQLite schema + migrations
2. `BlockCatalog` seeder — connect to live device, pull catalog, write to DB
3. `ArtistProfiles` initial data — manually authored JSON for 10-15 artists, imported to DB
4. `IRLibrary` metadata — from device IR list

**Gate:** `BlockCatalog.lookupByCategory("amp")` returns correctly typed results. Artist profiles loadable by partial name.

### Phase 3: Codec Bidirectionality + Write Path
1. Extend `ProtobufCodec` with `encode()` path
2. Write a minimal `PresetGraph` by hand (1 amp, 1 cab, no routing)
3. Push to device, verify it appears correctly
4. Test round-trip: read preset → decode → re-encode → write back → unchanged

**Gate:** You can write a hand-constructed `PresetGraph` to the device and it works.

### Phase 4: AI Layer — BlockPlanner First
Build in this order:
1. `BlockPlanner` with no LLM — accepts a hand-written `ToneSpec`, validates against catalog, produces `PresetGraph`
2. Add `ToneDirector` — wires LLM structured output to `ToneSpec` schema (Zod)
3. Add `ArtistStyler` — wires artist lookup to constraint augmentation
4. End-to-end test: "warm blues clean" → device

**Gate:** "Build me a Fender clean preset" produces a preset on the device.

### Phase 5: Cortex Cloud
1. `CloudBrowser` — Puppeteer login, search, extract metadata
2. `CloudScraper` — higher-level search/download orchestration
3. Persist results to `cloud_presets` table

**Gate:** Can search and display Cortex Cloud results without USB connection.

### Phase 6: Interface Layer
1. CLI wiring of all subcommands
2. Error handling, session cleanup on SIGINT
3. Config file for LLM API key, default preset slot

**Gate:** All use cases accessible from terminal.

---

## Sources

- [qc-mcp — Protocol.md and repo structure](https://github.com/lexalex123/qc-mcp/blob/main/PROTOCOL.md) — HIGH confidence (primary protocol source)
- [pyquadcortex — Python QC library with two-layer API](https://github.com/stokes-audio/pyquadcortex) — HIGH confidence (domain model design)
- [tonepush — open-source HX editor with strict codec/transport separation](https://github.com/crmne/tonepush) — HIGH confidence (codec architecture)
- [patchbridge — QC iOS bridge with 3-tier transport/session/client](https://github.com/kanki6315/patchbridge) — HIGH confidence (session management)
- [qc-web-ai-tone-builder — read-only QC preset viewer](https://github.com/hydra134/qc-web-ai-tone-builder) — MEDIUM confidence (catalog model, parameter normalization)
- [d-led/guitar-modeler-mcp — device-agnostic AI + per-device backend](https://github.com/d-led/guitar-modeler-mcp) — MEDIUM confidence (AI layer architecture)
- [vishsubramanian.me — LLM tone generation with ToneDescriptor intermediate](https://vishsubramanian.me/lm-guitar-tone-generator-polychrome/) — MEDIUM confidence (AI intermediate representation pattern)
- [soundshed-guitar data models — PresetV2 directed acyclic graph signal model](https://github.com/webprofusion/soundshed-guitar/blob/main/docs/data-models.md) — MEDIUM confidence (PresetGraph design)
- [QCRemote — firmware bridge documenting preset catalog hierarchy](https://github.com/rrooding/QCRemote) — MEDIUM confidence (preset folder/catalog structure)
- [Quad Cortex User Manual — 4×8 grid, splits/merges, row architecture](https://neuraldsp.com/manual/quad-cortex) — HIGH confidence (official source)
- [TypeScript AI Agent Memory with SQLite-vec](https://www.sitepoint.com/multi-tier-ai-agent-memory-typescript-sqlite-vec/) — MEDIUM confidence (storage pattern)
