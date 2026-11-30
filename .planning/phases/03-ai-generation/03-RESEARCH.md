# Phase 3: AI Generation - Research

**Researched:** 2026-11-30
**Domain:** Claude API tool_use / Python dataclasses / AI preset generation
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** All 633 blocks injected into the LLM system prompt as a full enum. No category filtering, no tool-call lookup.
- **D-02:** Enum format: `0x{hash}: {name} | {category} | simulates: {simulates}`. Omit `simulates:` field for null entries.
- **D-03:** Archetype blocks appear in the enum the same as factory blocks — no special prefix.
- **D-04:** `ToneSpec` is a fully typed dataclass with resolved block hashes: `amp_hash`, `cab_hash`, `effects: list[EffectSpec]`, `scene_config: list[SceneSpec]`, `stomp_groups: list[StompGroup]`, `expression_pedal: ExpressionSpec`, `global_settings: GlobalSettings`. BlockPlanner assembles PresetGraph from hashes — no catalog lookups after ToneSpec is built.
- **D-05:** LLM decides scene names and stomp layout as part of ToneSpec generation. `SceneSpec` carries `name: str` and `bypass_states: dict[block_slot, bool]`. `StompGroup` carries `stomp_index` and controlled block.
- **D-06:** Artist pre-resolution: Python matches artist name mentions against `ArtistProfiles` before calling the LLM. Only matched `ArtistProfile` injected. No match → no profile injected.
- **D-07:** `qc build "<description>"` pushes immediately — no confirmation step.
- **D-08:** After pushing, print block summary to stdout: preset name, signal chain (block names in slot order), all 8 scene names.
- **D-09:** Dedicated AI banks G and H (configurable, up to 2 banks). `qc build` writes to next available slot in AI banks.
- **D-10:** When first AI bank fills, spill to second. When both full: TBD — planner to decide (overwrite oldest or error).
- **D-11:** BlockPlanner validates every block hash against catalog before assembling PresetGraph. On invalid hash: retry ToneDirector with structured error feedback (category alternatives listed). Up to 3 retries.
- **D-12:** Hard fail after 3 retries. Print last invalid block names, explain which category failed, suggest rephrasing. No partial push, no silent substitution.
- **D-13:** ToneSpec structural validation before BlockPlanner runs: at least 1 amp, at least 1 cab, no duplicate effect types. Structural violations fed back to ToneDirector in same retry loop.

### Claude's Discretion

- Expression pedal assignment: LLM determines parameter (volume or wah) and min/max sweep range based on tone description. Lives in `ToneSpec.expression_pedal`.
- Input impedance, noise gate threshold, output routing (global settings / AIGEN-06): LLM populates `ToneSpec.global_settings`. Derives from amp and tone character.
- Signal chain column layout (which block goes in which of the 8 grid columns): LLM decides via ToneSpec, BlockPlanner maps to `BlockGraph.column`.

### Deferred Ideas (OUT OF SCOPE)

- Artist/song name → signal chain resolution (AIGEN-V2-01)
- Multiple AI preset banks beyond 2 / overwrite-oldest behavior — planner decides fallback
- `qc build --slot 3A` explicit slot targeting — Phase 5
- `qc read --json` raw export — Phase 5
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AIGEN-01 | Natural language description → valid, pushable QC preset | ToneDirector (Claude API tool_use) + BlockPlanner + SessionManager.write_preset |
| AIGEN-02 | Generated presets contain only catalog-validated block IDs | D-11/D-12: BlockPlanner hash validation + 3-retry loop with structured feedback |
| AIGEN-03 | AI assigns expression pedal with min/max sweep range | ExpressionSpec in ToneSpec; LLM populates via tool call schema |
| AIGEN-04 | AI scaffolds all 8 scenes with meaningful names and bypass states | SceneSpec list[8] in ToneSpec; LLM populates scene names + bypass_states dict |
| AIGEN-05 | AI assigns blocks to stomp footswitches with logical groupings | StompGroup list in ToneSpec; BlockPlanner maps to PresetGraph.stomp_assignments |
| AIGEN-06 | AI configures global settings: input impedance, noise gate, output routing | GlobalSettings dataclass in ToneSpec; LLM populates |
</phase_requirements>

---

## Summary

Phase 3 adds the AI generation layer that sits between the user's natural language prompt and the USB write path. The core loop is: Python pre-resolves artist references → Claude API (tool_use enforced) generates a typed `ToneSpec` → BlockPlanner validates hashes and assembles `PresetGraph` → `SessionManager.write_preset()` pushes to the device.

The critical technical challenge is **catalog grounding**: 633 block hashes must be presented to the LLM as a closed enum in the system prompt, and every hash the LLM picks must be validated against `BlockCatalog` before any bytes reach USB. The retry mechanism (up to 3 calls with structured error feedback) handles the case where the LLM selects a valid-looking but incorrect hash.

The second challenge is **schema design for ToneSpec**: the tool's `input_schema` must express all required fields (amp_hash, cab_hash, effects, scenes, stomps, expression pedal, global settings) as a JSON Schema object. The LLM returns these as a `tool_use` block; `ToneDirector` extracts `tool_use.input` and builds the `ToneSpec` dataclass from it.

