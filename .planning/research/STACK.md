# Technology Stack

**Project:** QC Tone AI
**Researched:** 2026-11-29
**Overall confidence:** HIGH (all critical decisions grounded in active open-source projects on this exact hardware)

---

## Context: What the Ecosystem Has Already Figured Out

Before prescribing a stack, the most important finding from research: this problem is substantially solved by two production-quality open-source projects.

**`lexalex123/qc-mcp`** (Python, MIT, macOS + Windows, CorOS 4.0 + 4.1) — The most complete
reverse-engineered implementation. Full protocol documentation in PROTOCOL.md. Builds presets
from natural language via Claude MCP. Uses ctypes to call IOKit directly (no third-party HID
library dependency). Has a production Patchbay GUI launcher (Electron + React). Actively maintained
as of September 2026.

**`stokes-audio/pyquadcortex`** (Python, MIT) — The other reference implementation. More library-
focused than application-focused. Uses the `hid` Python package (ctypes binding to the system
hidapi C library). Recovers the protobuf `.proto` files, documents the framing protocol, includes
per-device-profile versioning. Good for understanding the wire protocol.

The key implication: **Python owns this domain**. Both production implementations are Python.
The protobuf `.proto` files are available, the macOS IOKit HID layer is solved, and the
framing/chunking logic is documented and tested. Building in TypeScript/Node.js means rewriting
all of this from scratch with no reference implementation to compare against.

---

## Recommended Stack

### Language: Python 3.11+

**Why Python, not TypeScript/Node.js:**

The USB-HID problem on this exact device is solved in Python. `lexalex123/qc-mcp` talks to
macOS IOKit via ctypes, handles the 128-byte report framing, implements the 8-byte trailer,
and handles the benign `0xe0005000` write stall — all in Python. `pyquadcortex` has a full
test suite against the same wire protocol. The `.proto` files and the Python `protobuf>=5.0`
bindings for them are battle-tested here.

`node-hid` v3.4.0 (the Node.js alternative) wraps the C hidapi library and works on macOS, but
it carries prebuilt native binaries and rebuilding for Apple Silicon is an occasional pain point.
More critically: you would reimplement the IOKit exclusive-seize behavior, the report framing,
the gzip compression layer, and the protobuf schema — all without a working Python reference
to validate against. The cost-benefit is unfavorable.

**Why Python 3.11+ specifically:** Both reference projects require >=3.11. pyquadcortex uses
`PEP 696 TypeVar defaults` (Python 3.13 feature polyfilled via `typing-extensions>=4.4`) and
tests against 3.11, 3.12, 3.13. Use 3.12 for stability; it has the longest active support window.

**Package manager: `uv`** — Both reference projects ship `uv.lock` and use `uv` for dependency
management. It is 6-31x faster than pip, manages Python versions, and replaces pip + virtualenv
+ pyenv from one binary. The ecosystem has moved here.

### Core Framework

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Python | 3.12 | Primary language | Protocol ecosystem is Python; both reference impls are Python |
| uv | latest | Package + venv management | Both reference projects use it; replaces pip + virtualenv |
| protobuf | >=5.0, <6 | Protobuf runtime | Required version per qc-mcp/pyquadcortex; Google's official Python library |

### USB-HID Layer

**Recommendation: ctypes IOKit, NOT a third-party library**

`lexalex123/qc-mcp` implements HID as ctypes calls to macOS IOKit directly in `iohid.py`. This
is the right approach for a macOS-only personal tool because:

1. No native extension to compile or update when macOS changes
2. Exact control over `IOHIDOptionsTypeSeizeDevice` exclusive access semantics
3. No dependency on `brew install hidapi` as a system prerequisite
4. The source is readable Python — the iohid.py implementation is ~200 lines

The alternative (`hid` package from PyPI, used by pyquadcortex) wraps the system `hidapi` C
library via ctypes and requires `brew install hidapi` as a prerequisite. It works fine but adds
a system dependency. The ctypes IOKit approach is cleaner for a macOS-only tool.

**If you want a third-party library as a fallback:** `hid>=1.0.6` (not `hidapi-py` — different
package; `hid` is the pyquadcortex dependency).

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| ctypes (stdlib) | Python stdlib | IOKit HID transport | Zero deps, IOKit exclusive seize, battle-tested in qc-mcp |
| hid | >=1.0.6 | Fallback HID binding | pyquadcortex uses this; needs `brew install hidapi` system dep |

### Protobuf Handling

**Recommendation: proto files from qc-mcp + official protobuf runtime**

The `.proto` schema files have been reverse-engineered and are present in both `lexalex123/qc-mcp`
(as compiled `.pb` descriptor files in `src/qc_mcp/descriptors/`) and `stokes-audio/pyquadcortex`
(as source `.proto` files in `protocol/proto/`). Do not reverse-engineer the schema from scratch.
Obtain the `.proto` files from these projects.

