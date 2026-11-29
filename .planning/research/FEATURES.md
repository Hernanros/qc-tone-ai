# Feature Landscape: QC Tone AI

**Domain:** AI-powered guitar preset builder for Neural DSP Quad Cortex (personal macOS tool)
**Researched:** 2026-11-29

---

## What Already Exists (Ecosystem Baseline)

Understanding what community tools already cover is essential — the AI tool should not rebuild solved problems.

### Community Tools Coverage Map

| Tool | What It Does | Gaps / Limitations |
|------|-------------|-------------------|
| **Cortex Control** (official) | Full preset editor, setlist manager, local backup snapshots | No AI, no text input, no Archetype plugin knowledge |
| **quad-cortex-web-editor** | Browser-based USB-HID editor, block add/remove/move, scene ops, undo/redo | No AI, no cloud browse, no Archetype blocks, early-stage |
| **QCPad** | iPad/Mac tablet editor, parameter control, scene mgmt, IR browse, bulk preset ops, export `.qcpreset` | No AI, no Archetype blocks, no capture recording |
| **OpenCortex** | SSH root access, preset add/delete without reboot, capture decryption, RDP to native CorOS UI | Pre-CorOS 3, unmaintained, low-level / developer-only |
| **qc-stomp-tools** | Reverse-engineered stomp protocol, WebSocket proof-of-concept | Developer tool only, no UX |
| **qc-mcp** | MCP server for Claude: live preset read, block construction, parameter edit, scene switch, Cortex Cloud access, LUFS measurement, auto-level | Closest to this project — essentially the transport/protocol layer already solved |
| **Cortex ToneAI** (iOS app) | Text description → Quad Cortex preset recommendation (amp model names, settings, effects chain) | Outputs instructions, does NOT push to device; no Archetype block awareness confirmed |

**Key insight:** The USB-HID protocol layer, basic preset CRUD, and even raw "text → settings recommendation" have all been explored. What has NOT been built is a tool that (1) deeply knows the four Archetype plugins as QC signal-chain building blocks, (2) can reason about complete preset topology for a specific guitarist's style vocabulary, and (3) connects Cortex Cloud discovery to intelligent curation for a personal library.

---

## Table Stakes

Features a tool like this must have or it is useless to its single user.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| USB-HID connection to QC | The entire value chain requires talking to the device | Low (protocol reverse-engineered by qc-mcp, quad-cortex-web-editor) | Use existing open-source protocol work; don't re-reverse-engineer |
| Read current preset from device | Can't build on what you don't know | Low | Required before any edit/push |
| Push a generated preset to device | The whole point | Low-Medium | Needs correct protobuf serialization; qc-mcp already does this |
| Generate preset from natural language | "80s clean Stratocaster through Fender-style amp with chorus and spring reverb" → valid QC preset JSON | Medium | Must only use blocks that actually exist on the device |
| Know the QC block catalog | Prerequisite to avoid hallucinating non-existent amps or effects | Medium | The 633-device catalog is in qc-mcp; needs verification against CorOS 4.x |
| Archetype plugin blocks as first-class | Cory Wong, Tim Henson, Plini, John Mayer archetypes are distinct QC blocks with their own parameter sets | Medium | This is the core differentiator — no existing tool treats these as known entities |
| Basic preset save / recall by name | "Save as 'Cory Wong clean v2'" | Low | Standard file operation on device |

---

## Differentiators

What AI brings that no existing tool provides — the genuine value-add.

### 1. Archetype-Aware Signal Chain Construction

**Value:** Every existing AI tone tool (BIAS X, ToneCraft, Spark AI, FUKKAUDIO) works within its own plugin ecosystem. None know that the QC can host Neural DSP Archetype blocks (Cory Wong, Tim Henson, Plini, John Mayer) as fully-parametric units within a larger signal chain.

**What this enables:** "Build me a Tim Henson clean tone but add the Cory Wong wah and a tape delay" — a chain that crosses Archetype boundaries, which no other tool can construct because no other tool is Quad Cortex-specific with Archetype awareness.

**Complexity:** Medium — requires documenting each Archetype's available parameters (amps, cabs, effects, pre-/post- chain) as a known schema the AI reasons about.

### 2. Artist Style Vocabulary → Concrete QC Topology

