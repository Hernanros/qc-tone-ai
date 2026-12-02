---
phase: 4
slug: cortex-cloud
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-02
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` `testpaths = ["tests"]` |
| **Quick run command** | `uv run pytest tests/test_cloud_browser.py tests/test_cloud_library.py tests/test_errors.py -x` |
| **Full suite command** | `uv run pytest tests/ -x` |
| **Estimated runtime** | ~15 seconds (mocked Playwright; no live browser) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cloud_browser.py tests/test_cloud_library.py tests/test_errors.py -x`
- **After every plan wave:** Run `uv run pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** ~15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 0 | CLOUD-01 | — | N/A | stub | `pytest tests/test_cloud_browser.py -x` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 0 | CLOUD-02 | — | N/A | stub | `pytest tests/test_cloud_browser.py::test_search_result_metadata -x` | ❌ W0 | ⬜ pending |
| 04-01-03 | 01 | 0 | CLOUD-03 | — | N/A | stub | `pytest tests/test_cloud_library.py -x` | ❌ W0 | ⬜ pending |
| 04-01-04 | 01 | 0 | CLOUD-04 | — | N/A | stub | `pytest tests/test_cloud_push.py -x` | ❌ W0 | ⬜ pending |
| — | — | 1 | CLOUD-01 | — | SelectorDriftError on timeout | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_selector_drift -x` | ❌ W0 | ⬜ pending |
| — | — | 1 | CLOUD-01 | — | search() returns CloudSearchResult list | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_returns_results -x` | ❌ W0 | ⬜ pending |
| — | — | 1 | CLOUD-02 | — | results carry name/author/rating/type | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_result_metadata -x` | ❌ W0 | ⬜ pending |
| — | — | 1 | CLOUD-03 | — | download_preset() writes bytes to correct path | unit (mock) | `pytest tests/test_cloud_browser.py::test_download_writes_file -x` | ❌ W0 | ⬜ pending |
| — | — | 1 | CLOUD-03 | — | CloudLibrary.save() creates flat dir structure | unit | `pytest tests/test_cloud_library.py::test_save_flat_structure -x` | ❌ W0 | ⬜ pending |
| — | — | 2 | CLOUD-04 | — | ProtobufCodec.decode_bytes() reads .pb from library | unit | `pytest tests/test_cloud_push.py::test_push_preset_roundtrip -x` | ❌ W0 | ⬜ pending |
| — | — | 2 | CLOUD-04 | — | CloudError inherits from QCToneAIError | unit | `pytest tests/test_errors.py::test_cloud_error_hierarchy -x` | ❌ W0 | ⬜ pending |
| — | — | 2 | CLOUD-04 | — | SelectorDriftError inherits from QCToneAIError | unit | `pytest tests/test_errors.py::test_selector_drift_error_hierarchy -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `uv add "playwright>=1.40"` + `uv run playwright install chromium` — install Playwright
- [ ] `tests/test_cloud_browser.py` — mocked Playwright stubs for CLOUD-01, CLOUD-02, CLOUD-03
- [ ] `tests/test_cloud_library.py` — file I/O tests for CLOUD-03 local library
- [ ] `tests/test_cloud_push.py` — preset decode + push path for CLOUD-04
- [ ] `tests/test_errors.py` — CloudError and SelectorDriftError hierarchy verification
- [ ] `tests/fixtures/cloud_search_response.json` — captured fixture from live API (Wave 0 DevTools investigation)
- [ ] `tests/fixtures/cloud_preset_binary.pb` — sample binary preset from cloud (Wave 0 investigation)
- [ ] **MANDATORY manual investigation task:** Inspect `cloud.neuraldsp.com` with DevTools to record actual `data-testid`/`aria-label` values and API response shapes before writing any automation code

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `qc search "plexi crunch"` returns real results from live Cortex Cloud | CLOUD-01 | Requires live login + Playwright browser session | Log into cloud.neuraldsp.com, run qc search, verify results appear |
| `qc download <id>` saves a real preset binary to ~/.qcai/cloud/ | CLOUD-03 | Requires live login session | Run qc download with a real ID; verify file exists and is non-empty |
| Downloaded preset pushes to device without protobuf errors | CLOUD-04 | Requires both live Cloud session + connected QC device | Run qc push on downloaded file; verify preset appears on device |
| When selectors change, only cloud_browser.py needs updating | CLOUD-04 | Structural test — verify adapter isolation | Manually swap a selector in cloud_browser.py; verify business logic layer unchanged |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