**Primary recommendation:** Implement `ToneDirector` as a single class with `generate(prompt) -> ToneSpec`. It owns the system prompt builder (catalog enum + optional artist profile), the API call with `tool_choice={"type": "tool", "name": "generate_tone_spec"}`, and the retry loop. `BlockPlanner` is a pure function-style class that takes `ToneSpec + BlockCatalog → PresetGraph` with no API involvement.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Artist name matching | AI Layer (Python pre-resolution) | Knowledge Layer (ArtistProfiles) | Python LIKE query before LLM call; LLM never does string matching against the artist list |
| Block catalog enum injection | AI Layer (ToneDirector) | Knowledge Layer (BlockCatalog) | ToneDirector reads catalog to build system prompt; catalog is read-only after Phase 2 seeds it |
| Tone intent generation | AI Layer (ToneDirector) | — | Claude API with tool_use enforced; returns ToneSpec |
| Hash validation | AI Layer (BlockPlanner) | Knowledge Layer (BlockCatalog) | BlockPlanner calls catalog.lookup_by_hash(); catalog owns authoritative hash list |
| PresetGraph assembly | AI Layer (BlockPlanner) | — | Pure transformation: ToneSpec → PresetGraph, no I/O |
| USB write | Protocol Layer (SessionManager) | — | write_preset() with alive() probe; already implemented Phase 1 |
| AI bank slot tracking | AI Layer (bank manager) | — | Tracks which slots G/H are occupied; persists to a lightweight state file |
| Block summary output | CLI Layer | AI Layer | _format_preset() pattern from Phase 1; Phase 3 adds block-name lookup using catalog |
| Retry + feedback loop | AI Layer (ToneDirector) | — | Calls LLM with structured error messages; up to 3 attempts |

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `anthropic` | `>=1.0` (latest: 0.125.0; installed: 0.117.0) | Claude API client | CLAUDE.md mandates; `tool_choice` enforced pattern supported |
| `dataclasses` | stdlib | ToneSpec, EffectSpec, SceneSpec, etc. | Existing project pattern (models.py uses `@dataclass` throughout) |
| `json` | stdlib | Deserialize tool_use.input dict → ToneSpec fields | No external dep needed |

[VERIFIED: PyPI] `anthropic` 0.125.0 is the latest on PyPI as of 2026-11-30. Project currently pins `>=1.0` in pyproject.toml — no ceiling, so `uv` will resolve to latest compatible.

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `sqlite3` | stdlib | AI bank slot state persistence | Track which slots G/H are written, avoid re-scanning device |
| `pathlib` | stdlib | Config path resolution | Consistent with rest of project |

### No New External Packages Required

Phase 3 requires zero new PyPI dependencies. All needs are met by:
- `anthropic` (already in CLAUDE.md stack)
- `dataclasses` / `json` / `sqlite3` / `pathlib` (stdlib)
- Existing Phase 1+2 modules (`catalog.py`, `artists.py`, `session.py`, `codec.py`, `models.py`)

The `anthropic` package must be added to `pyproject.toml` dependencies (currently only `protobuf`, `click`, `rich` are listed).

**pyproject.toml update needed:**
```toml
dependencies = [
    "protobuf>=5.0,<8",
    "anthropic>=0.117.0",
    "click>=8.0",
    "rich>=13.0",
]
```

---

## Package Legitimacy Audit

> slopcheck was not available at research time. The single new package is verified below via authoritative source.

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| `anthropic` | PyPI | 3+ years | Very high | github.com/anthropics/anthropic-sdk-python | N/A (official Anthropic SDK — authoritative source) | Approved [VERIFIED: PyPI + official Anthropic docs] |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

`anthropic` is the official Python SDK published by Anthropic. Confirmed via official Anthropic documentation at `platform.claude.com`. Registry existence cross-confirmed: PyPI version 0.125.0.

---

## Architecture Patterns

### System Architecture Diagram

```
User Prompt
     │
     ▼
[artist_preresolution]  ← ArtistProfiles.search_by_name(partial)
     │ optional ArtistProfile
     ▼
[ToneDirector.generate(prompt)]
     │  builds system prompt:
     │   - 633-block enum (BlockCatalog.lookup_by_category * N)
     │   - optional ArtistProfile JSON
     │  calls: client.messages.create(
     │    tools=[generate_tone_spec tool],
     │    tool_choice={"type":"tool","name":"generate_tone_spec"}
     │  )
     │
     ▼
[Claude API] ─── returns tool_use block ──→ tool_use.input dict
     │
     ▼
[ToneSpec] ← deserialized from tool_use.input
     │
     ▼
[structural_validate(ToneSpec)]  ← at least 1 amp, 1 cab, no duplicate effects
     │  if invalid: retry with error message (up to 3 total)
     │
     ▼
[BlockPlanner.assemble(ToneSpec, BlockCatalog)]
     │  for each hash in ToneSpec:
     │    catalog.lookup_by_hash(hash)  ← raises BlockNotFoundError if invalid
     │  if BlockNotFoundError: retry ToneDirector with feedback (up to 3 total)
     │
     ▼
[PresetGraph]
     │
     ▼
[AI bank slot resolver]  ← scans slots G0-G7, H0-H7 for first open slot
     │
     ▼
[SessionManager.write_preset(preset_graph)]
     │  alive() probe → encode → GridMessage UPDATE → USB
     │
     ▼
[stdout block summary]
  preset name | signal chain | 8 scene names
```

### Recommended Project Structure

```
src/qcai/
├── tone_director.py     # ToneDirector: prompt → ToneSpec (Claude API)
├── block_planner.py     # BlockPlanner: ToneSpec → PresetGraph (pure, no API)
├── tone_spec.py         # ToneSpec, EffectSpec, SceneSpec, StompGroup,
│                        # ExpressionSpec, GlobalSettings dataclasses
├── ai_banks.py          # AIBankManager: slot tracking for banks G and H
├── errors.py            # + GenerationError, ValidationError (extend existing)
├── models.py            # (existing — no changes needed in Phase 3)
├── catalog.py           # (existing)
├── artists.py           # (existing)
└── session.py           # (existing)
```

### Pattern 1: ToneDirector — Enforced Tool Call

**What:** Single API call with `tool_choice={"type": "tool", "name": "generate_tone_spec"}`. The response always starts with a `tool_use` block; there is no prose before it.

**When to use:** Any time you need a structured output from Claude where the structure is mandatory, not optional.

**Supported models:** `tool_choice={"type": "tool"}` is supported on `claude-opus-5`, `claude-opus-4-x`, `claude-sonnet-4-5`, `claude-haiku-4-5` and similar. It is NOT supported on `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-sonnet-5`, `claude-fable-5-x`, `claude-mythos-5-x` — these return a 400 error. Use `claude-sonnet-4-5` or `claude-haiku-4-5` for forced tool use.

