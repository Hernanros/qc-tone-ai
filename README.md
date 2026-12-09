# QC Tone AI

**Describe a sound. Get a playable preset on your Quad Cortex.**

QC Tone AI is a command-line tool that connects to your [Neural DSP Quad Cortex](https://neuraldsp.com/quad-cortex) over USB and builds complete presets from natural language descriptions. Tell it "Plini ambient clean with heavy reverb and slow modulation" and it generates a validated preset graph, writes it directly to the device, and prints what it built.

---

## What it does

| Command | What happens |
|---------|-------------|
| `qc build "Tim Henson polyphonic clean"` | Calls Claude API → assembles a block graph → pushes to your QC |
| `qc read` | Dumps the current preset from the device as a human-readable block summary |
| `qc search "ambient"` | Searches Cortex Cloud and displays numbered results |
| `qc download 1` | Queues the first search result to your Cortex Cloud downloads (syncs via WiFi) |
| `qc push preset.pb --slot 42` | Pushes a local `.pb` preset file to a specific device slot |

---

## Who it's for

Guitarists who want to:
- Prototype tones by describing them in plain English instead of building from scratch
- Use Claude's understanding of Archetype plugins (Cory Wong, Tim Henson, Plini, John Mayer) to dial in artist-specific tones
- Automate preset deployment as part of a practice or recording workflow

---

## How it works

```
Natural language description
        ↓
  ToneDirector (Claude API)
  — structured tool use, constrained to valid block IDs
        ↓
  BlockPlanner
  — validates every block ID against the live device catalog
  — assembles PresetGraph (chains, parameters in display units)
        ↓
  ProtobufCodec
  — encodes PresetGraph → binary protobuf
  — no I/O, pure function
        ↓
  SessionManager (USB-HID)
  — exclusive session, 200ms KeepAlive heartbeat
  — writes preset to specified slot on the device
        ↓
Preset on your Quad Cortex
```

The LLM never sees protobuf. The codec never knows about artists. Each layer has one job.

---

## Architecture

| Layer | What it owns |
|-------|-------------|
| `transport.py` | HID framing, session heartbeat, firmware version gate |
| `session.py` | Preset read/write protocol, slot management |
| `codec.py` | Pure `PresetGraph ↔ BinaryPreset` conversion |
| `catalog.py` | SQLite block catalog (seeded from live device) |
| `tone_director.py` | Claude API → `ToneSpec` via structured tool use |
| `block_planner.py` | `ToneSpec → PresetGraph`, block ID validation |
| `cloud_browser.py` | Cortex Cloud automation via Playwright |
| `cli.py` | Five commands, SIGINT-safe USB lifecycle |

---

## Supported Archetype Plugins

These are licensed and installed on the device — full parameter schemas are known:

- **Archetype: Cory Wong** — funk, clean, chime
- **Archetype: Tim Henson** — modern polyphonic, tapping, shimmer
- **Archetype: Plini** — ambient, progressive, verb-heavy clean
- **Archetype: John Mayer** — blues, SRV-style, mid-pushed drive

---

## Requirements

- Neural DSP Quad Cortex (CorOS 2.x+)
- macOS (USB-HID uses IOKit via ctypes — no `brew install hidapi` needed)
- Python 3.12+ managed with [uv](https://github.com/astral-sh/uv)
- Anthropic API key (`ANTHROPIC_API_KEY`)
- **Cortex Control must be quit before running** — only one USB controller at a time

---

## Setup

```bash
# Install dependencies
uv sync

# Set your API key
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env

# Seed the block catalog from your connected QC
uv run qc-seed          # connects to device, populates ~/.qcai/knowledge.db

# Build your first preset
uv run qc build "warm Plini-style ambient clean, heavy reverb and chorus"
```

---

## Safety

- **Slot 0 is never written to** — `qc push` requires `--slot N` (1–255); slot 0 is rejected at the CLI level
- **SIGINT releases the USB session** — Ctrl+C at any point prints "Interrupted — releasing USB session." and exits 130; a follow-up command connects cleanly
- **Catalog validation** — every block ID the LLM generates is checked against the live device catalog before any USB write; hallucinated model names are rejected
- **Decode before connect** — `qc push` decodes protobuf before opening the USB session; malformed files never reach the device

---

## Development

```bash
# Run the test suite (no device needed)
uv run pytest -q --ignore=tests/hardware

# Run hardware tests (device connected, Cortex Control closed)
QCAI_HW_TEST=1 uv run pytest tests/hardware/ -v
```

239 tests, all passing.

---

## Status

**v1.0 shipped** — all five phases complete. Active development for v1.1:
- Richer preset generation: pedals, signal splits, parallel paths, stacking (not just amp+cab)
- LLM-generated preset names from the tone description
- Meaningful scenes per preset (verse/lead/ambient variations)
