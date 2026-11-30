# Phase 3: AI Generation - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 3 delivers the AI generation layer: a `ToneDirector` (Claude API) that interprets natural language descriptions and artist references into a `ToneSpec`, and a `BlockPlanner` that validates and assembles a `PresetGraph` from that spec. The phase culminates in `qc build "<description>"` pushing a fully-configured, 8-scene, expression-pedal-assigned preset directly to the QC device. No cloud browsing (Phase 4), no CLI polish (Phase 5). The gate is a prompt like "Fender-style clean with spring reverb and slight breakup" producing a preset that pushes without protobuf errors and contains only catalog-validated block IDs.

</domain>

<decisions>
## Implementation Decisions

### Catalog Injection Strategy
- **D-01:** All 633 blocks from the catalog are injected into the LLM system prompt as a full enum. No category filtering, no tool-call lookup. CLAUDE.md's "full valid model ID list must be an enum in the system prompt" rule is followed strictly.
- **D-02:** Each enum entry uses the format: `0x{hash}: {name} | {category} | simulates: {simulates}`. The `simulates` field (e.g., "Marshall JCM800") is required for the LLM to reason about gear when matching artist/style descriptions. If `simulates` is null, omit the simulates field from that entry.
- **D-03:** Archetype blocks appear in the enum the same as factory blocks — no special prefix or marking. All blocks are peers in the enum.

### ToneSpec Schema
- **D-04:** `ToneSpec` is a fully typed dataclass handed from `ToneDirector` to `BlockPlanner`. It carries resolved block hashes (not names): `amp_hash`, `cab_hash`, `effects: list[EffectSpec]`, `scene_config: list[SceneSpec]`, `stomp_groups: list[StompGroup]`, `expression_pedal: ExpressionSpec`, `global_settings: GlobalSettings`. BlockPlanner assembles PresetGraph from hashes — no catalog lookups needed after ToneSpec is built.
- **D-05:** The LLM decides scene names and stomp layout as part of ToneSpec generation. `SceneSpec` carries `name: str` and `bypass_states: dict[block_slot, bool]` per scene. `StompGroup` carries `stomp_index` and the block it controls.
- **D-06:** Artist pre-resolution: Python matches artist name mentions in the user's prompt against `ArtistProfiles` before calling the LLM. Only the matched `ArtistProfile` is injected into the system prompt (not the full 15-artist list). If no artist name is matched, no profile is injected and the LLM uses genre/style knowledge alone.

### User Flow
- **D-07:** `qc build "<description>"` pushes immediately with no confirmation step. The generated preset is editable in Cortex Control after pushing — it is a starting point to dial in, not a finished product. User flow: (1) close Cortex Control, (2) run `qc build`, (3) reopen Cortex Control to edit.
- **D-08:** After pushing, print a block summary to stdout: preset name, signal chain (block names in slot order), and all 8 scene names. This gives the user context before they open Cortex Control.
- **D-09:** The QC has 128 preset slots across 8 banks (A–H). AI-generated presets are written to dedicated AI bank(s) — up to 2 banks reserved exclusively for `qc build` output (configurable, default: banks G and H). Users can free space by moving presets in Cortex Control to other banks.
- **D-10:** When the first AI bank fills (all 8 slots taken), `qc build` spills to the second configured AI bank. After both banks are full, behavior is TBD (open question for planner — likely overwrite oldest or error with helpful message).

### Validation & Retry
- **D-11:** BlockPlanner validates every block hash in `ToneSpec` against the catalog before assembling `PresetGraph`. On invalid block hash: ToneDirector is called again with structured error feedback (e.g., "block 0xXXXX not in catalog — choose from these [amp] alternatives: ..."). Up to 3 retry attempts.
- **D-12:** If all 3 retry attempts fail: hard fail. Print the last invalid block names clearly, explain which category couldn't be satisfied, and suggest rephrasing the prompt. No partial push, no silent substitution.
- **D-13:** ToneSpec is structurally validated before BlockPlanner runs. Required structural rules: at least 1 amp, at least 1 cab, no duplicate effect types in the signal chain. Structural violations are fed back to ToneDirector as error messages in the same retry loop (D-11).