[VERIFIED: platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools] "Claude Fable 5.2, Claude Mythos 5.2, Claude Opus 5.5, Claude Sonnet 5.5, Claude Fable 5.1, and Claude Mythos 5.1 — `any` and `tool` return a 400 error."

```python
# Source: platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (Forcing tool use)
import anthropic
import json
from qcai.tone_spec import ToneSpec, build_tone_spec_schema

client = anthropic.Anthropic()

tools = [
    {
        "name": "generate_tone_spec",
        "description": (
            "Generate a complete ToneSpec for a Quad Cortex preset from a natural language "
            "tone description. Select ALL block hashes from the provided catalog enum ONLY. "
            "Never invent block hashes. Return exactly one amp_hash, one cab_hash, and "
            "between 2 and 6 effects. Include all 8 scenes with meaningful names."
        ),
        "input_schema": build_tone_spec_schema(),  # returns a JSON Schema dict
    }
]

response = client.messages.create(
    model="claude-haiku-4-5-20251001",  # supports tool_choice=tool
    max_tokens=4096,
    system=system_prompt,  # contains 633-block enum + optional artist profile
    tools=tools,
    tool_choice={"type": "tool", "name": "generate_tone_spec"},
    messages=[{"role": "user", "content": user_prompt}],
)

# Response always starts with tool_use block when tool_choice=tool
tool_use = next(b for b in response.content if b.type == "tool_use")
raw_input: dict = tool_use.input  # already parsed dict, not JSON string
tone_spec = ToneSpec.from_dict(raw_input)
```

### Pattern 2: Retry Loop with Structured Error Feedback

**What:** When BlockPlanner raises `BlockNotFoundError` or structural validation fails, rebuild the messages list with the error as a `tool_result` and call again. Reuse the same `tool_use_id`.

**When to use:** D-11 / D-12: up to 3 total attempts (initial + 2 retries).

```python
# Source: derived from platform.claude.com tool use handle-tool-calls pattern
def _retry_with_error(
    client, messages, tools, tool_use_id: str, error_msg: str, attempt: int
) -> dict:
    """Append error feedback and re-call. Returns new tool_use.input dict."""
    messages = messages + [
        {"role": "assistant", "content": [
            {"type": "tool_use", "id": tool_use_id, "name": "generate_tone_spec",
             "input": {}}  # echo prior call
        ]},
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tool_use_id,
             "is_error": True,
             "content": error_msg}
        ]},
    ]
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        tools=tools,
        tool_choice={"type": "tool", "name": "generate_tone_spec"},
        messages=messages,
    )
    tool_use = next(b for b in response.content if b.type == "tool_use")
    return tool_use.input
```

**Error message format for block validation failure:**
```
Block 0xABCD1234 (category: amp) not found in catalog.
Valid amp blocks include:
  0x11223344: Brit 800 | amp | simulates: Marshall JCM800
  0x55667788: Fender Clean | amp | simulates: Fender Twin Reverb
  ... (top 10 alternatives by category)
Please choose an amp_hash from the catalog enum provided.
```

### Pattern 3: ToneSpec JSON Schema Construction

**What:** `build_tone_spec_schema()` returns a JSON Schema `dict` suitable for `input_schema`. Hashes are `integer` type (uint32). The 633-block enum cannot be in the schema `enum` constraint (too large; causes token explosion) — it lives in the system prompt instead.

**Key schema insight:** Use `integer` for hash fields (uint32 wire value), `number` for float parameters (0.0–1.0), `array` for effects/scenes/stomps. Do NOT use `format: "uint32"` — Claude's JSON Schema subset does not honor format constraints.

```python
# Source: derived from CONTEXT.md D-04 and official tool schema docs
def build_tone_spec_schema() -> dict:
    return {
        "type": "object",
        "required": [
            "amp_hash", "cab_hash", "effects",
            "scene_config", "stomp_groups",
            "expression_pedal", "global_settings"
        ],
        "properties": {
            "amp_hash": {
                "type": "integer",
                "description": "Block hash for the amp. Must be from the catalog enum."
            },
            "cab_hash": {
                "type": "integer",
                "description": "Block hash for the cab. Must be from the catalog enum."
            },
            "effects": {
                "type": "array",
                "description": "2-6 effects in signal chain order. No duplicate categories.",
                "items": {
                    "type": "object",
                    "required": ["block_hash", "category", "column"],
                    "properties": {
                        "block_hash": {"type": "integer"},
                        "category": {"type": "string"},
                        "column": {
                            "type": "integer",
                            "description": "Grid column 0-7 (amp typically col 4, cab col 5)"
                        },
                        "params": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["param_index", "value"],
                                "properties": {
                                    "param_index": {"type": "integer"},
                                    "value": {"type": "number"}
                                }
                            }
                        }
                    }
                }
            },
            "scene_config": {
                "type": "array",
                "description": "Exactly 8 scenes (Verse, Chorus, Lead, Heavy Lead, Ambient, Rhythm, Boost, Bypass).",
                "items": {
                    "type": "object",
                    "required": ["name", "bypass_states"],
                    "properties": {
                        "name": {"type": "string"},
                        "bypass_states": {
                            "type": "object",
                            "description": "block slot key (string) → bypassed bool"
                        }
                    }
                }
            },
            "stomp_groups": {
                "type": "array",
                "description": "Up to 8 stomp assignments. stomp_index 0-7 (A-H footswitches).",
                "items": {
                    "type": "object",
                    "required": ["stomp_index", "block_slot"],
                    "properties": {
                        "stomp_index": {"type": "integer"},
                        "block_slot": {"type": "string",
                                       "description": "e.g. 'drive_1', 'delay_1', 'reverb_1'"}
                    }
                }
            },
            "expression_pedal": {
                "type": "object",
                "required": ["block_slot", "param_index", "min_val", "max_val"],
                "properties": {
                    "block_slot": {"type": "string"},
                    "param_index": {"type": "integer"},
                    "min_val": {"type": "number", "description": "0.0-1.0 wire value"},
                    "max_val": {"type": "number", "description": "0.0-1.0 wire value"},
                    "assignment_type": {
                        "type": "string",
                        "description": "'volume' or 'wah'"
                    }
                }
            },
            "global_settings": {
                "type": "object",
                "required": ["input_impedance", "noise_gate_threshold", "output_routing"],
                "properties": {
                    "input_impedance": {
                        "type": "string",
                        "description": "e.g. '1MOhm' for single-coils, '230kOhm' for humbuckers"
                    },
                    "noise_gate_threshold": {
                        "type": "number",
                        "description": "0.0-1.0 wire value (0=off, higher=more gating)"
                    },
                    "output_routing": {
                        "type": "string",
                        "description": "'amp' (4-cable method) or 'pa' (direct to PA)"
                    }
                }
            }
        }
    }
```