**Value:** The community already asks for this ("create a Jimi Hendrix preset") but existing tools hallucinate non-existent blocks (documented pain point from Neural DSP forum: AI "makes up devices that don't exist"). The differentiator is constrained generation — the LLM reasons only over the actual QC device catalog.

**What this enables:** "I want something in the direction of John Mayer's Where the Light Is live tone" produces a valid, pushable preset using real QC blocks, with the John Mayer Archetype as the amp centerpiece if available.

**Complexity:** Medium — requires curated artist style → signal chain mapping as few-shot examples or a knowledge base.

### 3. Cortex Cloud Curation Assistant

**Value:** Cortex Cloud is "already cluttered enough" (community complaint). Users waste time downloading low-quality presets and captures. An AI that can filter cloud results based on natural language style queries — "find me a clean capture of a Fender-style amp, not captures-of-captures" — adds real signal-to-noise value.

**What this enables:** "Find me three good Dumble-style captures to compare" → returns curated results from Cloud with quality signals, not just raw list dumps.

**Complexity:** Medium — Cortex Cloud API access is partially documented (qc-mcp includes it); quality signals require heuristics (download count, rating, description parsing).

### 4. Scene Scaffolding from Song Structure

**Value:** The standard live workflow is: one preset per song, 8 scenes = verse/chorus/lead/outro. This mapping is entirely manual today. An AI that generates a full 4–6 scene scaffold from a song/style description ("this is an indie pop song, need a clean verse, crunchy chorus, lead solo tone, and an ambient outro") is a genuine workflow accelerator.

**What this enables:** One prompt generates a complete playable preset with named scenes, appropriate block assignments per scene, and correct footswitch mappings.

**Complexity:** High — requires understanding scene architecture (parameter snapshots vs. block bypass states) deeply enough to generate valid multi-scene presets.

### 5. Tone Consistency Across Setlist

**Value:** A personal library of presets tends to drift — different output levels, radically different EQ curves, inconsistent dry/wet balances. The community workaround is manual A/B comparison. An AI that can analyze a setlist and flag or auto-correct level inconsistencies (the qc-mcp already supports LUFS measurement) closes a real gap.

**What this enables:** "Normalize my gigging setlist so all presets are consistent in volume and high-mid presence" → automated audit with suggested corrections.

**Complexity:** Medium — requires LUFS measurement per preset (solved by qc-mcp) + LLM reasoning about EQ consistency.

---

## Anti-Features

Things to deliberately NOT build in v1 — complexity traps that dilute focus without user value.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Full preset editor UI** (block drag-and-drop, parameter sliders, routing graph) | QCPad and quad-cortex-web-editor already do this, and building a credible UI is 80% of the effort for 0% of the AI value | Use text-only interface; let the AI construct topologies and push them directly |
| **Neural Capture recording workflow** | Requires specific audio hardware setup, real amp in the room, careful gain staging — a separate discipline entirely | Treat captures as read-only assets to reference or browse from Cloud |
| **Multi-platform support (Windows/iOS)** | macOS is the stated target; WebHID/IOKit backends differ substantially | Ship macOS only; the USB-HID work in qc-mcp is macOS-first anyway |
| **Social/sharing features** | This is a personal tool for one guitarist; building Cortex Cloud upload flows, public profiles, or community features is feature tourism | Cortex Cloud integration is read (download/browse) only |
| **DAW / plugin integration** | Connecting QC control to Ableton, Logic, etc. is a separate product | Out of scope entirely for v1 |
| **Custom IR management / import** | QCPad handles IR browse and QC handles IR loading; IR workflows are complex (3rd party licensing, file format handling) | Use IRs that are already on the device; treat them as a lookup resource |
| **MIDI / expression pedal configuration UI** | Advanced live rig concern; not a tone-building feature | Mention in generated preset descriptions if relevant, but don't build an editor |
| **Preset versioning / git-style history** | Interesting but overkill for a personal tool — manual "save as new name" is sufficient | Use naming conventions in generated preset names; leave versioning to filesystem |
| **Generic "tone matching from audio"** | BIAS X, ToneCraft, ToneLib already do audio-to-preset matching in software; matching to hardware QC topology is feasible but complex | Focus on text/artist description input; audio matching is a v2 feature if warranted |

---