### Claude's Discretion
- Expression pedal assignment: AIGEN-03 requires expression pedal with min/max sweep range. The LLM determines what parameter to assign (volume or wah as appropriate) and the sweep range based on the tone description. This detail lives in `ToneSpec.expression_pedal`.
- Input impedance, noise gate threshold, and output routing (AIGEN-06 / global settings): LLM populates `ToneSpec.global_settings`. Planner derives these from the amp and tone character in the prompt.
- Signal chain column layout (which block goes in which of the 8 grid columns): LLM decides via ToneSpec, BlockPlanner maps to `BlockGraph.column`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` §AI Generation — AIGEN-01 through AIGEN-06 are the requirements for this phase
- `.planning/ROADMAP.md` §Phase 3 — Success criteria and phase boundary

### Architecture Constraints
- `CLAUDE.md` — Full list of hard constraints: LLM never sees protobuf, `tool_choice` enforced, block ID enum rule, `ProtobufCodec` is pure, layer separation diagram
- `.planning/phases/01-protocol-foundation/01-CONTEXT.md` — D-04: `alive()` probe before every write; D-03: session error handling; `ProtobufCodec` integration contract

### Knowledge Base (Phase 2 output — consumed by ToneDirector/BlockPlanner)
- `src/qcai/catalog.py` — `BlockCatalog` API: `lookup_by_hash()`, `lookup_by_category()`, `search()` — these are the only valid catalog query methods
- `src/qcai/artists.py` — `ArtistProfiles` API: `lookup(artist_id)`, `search_by_name(partial)` — artist pre-resolution entry point
- `src/qcai/models.py` — `PresetGraph`, `BlockGraph`, `ChainGraph`, `ParamGraph`, `StompAssignment`, `CatalogEntry`, `ArtistProfile`, `ParamSpec` dataclass definitions — the full data model ToneSpec must map to
- `.planning/STATE.md` §Decisions — Archetype wire-index order confirmed from live QC 2026-11-30 (cory-wong, tim-henson, plini, john-mayer wire indices)

### Protocol Pitfalls
- `.planning/research/PITFALLS.md` — Pitfall 4: LLM hallucinated block IDs must never reach USB write path; Pitfall 1: `alive()` probe contract

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/qcai/catalog.py` — `BlockCatalog.search(query)` returns `list[CatalogEntry]` with `block_hash`, `name`, `category`, `simulates`, `params`. Use this to build the system prompt enum and to validate ToneSpec hashes.
- `src/qcai/artists.py` — `ArtistProfiles.search_by_name(partial)` for artist name matching in Python before LLM call.
- `src/qcai/models.py` — `PresetGraph` is the target output. `BlockGraph`, `ChainGraph`, `ParamGraph`, `StompAssignment` are all defined. `ToneSpec` does not exist yet — Phase 3 creates it.
- `src/qcai/codec.py` — `ProtobufCodec.encode(preset_graph) -> bytes` is pure and tested. BlockPlanner calls this after PresetGraph is assembled.
- `src/qcai/session.py` — `SessionManager.write_preset(preset_graph)` is the USB write entry point. Calls `alive()` probe internally (D-04 from Phase 1).

### Established Patterns
- Pure layer separation: `ProtobufCodec` has zero knowledge of business logic (enforced by CLAUDE.md). `ToneDirector` and `BlockPlanner` must follow the same pattern — no I/O mixing, no cross-layer state.
- Typed errors: `BlockNotFoundError` and `ArtistNotFoundError` are `KeyError` subclasses (Phase 2 pattern). Phase 3 should introduce `GenerationError`, `ValidationError` following the same convention.
- SQLite queries: all parameterized (no f-string SQL). Phase 3 adds no new DB writes — catalog is read-only after Phase 2 seeds it.
- Claude API with `tool_choice`: CLAUDE.md mandates `tool_choice` enforced. The structured `ToneSpec` output is the tool call response — ToneDirector wraps a single `generate_tone_spec` tool that the LLM must call.

### Integration Points
- `ToneDirector` reads from `BlockCatalog` (via `catalog.py`) and `ArtistProfiles` (via `artists.py`) to build the system prompt.
- `ToneDirector` calls the Claude API and returns `ToneSpec` (new dataclass, Phase 3 creates it in `models.py`).
- `BlockPlanner` takes `ToneSpec + BlockCatalog` → `PresetGraph`. No LLM involvement.
- `SessionManager.write_preset(preset_graph)` is the final step — existing Phase 1 method.
- CLI entry point `qc build` (Phase 5 adds the click command) — Phase 3 delivers the core generation function; Phase 5 wires the CLI surface.

</code_context>

<specifics>
## Specific Ideas

- The user confirmed: generated presets are editable in Cortex Control after push. The tool's role is to build a solid starting point — not a perfect final preset. This means block selection and signal chain quality matter more than pixel-perfect parameter tuning.
- Dedicated AI banks: banks G and H (configurable). Up to 16 AI preset slots before needing to free space. The tool tracks which slots are "AI-managed" — not Cortex Control's concern.
- Block summary output format should follow the same "dense but scannable" design philosophy from Phase 1 `qc read` output (D-05 from Phase 1 context).

</specifics>

<deferred>
## Deferred Ideas

- Artist/song name → signal chain resolution (e.g., "Tim Henson YVETTE tone" → known gear list → QC equivalent blocks) — this is AIGEN-V2-01, explicitly Phase 3+ or v2. Phase 3 uses pre-matched artist profiles only.
- Multiple AI preset banks beyond 2 — overwrite-oldest behavior when both banks fill — deferred to planner to decide the final fallback behavior.
- `qc build --slot 3A` flag for explicit slot targeting — deferred to Phase 5 CLI polish.
- `qc read --json` for raw PresetGraph export — previously deferred from Phase 1, still deferred to Phase 5.

</deferred>

---

*Phase: 3-AI Generation*
*Context gathered: 2026-11-30*