### Pattern 4: Catalog Enum System Prompt Builder

**What:** Renders all 633 blocks into a compact text enum that fits in the system prompt without exceeding the model's context window.

**Token budget:** 633 blocks × ~20 tokens/line ≈ 12,600 tokens for the enum. Combined with system instructions (~500 tokens) and optional artist profile (~300 tokens), total system prompt is ~13,400 tokens. Well within claude-haiku-4-5 200k context. [ASSUMED — token count estimated, not measured]

```python
# Source: derived from CONTEXT.md D-01, D-02, D-03
def build_catalog_enum(catalog: "BlockCatalog") -> str:
    lines = ["## Available Blocks (catalog enum)\n"]
    lines.append("Use ONLY the hashes listed below. Never invent or modify hashes.\n")
    for category in sorted(catalog.list_categories()):
        lines.append(f"\n### {category.upper()}")
        for entry in catalog.lookup_by_category(category):
            if entry.simulates:
                lines.append(
                    f"  0x{entry.block_hash:08X}: {entry.name} | {category} | "
                    f"simulates: {entry.simulates}"
                )
            else:
                lines.append(
                    f"  0x{entry.block_hash:08X}: {entry.name} | {category}"
                )
    return "\n".join(lines)
```

### Pattern 5: AI Bank Slot Manager

**What:** Tracks which preset slots in banks G and H have been written by `qc build`. Persists state to a simple JSON file alongside the knowledge.db. Resolves "next available slot" without reading from device.

**Banks G and H mapping:** Bank G = slots 48-55 (0-based), Bank H = slots 56-63. QC has 8 banks × 8 slots = 64 slots total (banks A-H). [ASSUMED — QC bank/slot numbering convention needs verification against session protocol]

```python
# Source: CONTEXT.md D-09, D-10
class AIBankManager:
    """Tracks AI-managed preset slots in banks G and H."""

    BANKS = {"G": range(48, 56), "H": range(56, 64)}  # slot indices
    # NOTE: verify slot indices against QC protocol before implementing

    def __init__(self, state_path: pathlib.Path):
        self._path = state_path
        self._used: set[int] = set()
        self._load()

    def next_slot(self) -> int:
        """Return next available slot index, respecting bank order G then H."""
        for bank_name, bank_range in self.BANKS.items():
            for slot in bank_range:
                if slot not in self._used:
                    return slot
        raise NoAvailableSlotError("All AI bank slots are full (banks G and H)")

    def mark_used(self, slot: int) -> None:
        self._used.add(slot)
        self._save()
```

### Anti-Patterns to Avoid

- **Free-string block IDs in schema:** Do not use `"type": "string"` for hash fields — the LLM will hallucinate gear names. Use `"type": "integer"` only; the catalog enum in the system prompt provides the closed vocabulary.
- **Validating hashes after USB write:** Catalog validation MUST happen in BlockPlanner before `SessionManager.write_preset()` is called. CLAUDE.md: "Validate every generated PresetGraph against the catalog before any USB write."
- **LLM touching protobuf:** `ToneDirector` must never import `codec.py` or any `_pb2` module. Layer separation is enforced by CLAUDE.md.
- **Injecting all 15 artist profiles:** D-06 is explicit — only the matched profile is injected. Injecting all 15 adds ~4,500 tokens of irrelevant context and may confuse tone selection.
- **Using tool_choice="tool" on incompatible models:** `claude-opus-5-5`, `claude-sonnet-5-5`, and `claude-sonnet-5` return 400 for `tool_choice={"type":"tool"}`. Use `claude-haiku-4-5` or `claude-sonnet-4-5` for this phase's enforced tool call.
- **tool_use.input as a JSON string:** The Python SDK's `tool_use.input` attribute is already a parsed `dict`, not a JSON string. Do NOT call `json.loads()` on it — that double-decodes and raises `TypeError`.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Structured LLM output | Custom JSON parser / regex extraction | `tool_use` with `input_schema` | Schema enforcement at the API level; tool_use.input is already a typed dict |
| Hash validation | Custom hash registry / string comparison | `BlockCatalog.lookup_by_hash(hash)` raises `BlockNotFoundError` | Already implemented in Phase 2; tested |
| Artist name matching | Fuzzy string library | `ArtistProfiles.search_by_name(partial)` LIKE query | Already implemented in Phase 2; SQL LIKE is sufficient for 15 artists |
| Retry state machine | Custom retry decorator | Inline loop in `ToneDirector.generate()` | 3 retries is simple enough that a loop is clearer than a decorator; structured feedback needs context state |
| Protobuf encoding | Custom serialization | `ProtobufCodec.encode(preset_graph)` | Already implemented in Phase 1; pure, tested |
| USB write | Direct HID calls | `SessionManager.write_preset(graph)` | Phase 1 implementation with alive() probe; do not bypass |
| Bank slot state | Query QC device for current preset list | JSON state file (AIBankManager) | Device read is slow and requires USB session; state file is instant |

