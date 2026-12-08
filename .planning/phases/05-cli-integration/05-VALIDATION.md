---
phase: 5
slug: cli-integration
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-08
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `uv run pytest tests/test_cli_build.py tests/test_cli_sigint.py -q --tb=short` |
| **Full suite command** | `uv run pytest -q --tb=short -m "not hw"` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cli_build.py tests/test_cli_sigint.py -q --tb=short`
- **After every plan wave:** Run `uv run pytest -q --tb=short -m "not hw"`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 5-01-01 | 01 | 1 | CLI-05 | — | Ctrl+C releases USB handle (no wedge) | unit | `uv run pytest tests/test_cli_sigint.py -q` | ❌ W0 | ⬜ pending |
| 5-01-02 | 01 | 1 | CLI-01 | — | `qc build` pushes preset without AttributeError | unit | `uv run pytest tests/test_cli_build.py -q` | ❌ W0 | ⬜ pending |
| 5-01-03 | 01 | 1 | CLI-01 | — | Rich progress spinner shown during LLM call | unit | `uv run pytest tests/test_cli_build.py::test_rich_progress -q` | ❌ W0 | ⬜ pending |
| 5-02-01 | 02 | 2 | CLI-01..05 | — | All 5 success criteria pass on live device | manual | see Manual-Only Verifications | N/A | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_cli_build.py` — stubs for CLI-01 (build command, read_live_grid fix, Rich progress)
- [ ] `tests/test_cli_sigint.py` — stubs for CLI-05 (SIGINT teardown: connect phase, write phase)
- [ ] `tests/conftest.py` — shared fixtures (existing, may need expansion)

*Wave 0 test stubs are written before any implementation tasks.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `qc build "Plini ambient clean"` pushes to device | CLI-01 | Requires live QC device + Cortex Control closed | Run `qc build "Plini ambient clean" --slot 10`; verify preset appears on device slot 10 |
| `qc search "ambient"` displays results | CLI-02 | Requires Cortex Cloud connectivity + browser auth | Run `qc search "ambient"`; verify ≥1 result line in terminal |
| `qc push <file>` writes to slot | CLI-03 | Requires live QC device | Run `qc push test.qcf --slot 11`; verify slot 11 updated |
| `qc read` dumps current preset | CLI-04 | Requires live QC device | Run `qc read`; verify block names appear in output |
| Ctrl+C releases USB session | CLI-05 | Requires live QC device + timing test | Run `qc build "..."`, hit Ctrl+C during LLM call; verify device reconnects without error on next command |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
