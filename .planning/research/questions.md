# Open Research Questions

## RQ-001: Archetype Plugin Parameter Spaces as QC Blocks

**Question:** When the Neural DSP Archetype plugins (Cory Wong, Tim Henson, Plini, John Mayer) are loaded as blocks inside a Quad Cortex preset, what parameters do they expose? Are the parameters identical to the standalone plugin UI? How are they represented in the protobuf preset struct?

**Why it matters:** The AI knowledge layer needs a complete parameter schema for each plugin to generate valid preset configs. Without this, tone building for these blocks is guesswork.

**To investigate:**
- Load each Archetype as a block in Cortex Control and inspect the parameter list
- Cross-reference with the standalone plugin UI to check for discrepancies
- Capture the protobuf binary for a preset containing each plugin block and decode it

---

## RQ-002: QC Factory Block Catalog + Parameter Schemas

**Question:** What is the complete list of factory blocks (amps, cabs, effects, utilities) on the Quad Cortex, and what are the full parameter schemas for each?

**Why it matters:** The AI needs a complete knowledge base of available blocks to build any preset from scratch.

**To investigate:**
- Cortex Control UI block browser
- Community documentation / OpenCortex project
- Dump and decode protobuf from factory presets

---

## RQ-003: Protobuf Schema for Presets

**Question:** Is there a `.proto` definition file for the QC preset format, or does it need to be inferred from binary dumps?

**Why it matters:** Building the protocol layer requires knowing the message structure before we can read or write presets reliably.

**To investigate:**
- qc-mcp and OpenCortex source code for any .proto files
- Reverse-engineer from binary captures if no .proto exists
