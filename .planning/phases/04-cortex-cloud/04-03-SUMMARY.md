---
phase: 04-cortex-cloud
plan: "03"
subsystem: cloud
tags: [cloud-library, cloud-browser, download, cli, httpx, path-traversal, xhr-interception]

requires:
  - phase: 04-02
    provides: CloudBrowser context manager, search(), CloudSearchResult, 12 passing tests

provides:
  - CloudLibrary with save_preset(), save_capture_meta(), list_presets(), list_captures()
  - CloudBrowser.download() — XHR interception for preset binary URL + httpx fetch; capture metadata extraction
  - qc download <index> CLI command with last-search JSON persistence and D-08 push hint
  - 29 total passing tests (6 library + 18 browser + 2 error + 1 CLI flow + 2 error hierarchy)

affects: [04-04, cloud-push]

tech-stack:
  added:
    - httpx (already in pyproject.toml from Wave 0; synced via uv sync --all-extras in this plan)
  patterns:
    - "CloudLibrary: stdlib-only I/O module (json + pathlib); mkdir-on-write; path traversal sanitization (T-04-07)"
    - "CloudBrowser.download() branches on item_type: 'preset' → XHR+httpx binary; 'neural_capture' → XHR metadata only"
    - "_download_preset: XHR intercepts downloadUrl/fileUrl/binaryUrl/presignedUrl/url keys from detail-page JSON"
    - "_download_capture: XHR intercepts 64-char hex hash from capture detail-page JSON"
    - "httpx.get with cookies from storage_state() + follow_redirects=True + timeout=30.0 (T-04-10, T-04-11)"
    - "last_search.json: atomic write via tmp+os.replace; persisted after every qc search call"
    - "qc download: load last_search.json → find index → reconstruct CloudSearchResult → download → save → D-08 hint"

key-files:
  created:
    - src/qcai/cloud_library.py
  modified:
    - src/qcai/cloud_browser.py
    - src/qcai/cli.py
    - tests/test_cloud_browser.py
    - tests/test_cloud_library.py

key-decisions:
  - "download() branches on item_type: 'preset' (XHR+httpx binary) vs 'neural_capture' (metadata only); 'capture' string not used (actual API uses 'neural_capture' per WAVE0 §8)"
  - "Detail page URL patterns: /cloud/preset/{id} and /cloud/neural-capture/{id} — not verified in WAVE0; reasonable assumptions for headless testing"
  - "Binary URL key search order: downloadUrl → fileUrl → binaryUrl → presignedUrl → url — covers known CDN patterns"
  - "httpx already in pyproject.toml from Wave 0; no new package install required"
  - "_LAST_SEARCH_FILE persisted atomically after search display, not before — search output is primary; persistence failure is non-fatal"

requirements-completed: [CLOUD-03]

duration: 9min
completed: 2026-12-07
---

# Phase 04 Plan 03: qc download vertical slice Summary

**CloudLibrary file I/O + CloudBrowser.download() (XHR+httpx for presets, metadata for captures) + qc download CLI command wired — 29 tests**

## Performance

- **Duration:** ~9 min
- **Started:** 2026-12-07T13:33:00Z
- **Completed:** 2026-12-07T13:41:19Z
- **Tasks:** 3
- **Files modified:** 5 (cloud_library.py created, cloud_browser.py + cli.py + 2 test files updated)

## Accomplishments

- Created `src/qcai/cloud_library.py` (108 lines): `CLOUD_DIR/PRESETS_DIR/CAPTURES_DIR` constants, `save_preset()` with path-traversal sanitization (T-04-07), `save_capture_meta()` writing JSON, `list_presets()` and `list_captures()` static methods — stdlib only (json + pathlib)
- Added `CloudBrowser.download()` to `src/qcai/cloud_browser.py` (adds ~180 lines): dispatches to `_download_preset()` or `_download_capture()` based on `result.item_type`. Preset path: XHR intercept detail-page JSON for binary URL, httpx GET with auth cookies (T-04-10, T-04-11). Capture path: XHR intercept for 64-char hash, return metadata dict — no binary download (Critical Finding 2).
- Extended `src/qcai/cli.py`: added `_LAST_SEARCH_FILE` constant, modified `search` to atomically persist results as JSON, added `download(index)` command with full error triad and D-08 push hint.
- Added 13 new tests: 6 CloudLibrary tests, 6 download tests in `TestCloudBrowserDownload`, 1 `test_download_cli_flow` integration test.

## CloudLibrary Public Surface

```python
CLOUD_DIR = pathlib.Path.home() / ".qcai" / "cloud"
PRESETS_DIR = CLOUD_DIR / "presets"
CAPTURES_DIR = CLOUD_DIR / "captures"

class CloudLibrary:
    def save_preset(self, name: str, data: bytes) -> pathlib.Path
    def save_capture_meta(self, name: str, meta: dict) -> pathlib.Path
    @staticmethod def list_presets() -> list[pathlib.Path]
    @staticmethod def list_captures() -> list[pathlib.Path]
```

Path traversal: `name.replace("/", "_").replace("\\", "_")` before constructing filename (T-04-07).

## CloudBrowser.download() Branching Logic