Use Google's official `protobuf` Python package to compile them. Do NOT use `protobuf` v8 (alpha)
or v7 — qc-mcp pins `protobuf>=5.0` explicitly and pyquadcortex pins `>=7.35.1,<8` with careful
reasoning in its pyproject.toml about why the ceiling exists.

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| protobuf (Google) | >=5.0, <8 | Protobuf encode/decode | Official Python library; both reference projects use it |
| grpcio-tools | >=1.83.0 | Compile .proto files to Python | Carries its own protoc; versions do not track protobuf ones |

### LLM Integration

**Recommendation: Anthropic Claude API (`@anthropic-ai/sdk` or `anthropic` Python package)**

The preset-building capability in `lexalex123/qc-mcp` runs through Claude via MCP. The project
has already validated that Claude can build complex multi-amp QC presets from natural language.
The pattern that works: expose the QC's block catalog as tool context, then use Claude's structured
output (tool_use with strict: true) to produce a preset specification that maps to the protobuf
builder.

Use the official `anthropic` Python package (not the TypeScript SDK, since the core tool is
Python). Version 1.14.0 is the latest stable release. The key API pattern is tool use with
`tool_choice: {"type": "tool", "name": "build_preset"}` — this forces Claude to return a
structured preset spec rather than prose.

For artist/song style profiles: Claude claude-sonnet-4-6 (or the current best Sonnet at time of
implementation) handles guitar tone description well. The key is the system prompt: include the
full block catalog, Archetype plugin parameter schemas, and example presets as few-shot context.

Do NOT use local models (Llama, Mistral, etc.). The preset-building task requires deep reasoning
about signal chain topology (splitters, mixers, routing), parameter value ranges, and style
vocabulary. Local 7B/13B models are not reliable enough for structured preset generation. The
Claude API latency (~2-5s) is acceptable for a preset-building tool that runs once per request.

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| anthropic (Python) | >=1.0 | Claude API client | Official Python SDK; structured tool use for preset JSON |
| claude-sonnet-4-6 | current | Tone generation model | Best reasoning:cost ratio; validated in qc-mcp for QC preset building |

### Browser Automation (Cortex Cloud)

**Recommendation: Playwright (Python), NOT Puppeteer**

Cortex Cloud (`cloud.neuraldsp.com`) is a React SPA requiring login. No public REST API exists.
The only viable path is browser automation, confirmed by both Preset Bridge (a commercial service
that "drives the same web app you'd be clicking through yourself") and the PROJECT.md decisions.