---

## Common Pitfalls

### Pitfall A: tool_choice="tool" Returns 400 on Latest Models

**What goes wrong:** `client.messages.create(tool_choice={"type":"tool","name":"generate_tone_spec"})` raises `anthropic.BadRequestError` with "Forced tool use not supported on this model."

**Why it happens:** As of the current Claude API (2026-10-21), `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-sonnet-5`, and several newer models explicitly reject `any`/`tool` tool_choice. The docs list this as a hard 400 error.

**How to avoid:** Use `claude-haiku-4-5-20251001` or `claude-sonnet-4-5-20250929` for the generation call. These models support `tool_choice={"type":"tool"}`. Document the model choice in `tone_director.py`.

**Warning signs:** `anthropic.BadRequestError` with error type `forced_tool_use_not_supported`.

[VERIFIED: platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools — "Forced tool use not supported" section]

### Pitfall B: Block Enum Token Explosion

**What goes wrong:** Including a full JSON `enum` array of 633 hashes in the `input_schema` for `amp_hash` bloats the tool definition by ~15,000 tokens per API call and may cause 400 errors or degraded generation quality.

**Why it happens:** JSON Schema `enum` arrays are injected verbatim into the tool system prompt. 633 entries × 10 chars = ~6,000 chars = ~1,500 tokens per field, times 2 fields (amp + cab) = ~3,000 extra tokens minimum. With full hash integers this grows further.

**How to avoid:** Keep the catalog enum in the system prompt as human-readable text (Pattern 4 above). The `input_schema` uses `"type": "integer"` for hash fields with no `enum` constraint. The description string in the schema points to the system prompt: "Must be from the catalog enum above."

**Warning signs:** API call takes unusually long; 400 error with "schema too large"; model echoes back hash values that don't match the enum.

### Pitfall C: ToneSpec Scene Count != 8

**What goes wrong:** LLM generates 6 or 7 `SceneSpec` entries instead of 8. `BlockPlanner` assembles a `PresetGraph` with fewer than 8 `scene_labels`. The device accepts it, but the preset loads with blank scene names for the missing scenes.

**Why it happens:** The LLM interprets "8 scenes" as a recommendation, not a hard constraint, unless the JSON Schema `minItems`/`maxItems` is set.

**How to avoid:** Set `"minItems": 8, "maxItems": 8` on the `scene_config` array in the JSON Schema. If the LLM still returns fewer (tool_choice enforced but schema not strictly validated on older models), `ToneDirector` must pad with default "Scene X" entries before passing to BlockPlanner.

**Warning signs:** `len(tone_spec.scene_config) != 8` check in structural validation triggers.

### Pitfall D: Duplicate Effect Categories in Signal Chain

**What goes wrong:** LLM generates two delay effects (e.g., `Tape Delay` and `Digital Delay`) in the same chain. When mapped to `PresetGraph`, both occupy adjacent columns and the preset works, but it violates D-13 and confuses the signal chain summary output.

**Why it happens:** The LLM optimizes for "good tone" rather than the structural uniqueness rule unless explicitly told.

**How to avoid:** D-13 structural validation must check `len({e.category for e in tone_spec.effects}) == len(tone_spec.effects)`. If duplicates found, include in the error feedback: "Effects list contains duplicate category 'delay'. Choose at most one block per category."

**Warning signs:** Set comprehension check fails in `_validate_structure()`.

### Pitfall E: AI Bank Slot State Drift

**What goes wrong:** The JSON state file says slot G3 is free, but the user manually wrote a preset there via Cortex Control. `qc build` overwrites their preset silently.

**Why it happens:** AI bank state is tracked by the tool, but the device state can be changed externally.

**How to avoid:** This is a known limitation acknowledged in D-09 (dedicated AI banks, users free space in Cortex Control by moving presets out). The tool's state file is the source of truth for AI-managed slots. Add a comment in `AIBankManager` documenting this design decision. For Phase 3, slot tracking is write-only (the tool writes, the user moves). Do not add read-back validation — that requires a full session handshake.

**Warning signs:** User reports "it overwrote my preset in bank G."

### Pitfall F: Pitfall 5 from PITFALLS.md — Hallucinated Block IDs

**What goes wrong:** LLM selects a hash that is syntactically an integer but doesn't exist in the catalog (e.g., `0x12345678` where that hash was never seeded). `BlockPlanner.assemble()` calls `catalog.lookup_by_hash()`, which raises `BlockNotFoundError`.

**Why it happens:** Even with the catalog enum in the system prompt, the LLM may interpolate between listed hashes or pick a value from training data.

**How to avoid:** D-11 retry loop is the primary defense. The error feedback must include category alternatives from the catalog so the LLM can pick a valid replacement. `BlockCatalog.lookup_by_category(entry.category)[:10]` provides the top 10 alternatives for the feedback message.

**Warning signs:** `BlockNotFoundError` raised in `BlockPlanner.assemble()` on first attempt.

---

## Code Examples

### Full ToneDirector.generate() flow