```
download(result: CloudSearchResult) -> (bytes | dict, str)
│
├── item_type == "preset"  →  _download_preset(result)
│     1. Register XHR handler on page.on("response")
│        → captures downloadUrl/fileUrl/binaryUrl/presignedUrl/url
│        → only from cloud-api.neuraldsp.com, JSON, status=200
│     2. page.goto(f"{CLOUD_URL}/preset/{result.id}")
│     3. wait_for_selector("main", 5000ms) — raises SelectorDriftError on timeout
│     4. wait_for_load_state("networkidle")
│     5. if no binary_url → raise CloudError("No binary URL found ...")
│     6. cookies = {c["name"]: c["value"] for c in storage_state()["cookies"]}
│     7. httpx.get(binary_url, cookies=cookies, follow_redirects=True, timeout=30.0)
│     8. if status != 200 → raise CloudError("Binary fetch failed ... HTTP {status}")
│     9. return (response.content, "preset")
│
├── item_type == "neural_capture"  →  _download_capture(result)
│     1. Register XHR handler → captures {"hash": "<64-char-hex>"}
│     2. page.goto(f"{CLOUD_URL}/neural-capture/{result.id}")
│     3. wait_for_selector / networkidle
│     4. if no capture_hash → raise CloudError("No content hash found ...")
│     5. return ({"id": ..., "name": ..., "author": ..., "hash": ...}, "capture")
│
└── other  →  raise CloudError(f"Unknown item type: {item_type!r}")
```

## Observed Behavior (Manual Verification)

Manual `qc download <N>` requires a live Cortex Cloud session (Playwright + network). The automated tests confirm all code paths via mocked XHR. Live manual verification is deferred to post-commit dev run.

## Wave 0 Findings Consumed vs. Unknown

| Finding | Status |
|---------|--------|
| WAVE0 §6 — Preset detail XHR endpoint | UNKNOWN: not captured in Wave 0. Used `/cloud/preset/{id}` as reasonable assumption. |
| WAVE0 §6 — Binary URL key | UNKNOWN: not captured. Code tries downloadUrl/fileUrl/binaryUrl/presignedUrl/url in order. |
| WAVE0 §8 — Capture hash field is "hash" (64-char hex) | CONFIRMED: code reads `data.get("hash")` with `len == 64` check. |
| WAVE0 §4 — `cloud-api.neuraldsp.com` as XHR filter host | CONFIRMED: same `_SEARCH_API_HOST` constant used in download. |

## Task Commits

1. **Task 1: CloudLibrary file I/O module + 6 tests** — `919af09` (feat, TDD RED→GREEN)
2. **Task 2: CloudBrowser.download() + 6 download tests** — `c0683df` (feat, TDD RED→GREEN)
3. **Task 3: qc download CLI command + CLI flow test** — `f482576` (feat)

## Files Created/Modified

- `src/qcai/cloud_library.py` — Created; 108 lines; stdlib only; path traversal sanitized
- `src/qcai/cloud_browser.py` — Added `import httpx`, `download()`, `_download_preset()`, `_download_capture()`; 479 total lines
- `src/qcai/cli.py` — Added `CloudLibrary` import, `_LAST_SEARCH_FILE` constant, search persistence, `download` command
- `tests/test_cloud_library.py` — Replaced stub with 6 real tests; all pass
- `tests/test_cloud_browser.py` — Added `TestCloudBrowserDownload` (6 tests) + `test_download_cli_flow`

## Decisions Made

- **item_type "neural_capture" not "capture"**: The download dispatch uses `"neural_capture"` (underscore) per WAVE0 §8; the plan spec said `"capture"` but the actual API value is `"neural_capture"`. Code uses the verified value.
- **Binary URL key search order**: `downloadUrl → fileUrl → binaryUrl → presignedUrl → url` — tries multiple keys since WAVE0 §6 didn't capture the actual key. The first non-empty string starting with "http" is used.
- **capture URL path**: `/cloud/neural-capture/{id}` — reasonable assumption matching the item type naming convention.
- **httpx already installed**: It was in `pyproject.toml` from Wave 0 but not synced. `uv sync --all-extras` installed it without adding any new package.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] item_type dispatch uses "neural_capture" not "capture"**
- **Found during:** Task 2 (implementing `_download_capture`)
- **Issue:** Plan spec said `item_type == "capture"` but WAVE0 §8 verified the actual API field value is `"neural_capture"` (with underscore). CloudSearchResult.item_type stores `"neural_capture"` per `_parse_search_responses`.
- **Fix:** `download()` branches on `"neural_capture"` (not `"capture"`); return tuple uses `"capture"` as the returned item_type string (plan contract is `("capture", ...)` for the output, not the input field).
- **Files modified:** `src/qcai/cloud_browser.py`

## Threat Flags

None — all STRIDE threats from the plan's threat model were mitigated:
- T-04-07: `name.replace("/", "_").replace("\\", "_")` in both save methods; verified by `test_save_preset_sanitizes_path_traversal`
- T-04-09: `_LAST_SEARCH_FILE` contains search metadata only (no secrets); default 0o644 acceptable
- T-04-10: `httpx.get(..., timeout=30.0)` present; verified by unit test
- T-04-11: Binary URL extracted from authenticated cloud-api.neuraldsp.com responses only

## Known Stubs

None — all behaviors implemented and tested.

The preset detail URL (`/cloud/preset/{id}`) and binary URL key names are ASSUMED (WAVE0 §6 not captured). These will need verification against a live Cortex Cloud session. If the detail URL or JSON key differs, only `cloud_browser.py` needs updating (thin adapter pattern, D-10).

## Self-Check: PASSED