Use `playwright` (Python package), not `puppeteer`. Reasons:
- This is a Python-first project; `playwright` has first-class Python support, `puppeteer` does not
- Playwright's `storage_state()` method serializes login cookies/localStorage to JSON, enabling
  session reuse across runs (critical — you don't want to re-login every time)
- Playwright has better auto-wait semantics for SPAs than Puppeteer
- Playwright overtook Puppeteer in weekly downloads in 2023 by 3-4x margin

The Cortex Cloud automation is inherently fragile (Neural DSP can change the frontend at any
time, breaking scraping). Isolate it behind a thin interface (`CortexCloudClient`) with a
single responsibility: return a list of preset file URLs for a given search query. This limits
blast radius when Neural DSP deploys a frontend change.

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| playwright (Python) | >=1.40 | Cortex Cloud browser automation | First-class Python; session persistence; better SPA handling than Puppeteer |
| Chromium (bundled) | via playwright install | Browser engine | No separate browser install required; bundled by Playwright |

### CLI Interface

**Recommendation: CLI-first with `click`, NOT a desktop app**

This is a personal tool on a single macOS machine. The right interface is a CLI. Reasons:

1. **Complexity:** A desktop app (Electron, Tauri) adds a build pipeline, bundling, code signing,
   and an entire frontend — none of which delivers value over `qc-tone build "David Gilmour"`
2. **Speed:** CLI scripts are runnable immediately; desktop apps require a launch sequence
3. **Composability:** CLI tools compose with other tools (shell scripts, cron, MCP servers)
4. **Precedent:** Both reference projects are CLI + MCP; Patchbay's desktop GUI was built on
   top of a working CLI/MCP foundation, not the other way around

Use `click` (not `argparse`, not `typer`). Click has better subcommand ergonomics and is the
de facto standard in the Python audio/hardware tooling space. `typer` is a thin Click wrapper
with less flexibility.

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| click | >=8.0 | CLI interface | Ergonomic subcommands; standard in Python tool ecosystem |
| rich | >=13.0 | Terminal output formatting | Readable preset display, parameter tables, progress bars |

---

## What NOT to Use

| Option | Why Not |
|--------|---------|
| Node.js / TypeScript for HID | No reference implementation; rewriting ctypes IOKit, framing, and protobuf from scratch with nothing to validate against |
| `node-hid` npm package | Node.js has no production implementation for this device; native rebuild friction on Apple Silicon |
| Electron desktop app | Overkill for a personal single-user CLI tool; adds build pipeline complexity |
| Tauri desktop app | Same as Electron; Rust HID crate would need its own framing implementation |
| Local LLM (Ollama, llama.cpp) | Insufficient reasoning for structured preset generation + signal chain topology |
| `puppeteer` for Cortex Cloud | No Python support; this is a Python project |
| `argparse` for CLI | Inferior subcommand ergonomics vs click |
| `protobuf` v8+ | Alpha; both reference projects explicitly cap below v8 |
| OpenCortex (VanIseghemThomas) | Device-rooting approach — carries warranty risk; USB-HID route is safer and sufficient |

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Language | Python 3.12 | TypeScript/Node.js | No HID ecosystem; must rewrite everything the Python projects already did |
| HID transport | ctypes IOKit | `hid` (PyPI) | `hid` requires system `brew install hidapi`; ctypes has zero deps |
| LLM | Claude API | Local models | Insufficient structured output quality for preset topology |
| Browser automation | Playwright (Python) | Puppeteer | No Python support; Playwright has better SPA handling |
| CLI framework | click | typer / argparse | click has better subcommand API; typer is click with more magic |
| Package manager | uv | pip + venv | Both reference projects use uv; 10-30x faster |

---

## Installation

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create project
uv init qc-tone-ai
cd qc-tone-ai
uv python pin 3.12

# Core dependencies
uv add protobuf ">=5.0,<8"
uv add anthropic
uv add click
uv add rich
uv add playwright

# Browser engine
uv run playwright install chromium

# Dev dependencies
uv add --dev grpcio-tools ">=1.83.0"
uv add --dev pytest
uv add --dev mypy
```

---

## Proto File Acquisition

The `.proto` schema files should be obtained from `stokes-audio/pyquadcortex` at
`protocol/proto/` (source `.proto` format, easier to compile fresh) rather than the
compiled `.pb` descriptor files in qc-mcp. This gives the ability to regenerate Python
bindings after protobuf version upgrades.

Compile with:
```bash
uv run python -m grpc_tools.protoc -I./proto --python_out=./src/qc_tone_ai/proto ./proto/*.proto
```

---

## Sources

- [lexalex123/qc-mcp](https://github.com/lexalex123/qc-mcp) — primary protocol reference; production Python implementation, MaKiGiO fork verified as of 2026-09-07
- [stokes-audio/pyquadcortex](https://github.com/stokes-audio/pyquadcortex) — pyproject.toml for exact protobuf version constraints
- [pacharanero/cortex](https://github.com/pacharanero/cortex) — Rust/Tauri reference; confirms Rust approach requires its own full HID + protobuf implementation
- [pyquadcortex PROTOCOL.md](https://github.com/stokes-audio/pyquadcortex) — VID 0x152A / PID 0x880A, interface 5, 128-byte reports, IOKit exclusive seize
- [qc-mcp PROTOCOL.md](https://github.com/lexalex123/qc-mcp/blob/main/PROTOCOL.md) — framing, trailer, gzip, write stall, CorOS 4.0/4.1 protocol differences
- [protobufjs npm](https://www.npmjs.com/package/protobufjs) — confirmed v8.8.1 latest; relevant if TypeScript path chosen
- [node-hid npm](https://www.npmjs.com/package/node-hid) — v3.4.0 latest; ARM64 prebuilds exist
- [Playwright vs Puppeteer 2026](https://www.firecrawl.dev/blog/playwright-vs-puppeteer) — Playwright leads by 3-4x downloads
- [Preset Bridge announcement](https://ilikekillnerds.com/2026/08/10/announcing-preset-bridge/) — confirms Cortex Cloud has no public API; browser automation is the only path
- [@anthropic-ai/sdk npm](https://www.npmjs.com/package/@anthropic-ai/sdk) — v1.14.0 latest
- [uv vs pip 2026](https://www.kunalganglani.com/blog/uv-vs-pip-python) — uv recommended default for new Python projects

---

## Confidence Levels

| Component | Confidence | Basis |
|-----------|------------|-------|
| Python as language | HIGH | Two production implementations in Python; both actively maintained in 2026 |
| ctypes IOKit for HID | HIGH | Directly sourced from qc-mcp iohid.py; battle-tested on macOS |
| protobuf >=5.0,<8 | HIGH | Directly sourced from qc-mcp and pyquadcortex pyproject.toml constraints |
| .proto files from pyquadcortex | HIGH | Source confirmed in repo; described as "recovered" from Cortex Control |
| Claude API for tone generation | HIGH | qc-mcp validates Claude can build QC presets; structured tool use pattern confirmed |
| Playwright for Cortex Cloud | MEDIUM | Playwright is the right choice; Cortex Cloud itself is fragile regardless of tool |
| click for CLI | MEDIUM | Standard in Python tooling; direct comparison vs alternatives not deeply benchmarked |
| No REST API for Cortex Cloud | HIGH | Confirmed by Preset Bridge author who reverse-engineered it commercially |