## Feature Dependencies

```
USB-HID connection
  └── Read current preset
  └── Push generated preset
        └── Natural language → preset generation
              ├── QC block catalog knowledge (prerequisite)
              ├── Archetype plugin schema (prerequisite)
              └── Artist style vocabulary → topology mapping
                    └── Scene scaffolding from song structure

Cortex Cloud access
  └── Browse / search captures and presets
        └── Curation assistant (quality filtering)

LUFS measurement (per preset)
  └── Tone consistency / setlist normalization
```

---

## MVP Recommendation

Prioritize in this order:

1. **USB connection + read current preset** — grounding wire for everything else; proves the hardware link works
2. **QC block catalog as constrained knowledge base** — eliminates hallucination problem documented in community (critical credibility requirement)
3. **Archetype block schemas** — the core differentiator; document Cory Wong, Tim Henson, Plini, John Mayer parameter sets as a knowledge artifact
4. **Text → valid preset → push to device** — the main loop; demonstrate it works end-to-end with a simple example first (single amp + single effect)
5. **Artist style → preset** — build on top of the main loop once it's stable
6. **Cortex Cloud browse + download** — useful but not on the critical path; add once core generation works

**Defer to v2:**
- Scene scaffolding (requires deep scene architecture work)
- Tone consistency / setlist normalization (requires LUFS pipeline)
- Audio-to-tone matching

---

## Gaps Still Needing Investigation

- **Archetype block parameter schemas**: The exact parameter names, ranges, and defaults for each of the four Archetype plugins as QC blocks are not publicly documented. This needs either USB protocol inspection or community reverse-engineering. This is the highest-priority research gap.
- **CorOS 4.x block catalog completeness**: The 633-device catalog in qc-mcp should be verified against the current CorOS 4.1.1 release to confirm it is current.
- **Cortex Cloud API stability**: qc-mcp accesses Cortex Cloud, but it is an unofficial reverse-engineered API. Rate limits, authentication changes, or format shifts could break cloud features. This is a maintenance risk.
- **Scene vs. parameter snapshot distinction**: The exact rules for which parameters are per-scene vs. global within a preset topology need to be verified before scene scaffolding is attempted.

---

## Sources

- [OpenCortex GitHub](https://github.com/VanIseghemThomas/OpenCortex) — community QC homebrew tool
- [quad-cortex-web-editor GitHub](https://github.com/caique-lima/quad-cortex-web-editor) — USB-HID browser editor
- [qc-mcp GitHub](https://github.com/lexasoft123/qc-mcp) — MCP server, closest existing tool to this project
- [QCPad GitHub](https://github.com/privatezer0/QCPad) — tablet preset editor
- [hydra134/qc-web-ai-tone-builder](https://github.com/hydra134/qc-web-ai-tone-builder) — read-only viewer despite name
- [Cortex ToneAI App Store](https://apps.apple.com/mx/app/cortex-toneai/id6760904546) — iOS text-to-preset app
- [Neural DSP AI Tone Builder Forum Thread](https://unity.neuraldsp.com/t/ai-tone-builder/15879) — community hallucination complaints
- [Cortex Cloud Guide](https://cortexpresets.com/cortex-cloud-explained/) — cloud sharing limitations
- [Quad Cortex Preset Management Guide](https://modernlifelab.com/topics/guide-to-managing-quad-cortex-presets-with-cortex-control) — workflow frustrations
- [Cortex Presets Setlist Guide](https://cortexpresets.com/gigging-with-quad-cortex/) — live setlist structure
- [Tonelify AI Guitar Tone Apps Compared](https://tonelify.com/guides/ai-guitar-tone-apps-compared) — competitive landscape
- [FUKKAUDIO text-to-tone](https://guitarbomb.com/blog/fukkaudio-the-ai-driven-text-to-tone-guitar-rig-thats-killing-the-preset-hunt/) — web-only competitor
- [Archetype: John Mayer X](https://neuraldsp.com/plugins/archetype-john-mayer) — plugin signal chain reference
- [Archetype: Cory Wong X](https://neuraldsp.com/plugins/archetype-cory-wong) — plugin signal chain reference
- [Fractal Artist Preset Series](https://www.fractalaudio.com/artist-preset-series/) — competitive precedent for artist profiles
