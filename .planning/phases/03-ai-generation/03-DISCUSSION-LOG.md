# Phase 3: AI Generation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 3-AI Generation
**Areas discussed:** Catalog injection strategy, ToneSpec schema, User flow after generation, Validation & retry behavior

---

## Catalog Injection Strategy

### How should the LLM know which block IDs are valid?

| Option | Description | Selected |
|--------|-------------|----------|
| Full enum — all 633 blocks in system prompt | Exactly what CLAUDE.md prescribes. Max constraint, no hallucination possible. Claude API prompt caching handles the size. | ✓ |
| Category-filtered subset | Based on prompt content — inject only relevant categories. Smaller prompt, more flexible. | |
| Tool call: LLM requests blocks | LLM calls catalog_search() tool. Max flexibility, adds round-trip. | |

**User's choice:** Full enum — all 633 blocks in system prompt
**Notes:** CLAUDE.md's constraint is followed strictly.

### What format should each enum entry take?

| Option | Description | Selected |
|--------|-------------|----------|
| hash + name + category + simulates | Full context including real-world gear name. Best LLM accuracy for style/artist matching. | ✓ |
| hash + name + category only | Smaller prompt, LLM must guess from block name alone. | |
| You decide | Claude picks format. | |

**User's choice:** hash + name + category + simulates

### Should Archetype blocks be presented differently?

| Option | Description | Selected |
|--------|-------------|----------|
| Flagged separately: ARCHETYPE prefix + plugin name | Signals LLM that extra parameter knowledge is available for these blocks. | |
| Same as factory blocks, no special marking | All blocks are peers in the enum. | ✓ |
| You decide | Claude picks. | |

**User's choice:** Same as factory blocks, no special marking

---

## ToneSpec Schema

### What does ToneDirector hand to BlockPlanner?

| Option | Description | Selected |
|--------|-------------|----------|
| Fully typed struct: amp_hash, cab_hash, effects list, scene_config, stomp_groups | ToneDirector resolves everything to block hashes. BlockPlanner just assembles. Clear boundary, most testable. | ✓ |
| Intent + hints: style_tags, tone_category, preferred blocks (names not hashes) | ToneDirector captures intent; BlockPlanner still does catalog lookup. | |
| Freeform JSON | Max flexibility, harder to validate. | |

**User's choice:** Fully typed struct

### Scene names and stomp layout: LLM or rule-based?

| Option | Description | Selected |
|--------|-------------|----------|
| LLM decides scene names and stomp layout (in ToneSpec) | Scenes feel intentional and tone-aware. LLM generates "Verse Clean, Chorus Crunch..." | ✓ |
| BlockPlanner applies default templates from tone category | Consistent, faster, easier to test. | |
| Hybrid: LLM names the scenes, BlockPlanner handles bypass states | Splits creative vs. mechanical work. | |

**User's choice:** LLM decides scene names and stomp layout

### How should artist profiles feed into ToneDirector?

| Option | Description | Selected |
|--------|-------------|----------|
| Full artist profiles injected into system prompt | All 15 profiles in every call. Richer reasoning, bigger prompt. | |
| Pre-resolution: match artist name in Python, inject only the matched profile | Targeted injection — only the matched profile. | ✓ |
| No pre-injection: LLM uses genre/style knowledge | Simplest, no artist data injected. | |

**User's choice:** Pre-resolution — Python matches artist name, injects only matched profile

---

## User Flow After Generation

### What does `qc build` do when finished generating?

| Option | Description | Selected |
|--------|-------------|----------|
| Push immediately — no confirmation | Generate and push in one shot. | ✓ |
| Show summary, then confirm before pushing | Print block list + scene names, ask "Push to device? [y/N]". | |
| Generate only — saves to file, push separately | Phase 3 generates only; Phase 5 wires end-to-end. | |

**User's choice:** Push immediately — no confirmation
**Notes:** User asked "is the preset editable in Cortex Control?" — yes, it is. Generated preset is a starting point to dial in. User flow: close Cortex Control → `qc build` → reopen Cortex Control to edit.

### What output should `qc build` print?

| Option | Description | Selected |
|--------|-------------|----------|
| Push immediately, print a block summary after | Preset name, signal chain (block names), all 8 scene names. | ✓ |
| Push immediately, minimal output | Just "Preset pushed: [name]". | |
| Show summary first and confirm before push | — | |

**User's choice:** Print a block summary after pushing

### Where should the generated preset slot on the device?

| Option | Description | Selected |
|--------|-------------|----------|
| Always slot 1 (bank A, preset 1) | Dead simple scratch slot. | |
| Configurable slot via flag: `qc build "..." --slot 3A` | User controls slot. | |
| You decide | Claude picks. | |

**User's choice:** "Dedicate an empty bank to it, let's say up to 2 8-preset banks. If user wants to free up space in those banks they can move the preset to another bank."
**Notes:** Dedicated AI banks (default: banks G and H). Up to 16 AI preset slots. User frees space via Cortex Control.

### When AI bank fills up?

| Option | Description | Selected |
|--------|-------------|----------|
| Overwrite oldest AI-generated preset | LRU behavior — transparent. | |
| Spill to second bank (if configured) | Fill bank 1, then start bank 2. | ✓ |
| Error: AI bank full | Never auto-overwrite, user decides. | |

**User's choice:** Spill to second bank (if configured)

---

## Validation & Retry Behavior

### On invalid block hash from LLM?

| Option | Description | Selected |
|--------|-------------|----------|
| Silent retry — feed error back to LLM, up to 3 attempts | Transparent to user. Adds latency only on failure. | ✓ |
| Hard fail — raise error, don't push | Simplest. Requires user intervention. | |
| Substitute closest match from catalog | Risky — substitution may not match intent. | |

**User's choice:** Silent retry, up to 3 attempts with structured error feedback

### If all 3 retries fail?

| Option | Description | Selected |
|--------|-------------|----------|
| Hard fail with explanation — print invalid blocks, suggest rephrasing | Most honest. User reruns with clearer prompt. | ✓ |
| Partial push — substitute valid closest-match after 3 failures | Never silently deviate from intent. | |
| You decide | — | |

**User's choice:** Hard fail with explanation

### ToneSpec structural validation before BlockPlanner?

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — ToneSpec validation before BlockPlanner, errors fed back to LLM | Catches structural issues early (no amp, duplicate effects). | ✓ |
| No — let BlockPlanner handle all structural checks | Simpler, all validation in one place. | |
| You decide | — | |

**User's choice:** Yes — validate ToneSpec structure first, feed violations back to LLM in retry loop

---

## Claude's Discretion

- Expression pedal assignment (parameter, min/max sweep) — LLM decides based on tone description
- Input impedance, noise gate threshold, output routing (global settings) — LLM decides via ToneSpec.global_settings
- Signal chain column layout — LLM decides via ToneSpec, BlockPlanner maps to BlockGraph.column
- Full fallback behavior when both AI banks are full (overwrite oldest or error) — deferred to planner

## Deferred Ideas

- Artist/song → gear list → QC equivalent blocks (AIGEN-V2-01) — not Phase 3
- More than 2 AI banks / overwrite-oldest behavior — planner decision
- `qc build --slot 3A` explicit slot flag — Phase 5 CLI polish
- `qc read --json` raw export — Phase 5 (previously deferred from Phase 1)