```python
# Source: derived from CONTEXT.md architecture + official Anthropic tool_use docs
class ToneDirector:
    """Interprets natural language descriptions into ToneSpec via Claude API."""

    _MODEL = "claude-haiku-4-5-20251001"  # supports tool_choice={"type":"tool"}
    _MAX_RETRIES = 3

    def __init__(self, catalog: BlockCatalog, profiles: ArtistProfiles):
        self._catalog = catalog
        self._profiles = profiles
        self._client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
        self._tools = [
            {
                "name": "generate_tone_spec",
                "description": TONE_SPEC_TOOL_DESCRIPTION,
                "input_schema": build_tone_spec_schema(),
            }
        ]

    def generate(self, prompt: str) -> "ToneSpec":
        """Generate a ToneSpec from a natural language prompt."""
        artist_profile = self._resolve_artist(prompt)
        system_prompt = self._build_system_prompt(artist_profile)

        messages = [{"role": "user", "content": prompt}]
        last_error: Exception | None = None

        for attempt in range(self._MAX_RETRIES):
            response = self._client.messages.create(
                model=self._MODEL,
                max_tokens=4096,
                system=system_prompt,
                tools=self._tools,
                tool_choice={"type": "tool", "name": "generate_tone_spec"},
                messages=messages,
            )
            tool_use_block = next(
                b for b in response.content if b.type == "tool_use"
            )
            raw: dict = tool_use_block.input  # already a dict, NOT a JSON string

            try:
                tone_spec = ToneSpec.from_dict(raw)
                _validate_structure(tone_spec)   # D-13
                return tone_spec
            except (ValidationError, BlockNotFoundError) as exc:
                last_error = exc
                error_msg = _format_error_feedback(exc, self._catalog)
                # Append tool_result with error for retry
                messages = messages + [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [
                        {"type": "tool_result",
                         "tool_use_id": tool_use_block.id,
                         "is_error": True,
                         "content": error_msg}
                    ]},
                ]

        raise GenerationError(
            f"Failed after {self._MAX_RETRIES} attempts. "
            f"Last error: {last_error}"
        ) from last_error

    def _resolve_artist(self, prompt: str) -> Optional["ArtistProfile"]:
        """Pre-resolution: match first artist name found in prompt."""
        # Simple word-by-word LIKE query; first match wins
        words = prompt.split()
        for i in range(len(words), 0, -1):
            partial = " ".join(words[:i])
            matches = self._profiles.search_by_name(partial)
            if matches:
                return matches[0]
        return None
```

### BlockPlanner.assemble()

