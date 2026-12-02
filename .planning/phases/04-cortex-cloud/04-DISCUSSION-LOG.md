# Phase 4: Cortex Cloud - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-02
**Phase:** 4-Cortex Cloud
**Areas discussed:** Local library structure, Downloaded format & push path, Search → download UX

---

## Local Library Structure

| Option | Description | Selected |
|--------|-------------|----------|
| Flat folder of files | ~/.qcai/cloud/presets/ and captures/ subdirs, one file each. qc push works directly. | ✓ |
| Flat folder + manifest | Same flat files, but a manifest.json per download tracking name, author, rating, cloud ID. | |
| SQLite catalogue | Files on disk + a downloads table in knowledge.db with full metadata. | |

**User's choice:** Flat folder of files

**Notes:** Initial response clarified that there is already a "downloaded presets" folder on the QC device (via Cortex Control). After clarification, confirmed the two-step model: `qc download` saves a local copy to `~/.qcai/cloud/`, then `qc push` (Phase 5) sends it to the device. User wants a reusable local library, not a one-shot download+push.

---

## Downloaded Format & Push Path

**Q: Presets only or both presets and captures?**

| Option | Description | Selected |
|--------|-------------|----------|
| Presets only | CLOUD-04 specifies 'cloud preset' push. Captures land in library but push is out of scope. | |
| Both presets and captures | Support pushing both to the device. | ✓ |

**User's choice:** Both presets and captures

---

**Q: Format of Cortex Cloud download?**

| Option | Description | Selected |
|--------|-------------|----------|
| Same .qcpreset binary (protobuf) | Existing ProtobufCodec handles it directly. | |
| Unknown — needs research | Researcher verifies the actual format before committing to approach. | ✓ |
| Different format — needs conversion | Known to require a conversion step. | |

**User's choice:** Unknown — needs research

**Notes:** Format is unconfirmed. Researcher must verify what Cortex Cloud delivers. Additionally, captures may have a different device install path than presets — researcher must confirm whether captures use `SessionManager.write_preset()` or a separate device command.

---

## Search → Download UX

**Q: How does the user pick one result to download?**

| Option | Description | Selected |
|--------|-------------|----------|
| Two commands: search shows list, `qc download <id>` fetches it | Simple, composable, scriptable. | ✓ |
| Interactive picker in search | Rich table with arrow-key selection. Non-scriptable. | |
| Search + auto-download top result | `--download` flag grabs top result. | |

**User's choice:** Two commands (search + separate download)

---

**Q: How many results and what display format?**

| Option | Description | Selected |
|--------|-------------|----------|
| 10 results, numbered table | Compact table with index number. | |
| 5 results, verbose list | Fewer results with more detail per item. | ✓ |
| You decide | Leave number and display format to Claude's discretion. | |

**User's choice:** 5 results, verbose list

---

**Q: What happens after `qc download` saves the file?**

| Option | Description | Selected |
|--------|-------------|----------|
| Confirm save path + print `qc push <file>` hint | Teaches the two-step workflow. | ✓ |
| Ask immediately if they want to push | Interactive prompt to push. Couples download to USB session. | |
| Silent save only | File saved, path printed, nothing else. | |

**User's choice:** Confirm save path + print `qc push <file>` hint

---

## Claude's Discretion

- Login flow: Researcher to determine the best auth approach for first-time Cortex Cloud login. `storage_state()` for session persistence is confirmed from STACK.md research.
- Error type design: `CloudError` and `SelectorDriftError` as `QCToneAIError` subclasses.
- Display format details for verbose search results: exact column widths, truncation, rich styling.

## Deferred Ideas

- AI curation of search results ("find me good Dumble captures") — v2 (FEATURES.md "Cortex Cloud Curation Assistant")
- `qc cloud list` command to browse local library — Phase 5 CLI polish
- `qc search --limit N` flag — Phase 5 CLI polish
- `qc cloud login` as explicit subcommand — researcher/planner to decide scope placement
