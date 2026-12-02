# Phase 4: Cortex Cloud - Context

**Gathered:** 2026-12-02
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 4 delivers Cortex Cloud integration: search the cloud for presets and captures, browse results, download files to a local library on disk, and push downloads to the QC device. All cloud access is via Playwright browser automation — no USB device is required for search, browse, or download. Device is only needed for the final push. The phase does NOT include CLI polish or graceful teardown (Phase 5), and does NOT include AI curation of search results (v2).

</domain>

<decisions>
## Implementation Decisions

### Local Library

- **D-01:** Two-step flow — `qc download <id>` saves the file to `~/.qcai/cloud/`, then `qc push <file>` (Phase 5) sends it to the device. No single-shot download+push. This gives the user a reusable local copy.
- **D-02:** Flat folder structure: `~/.qcai/cloud/presets/` for presets, `~/.qcai/cloud/captures/` for captures. One file per download. No SQLite catalogue, no manifest — just files on disk.

### Downloaded Format & Push Path

- **D-03:** Both presets AND captures are in scope for Phase 4 — download and push to device.
- **D-04:** The on-disk format downloaded from Cortex Cloud is **unknown — researcher must verify**. If the format is protobuf-compatible, `ProtobufCodec.decode_bytes()` reads it and `SessionManager.write_preset()` pushes it. If not, a conversion layer is needed. Planner must not assume format until researcher confirms.
- **D-05:** Captures have a different install path on the QC than presets — researcher must verify whether captures use `SessionManager.write_preset()` or a separate device command.

### Search → Download UX

- **D-06:** Two-command flow: `qc search "<query>"` displays results, `qc download <id>` fetches the selected item. No interactive picker; no auto-download flag in Phase 4.
- **D-07:** `qc search` shows 5 results by default, displayed as a verbose list — name, author, rating, type (preset vs. capture), and description per item. Each item has an index number for use with `qc download`.
- **D-08:** After `qc download` completes: confirm the save path and print a `qc push <file>` hint. No auto-push, no interactive prompt to push immediately.

### Browser Automation (carried forward from research)

- **D-09:** Playwright Python `>=1.40` for all Cortex Cloud automation (decided in STACK.md, confirmed in PROJECT.md). Not Puppeteer.
- **D-10:** Thin adapter pattern: all Cortex Cloud selectors live in one adapter module (`cloud_browser.py` or `cloud_adapter.py`). Business logic (search results, download logic) is in a separate layer. When Neural DSP deploys a frontend change, only the adapter module changes.
- **D-11:** Semantic selectors only — `data-testid`, `aria-label`, visible text content. No CSS class selectors. `waitForSelector` with a short timeout; treat failure as `SelectorDriftError` (not a silent no-op).
- **D-12:** Session persistence via Playwright `storage_state()` — login cookies/localStorage serialized to `~/.qcai/cloud_session.json`. Reused on every run. When session expires, re-login required.

### Claude's Discretion

- Login flow design: Researcher to determine the best auth approach (interactive browser popup for first-time login, then session reuse). Not discussed by user — planner decides the UX for `qc cloud login` or equivalent.
- Error types: `CloudError` and `SelectorDriftError` should inherit from `QCToneAIError` (root exception, same pattern as Phase 2/3 typed errors).
- Display format details for `qc search` verbose list: exact column widths, truncation, rich styling — follow the "dense but scannable" pattern from `qc read` output.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Scope
- `.planning/REQUIREMENTS.md` §Cortex Cloud — CLOUD-01 through CLOUD-04 (4 requirements for this phase)
- `.planning/ROADMAP.md` §Phase 4 — Success criteria and phase boundary

### Browser Automation
- `.planning/research/STACK.md` §Playwright — Playwright Python rationale, session persistence via `storage_state()`, why Puppeteer was rejected
- `.planning/research/PITFALLS.md` §Pitfall 7 — Cortex Cloud selector brittleness — semantic selectors, adapter isolation, `waitForSelector` failure handling