```python
# Source: derived from CONTEXT.md D-04, D-11
class BlockPlanner:
    """Pure assembly: ToneSpec → PresetGraph. No LLM involvement."""

    def assemble(self, spec: "ToneSpec", catalog: "BlockCatalog") -> "PresetGraph":
        """Validate all hashes and build PresetGraph.

        Raises:
            BlockNotFoundError: if any hash in spec is not in catalog.
        """
        # Validate all hashes first (fail fast)
        amp_entry = catalog.lookup_by_hash(spec.amp_hash)
        cab_entry = catalog.lookup_by_hash(spec.cab_hash)
        effect_entries = [
            catalog.lookup_by_hash(e.block_hash) for e in spec.effects
        ]

        # Build signal chain (single row, row=0)
        chain = ChainGraph(row=0, in_portid=0, out_portid=0)
        for effect_spec, entry in zip(spec.effects, effect_entries):
            block = BlockGraph(
                model_hash=entry.block_hash,
                column=effect_spec.column,
                params=[
                    ParamGraph(index=p.param_index, float_value=p.value)
                    for p in (effect_spec.params or [])
                ],
            )
            chain.blocks.append(block)

        # Amp (column 4 by default; LLM may specify via ToneSpec)
        chain.blocks.append(BlockGraph(model_hash=amp_entry.block_hash, column=4))
        # Cab (column 5)
        chain.blocks.append(BlockGraph(model_hash=cab_entry.block_hash, column=5))
        chain.blocks.sort(key=lambda b: b.column)

        # Build PresetGraph
        graph = PresetGraph(
            name=f"AI: {_title_case(spec.tone_description[:30])}",
            chains=[chain],
            scene_labels=[s.name for s in spec.scene_config],
        )

        # Expression pedal assignment
        ep = spec.expression_pedal
        # Find the target block param and set expression assignment
        target_block = _find_block_in_chain(chain, ep.block_slot)
        if target_block:
            target_block.params.append(ParamGraph(
                index=ep.param_index,
                expression=0,  # expression pedal 0 = EXP 1
                expression_min=ep.min_val,
                expression_max=ep.max_val,
            ))

        # Stomp assignments
        for sg in spec.stomp_groups:
            stomped_block = _find_block_in_chain(chain, sg.block_slot)
            if stomped_block:
                graph.stomp_assignments.append(StompAssignment(
                    stomp_index=sg.stomp_index,
                    row=0,
                    column=stomped_block.column,
                ))

        return graph
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `response_format: {"type":"json_object"}` (JSON mode) | `tool_choice` with `input_schema` | Early 2024 | JSON mode guarantees valid JSON but NOT schema conformance; tool_use guarantees schema shape |
| Inject all artist profiles in every prompt | Pre-resolve artist name in Python; inject only matched profile | CONTEXT.md D-06 | Reduces system prompt tokens by ~4,000; keeps LLM focused on matched style |
| `tool_choice` on all models | `tool_choice` on specific older models only | 2026 (new models) | Newest models (claude-opus-5-5, sonnet-5-5) reject `any`/`tool` — must use claude-haiku-4-5 or claude-sonnet-4-5 |

**Deprecated/outdated:**
- `response_format: {"type":"json_schema","schema":...}` (Claude-specific structured outputs without tools): Replaced by tool_use for this use case because tool_use gives a named, typed call that maps cleanly to a dataclass.
- Claude API beta header `tools-2024-04-04`: No longer needed; tool_use is now GA.

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | 633 blocks × ~20 tokens/line ≈ 12,600 tokens for catalog enum | Architecture Patterns (Pattern 4) | If actual token count is higher, may need to split enum or use a more capable model with larger context |
| A2 | QC bank G = slots 48-55, bank H = slots 56-63 (0-based slot indexing) | Architecture Patterns (Pattern 5) | If slot numbering differs, `qc build` writes to wrong slots; needs verification against QC protocol or live device test |
| A3 | `claude-haiku-4-5-20251001` is the recommended model for `tool_choice={"type":"tool"}` | Standard Stack / Pattern 1 | Model may be deprecated or pricing may have changed; verify against current model list at platform.claude.com/docs/en/models/overview |
| A4 | `tool_use.input` from the Python SDK is a `dict`, not a JSON string | Code Examples | If SDK version < some threshold returns a string, `ToneSpec.from_dict()` will receive a string and fail |
| A5 | Signal chain is a single-row layout (row 0) for all generated presets | Code Examples (BlockPlanner) | QC supports 4-row chains; if multi-row is desired for routing, the schema needs a row field on each block |

---

## Open Questions (RESOLVED)

1. **D-10: Overwrite oldest vs error when both AI banks are full**
   - What we know: D-10 says "overwrite oldest or error with helpful message" — planner decides
   - What's unclear: Overwrite oldest requires tracking write timestamps in the state file; error is simpler but blocks user until they free space
   - Recommendation: Error with a helpful message is the safer default for Phase 3. Overwrite-oldest can be Phase 5. Error message should say exactly "Banks G and H are full. Move a preset in Cortex Control to free a slot."
   - **RESOLVED:** Error with D-10 message per plan 03-03-02 (`NoAvailableSlotError`)

2. **QC slot indexing for banks G and H**
   - What we know: QC has 8 banks × 8 slots = 64 total. Session protocol has setlist/slot fields.
   - What's unclear: Whether `write_preset(slot=48)` or `write_preset(setlist=6, slot=0)` is the correct API shape for bank G slot 0
   - Recommendation: Planner adds a task in Wave 0 or Wave 1 to verify slot addressing against the existing `session.py` write_preset method signature. The current `write_preset` takes a `PresetGraph` only — slot targeting may need to be added.
   - **RESOLVED:** Assumed Bank G = slots 48-55, Bank H = slots 56-63 per plan 03-03-02; verify on hardware at checkpoint 03-04-03

3. **ANTHROPIC_API_KEY environment variable convention**
   - What we know: `anthropic.Anthropic()` reads `ANTHROPIC_API_KEY` from env by default
   - What's unclear: Whether the project uses a `.env` file, `uv` env injection, or manual export
   - Recommendation: Planner adds an env var check at startup (not a hard fail — just warn if key missing before attempting generation)
   - **RESOLVED:** Raise `GenerationError` if unset; convention is manual `export ANTHROPIC_API_KEY=...` per plan 03-02-01 behavior test 1

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `anthropic` Python SDK | ToneDirector | ✓ | 0.117.0 (installed); 0.125.0 (latest) | — |
| `ANTHROPIC_API_KEY` env var | ToneDirector | Unknown (not checked at research time) | — | Error at generation time with helpful message |
| `pytest>=8` | Test suite | ✓ | In dev dependencies | — |
| `uv` | Package management | ✓ (project uses uv) | — | — |

**Missing dependencies with no fallback:**
- `ANTHROPIC_API_KEY`: must be set before `qc build` works. Add startup check.
- `anthropic` package must be added to `pyproject.toml` `[project.dependencies]` (currently only in CLAUDE.md stack, not in pyproject.toml).

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.x |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/ -x -q --ignore=tests/hardware` |
| Full suite command | `pytest tests/ -q --ignore=tests/hardware` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AIGEN-01 | `ToneDirector.generate()` returns a `ToneSpec` with valid hashes for a simple prompt | unit (mock API) | `pytest tests/test_tone_director.py::test_generate_returns_tone_spec -x` | ❌ Wave 0 |
| AIGEN-02 | `BlockPlanner.assemble()` raises `BlockNotFoundError` for an invalid hash | unit | `pytest tests/test_block_planner.py::test_invalid_hash_raises -x` | ❌ Wave 0 |
| AIGEN-02 | Retry loop calls LLM again with structured error on hash validation failure | unit (mock API) | `pytest tests/test_tone_director.py::test_retry_on_invalid_hash -x` | ❌ Wave 0 |
| AIGEN-02 | Hard fail after 3 retries raises `GenerationError` | unit (mock API) | `pytest tests/test_tone_director.py::test_hard_fail_after_3_retries -x` | ❌ Wave 0 |
| AIGEN-03 | Generated `ToneSpec.expression_pedal` has non-null `min_val`, `max_val`, `assignment_type` | unit (mock API) | `pytest tests/test_tone_director.py::test_expression_pedal_assigned -x` | ❌ Wave 0 |
| AIGEN-04 | `ToneSpec.scene_config` has exactly 8 entries with non-empty names | unit | `pytest tests/test_tone_spec.py::test_scene_config_exactly_8 -x` | ❌ Wave 0 |
| AIGEN-05 | `BlockPlanner.assemble()` creates `StompAssignment` entries for each `StompGroup` | unit | `pytest tests/test_block_planner.py::test_stomp_assignments_created -x` | ❌ Wave 0 |
| AIGEN-06 | `ToneSpec.global_settings` has all required fields populated | unit | `pytest tests/test_tone_spec.py::test_global_settings_complete -x` | ❌ Wave 0 |
| AIGEN-01 | End-to-end: mock API + real catalog → valid PresetGraph → ProtobufCodec.encode() succeeds | integration | `pytest tests/test_generation_integration.py::test_full_pipeline_no_device -x` | ❌ Wave 0 |

**Hardware gate test (run only with device connected):**

| Req ID | Behavior | Test Type | File |
|--------|----------|-----------|------|
| AIGEN-01 | `qc build "clean tone"` pushes preset to device without protobuf error | hw integration | `tests/hardware/test_generation_hw.py` ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/ -x -q --ignore=tests/hardware`
- **Per wave merge:** `pytest tests/ -q --ignore=tests/hardware`
- **Phase gate:** Full suite green + `HW_TESTS=1 pytest tests/hardware/test_generation_hw.py` before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_tone_director.py` — covers AIGEN-01, AIGEN-02 (retry), AIGEN-03
- [ ] `tests/test_block_planner.py` — covers AIGEN-02 (validation), AIGEN-05
- [ ] `tests/test_tone_spec.py` — covers AIGEN-04, AIGEN-06, structural validation
- [ ] `tests/test_generation_integration.py` — full pipeline with mock API + real catalog
- [ ] `tests/hardware/test_generation_hw.py` — hardware push gate
- [ ] `src/qcai/tone_spec.py` — `ToneSpec` and sub-dataclasses must exist before any test can import them
- [ ] `src/qcai/tone_director.py` — stub class needed for test skeleton
- [ ] `src/qcai/block_planner.py` — stub class needed for test skeleton
- [ ] `src/qcai/ai_banks.py` — stub class needed for AIBankManager tests
- [ ] `src/qcai/errors.py` — add `GenerationError`, `ValidationError` (extend existing module)

---

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | — |
| V3 Session Management | No (USB session handled by Phase 1) | — |
| V4 Access Control | No | — |
| V5 Input Validation | Yes | ToneSpec structural validation (D-13); BlockPlanner hash validation (D-11) |
| V6 Cryptography | No | — |

### Known Threat Patterns for This Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| LLM hallucinated block hash reaches USB write path | Tampering | BlockPlanner hash validation before `write_preset()`; never bypass |
| Prompt injection via tone description | Tampering | Tool_use schema constrains output shape; LLM cannot emit arbitrary code via tool call |
| Out-of-range parameter values (0.0–1.0 wire range violated) | Tampering | `ParamGraph.float_value` range check in `BlockPlanner.assemble()` before PresetGraph assembly |
| ANTHROPIC_API_KEY leakage | Information Disclosure | Never log `os.environ["ANTHROPIC_API_KEY"]`; SDK reads it internally |

---

## Project Constraints (from CLAUDE.md)

The following directives from `CLAUDE.md` are binding for this phase:

1. **LLM block ID constraint:** "Never let the LLM write block IDs as free-form strings. The full valid model ID list must be an enum in the system prompt. Validate every generated PresetGraph against the catalog before any USB write." → Enforced by D-01 (enum in system prompt) + D-11 (BlockPlanner validation).

2. **tool_choice enforced:** "LLM: `anthropic>=1.0` with structured tool use (`tool_choice` enforced)" → ToneDirector must use `tool_choice={"type":"tool","name":"generate_tone_spec"}`.

3. **ProtobufCodec is pure:** "No I/O, no defaults, no business logic." → `ToneDirector` and `BlockPlanner` must not import `codec.py`. Only `SessionManager.write_preset()` calls the codec.

4. **Layer separation:** "Protocol → Knowledge → AI → Interface. Downward data flow only. The LLM never sees protobuf. The codec never knows about artists." → `ToneDirector` and `BlockPlanner` are the AI layer; they call Knowledge layer (`catalog.py`, `artists.py`) but never the Protocol layer directly.

5. **alive() probe before writes:** "A wedged handle never throws — probe with `alive()` (150ms timeout) before every substantive write." → `SessionManager.write_preset()` already does this (Phase 1). Do not bypass.

6. **SQLite parameterized queries:** "All INSERT/SELECT statements use tuple parameters" → `AIBankManager`, if it uses SQLite, must follow the same pattern. The recommended JSON state file approach avoids this concern entirely.

---

## Sources

### Primary (HIGH confidence)

- `platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools` — `tool_choice` parameter options; `{"type":"tool","name":"..."}` syntax; model compatibility table for forced tool use; JSON Schema for `input_schema`; `input_examples` field
- `platform.claude.com/docs/en/agents-and-tools/tool-use/overview` — Full tool use round-trip; `tool_use.input` as parsed dict; response content block structure
- `/Users/hernanrosenblum/Documents/qc-tone-ai/src/qcai/models.py` — Existing `PresetGraph`, `BlockGraph`, `ChainGraph`, `ParamGraph`, `StompAssignment`, `CatalogEntry`, `ArtistProfile` dataclass definitions
- `/Users/hernanrosenblum/Documents/qc-tone-ai/src/qcai/catalog.py` — `BlockCatalog` API: `lookup_by_hash()`, `lookup_by_category()`, `search()`, `list_categories()`
- `/Users/hernanrosenblum/Documents/qc-tone-ai/src/qcai/artists.py` — `ArtistProfiles.search_by_name(partial)` LIKE query
- `/Users/hernanrosenblum/Documents/qc-tone-ai/src/qcai/session.py` — `SessionManager.write_preset()` signature; `alive()` probe contract
- `/Users/hernanrosenblum/Documents/qc-tone-ai/.planning/phases/03-ai-generation/03-CONTEXT.md` — All locked decisions D-01 through D-13
- `/Users/hernanrosenblum/Documents/qc-tone-ai/CLAUDE.md` — Hard constraints: tool_choice, enum rule, layer separation, ProtobufCodec purity

### Secondary (MEDIUM confidence)

- `/Users/hernanrosenblum/Documents/qc-tone-ai/.planning/research/PITFALLS.md` — Pitfall 5 (hallucinated block IDs), Pitfall 12 (semantic gap), Pitfall 16 (JSON mode vs schema-constrained) — from documented real-world LLM preset generation projects
- PyPI registry (`pip3 index versions anthropic`) — confirmed `anthropic` 0.125.0 latest, 0.117.0 installed

### Tertiary (LOW confidence / ASSUMED)

- Token count estimates for 633-block enum (~12,600 tokens) [A1] — estimated, not measured
- QC bank G/H slot indices (48-55, 56-63) [A2] — assumed from "8 banks × 8 slots" convention, not verified against session.py protocol

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — `anthropic` SDK confirmed on PyPI and in CLAUDE.md; all other deps are stdlib or Phase 1/2 existing code
- Architecture: HIGH — tool_use pattern verified against official docs; layer design confirmed from CONTEXT.md locked decisions
- Pitfalls: HIGH for model compatibility (verified docs); MEDIUM for token count estimates; HIGH for hash validation (from PITFALLS.md)

**Research date:** 2026-11-30
**Valid until:** 2026-12-14 (14 days — `tool_choice` model compatibility table changes with new model releases; recheck if any new claude-* models are used)