### Architecture Constraints
- `CLAUDE.md` — Layer separation diagram, adapter pattern requirement (`CloudBrowser` in Protocol layer)
- `.planning/research/ARCHITECTURE.md` §Layer 1 — `CloudBrowser` component boundary: "Operates independently of USB session (no device required)"

### Protocol Layer (for push path)
- `.planning/phases/01-protocol-foundation/01-CONTEXT.md` — D-04: `alive()` probe before every write; session error handling contract
- `src/qcai/session.py` — `SessionManager.write_preset(preset_graph)` — existing USB write entry point (preset push)
- `src/qcai/codec.py` — `ProtobufCodec.decode_bytes()` — may be needed if cloud download is protobuf-compatible
- `src/qcai/models.py` — `PresetGraph` central contract; push path requires a valid `PresetGraph`

### Error Handling Pattern
- `src/qcai/errors.py` — `QCToneAIError` root class; new `CloudError`/`SelectorDriftError` types must inherit from it

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/qcai/session.py` — `SessionManager.write_preset(preset_graph)` is the push entry point. Already calls `alive()` internally. Phase 4 uses it for the final push step.
- `src/qcai/codec.py` — `ProtobufCodec.decode_bytes(data: bytes) -> PresetGraph` — researcher to verify if Cortex Cloud's downloaded format is compatible.
- `src/qcai/cli.py` — Existing `qc build` command is the structural template for `qc search` and `qc download` commands. Same error-to-stderr / data-to-stdout pattern.
- `src/qcai/errors.py` — Root exception `QCToneAIError`; typed error pattern (`BlockNotFoundError`, `GenerationError`) to follow for `CloudError` and `SelectorDriftError`.

### Established Patterns
- Pure layer separation: browser automation logic goes in a dedicated module with no USB/codec imports. Follows the same boundary as `ToneDirector` (AI layer, no protobuf).
- Typed errors: all project errors are `QCToneAIError` subclasses. `SelectorDriftError` signals adapter breakage; `CloudError` wraps Playwright failures.
- CLI output: errors to stderr, data output to stdout. `qc search` results to stdout. `qc download` save path + hint to stdout.

### Integration Points
- Phase 4 `qc download` saves a file to `~/.qcai/cloud/presets/` or `captures/`. Phase 5's `qc push <file>` reads it — the file format must be something `ProtobufCodec.decode_bytes()` can handle (or Phase 5 needs a converter).
- `SessionManager` from Phase 1 is the only USB entry point — `write_preset()` is not bypassed.

</code_context>

<specifics>
## Specific Ideas

- The user confirmed the two-step model (download locally, push separately) because they want a reusable local library — not a one-shot download+push like Cortex Control does.
- Captures and presets are both in scope, but captures may have a different device install path — researcher must resolve this before planner commits to implementation.
- `qc search` output: 5 results, verbose format, with index numbers for use in `qc download <index>`. Follows the "dense but scannable" aesthetic of `qc read`.
- After download: print save path + `qc push` hint. This explicitly teaches the two-step workflow.

</specifics>

<deferred>
## Deferred Ideas

- **AI curation of search results** — "Find me three good Dumble-style captures" with quality filtering — this is FEATURES.md "Cortex Cloud Curation Assistant", deferred to v2.
- **`qc cloud list`** — Command to browse the local library (`~/.qcai/cloud/`) and see what's already downloaded — deferred to Phase 5 CLI polish.
- **`qc cloud login`** as an explicit subcommand — Researcher/planner to determine whether this is a Phase 4 deliverable or Phase 5 CLI polish. The auth mechanism itself (interactive first-time login via visible browser + `storage_state()` persistence) is a Phase 4 requirement.
- **`qc search --limit N`** flag — Overriding the default 5-result cap — deferred to Phase 5 CLI polish.

</deferred>

---

*Phase: 4-Cortex Cloud*
*Context gathered: 2026-12-02*
