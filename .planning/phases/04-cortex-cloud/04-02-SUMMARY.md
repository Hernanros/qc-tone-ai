---
phase: 04-cortex-cloud
plan: "02"
subsystem: cloud
tags: [playwright, cloud-browser, xhr-interception, session-state, cli, cortex-cloud]

requires:
  - phase: 04-01
    provides: CloudSearchResult/CloudPreset dataclasses, CloudError/SelectorDriftError hierarchy, test scaffolding, Playwright + Chromium installed

provides:
  - CloudBrowser context manager with __enter__/__exit__, _ensure_authenticated(), search(), _parse_search_responses()
  - qc search CLI command (CLOUD-01, CLOUD-02)
  - 12 passing tests covering lifecycle (6) and XHR search (6)

affects: [04-03, 04-04, cloud-library, cli-polish]

tech-stack:
  added: []
  patterns:
    - "CloudBrowser as Playwright context manager (open/close via __enter__/__exit__)"
    - "XHR interception via page.on('response') with neuraldsp host filter"
    - "POST_LOGIN_SELECTOR = 'svg[title*=\"User menu\"]' for auth probe (WAVE0 §2)"
    - "urllib.parse.quote_plus for URL-encoding user query (T-04-02)"
    - "storage_state() with chmod(0o600) for session persistence (T-04-01)"
    - "SelectorDriftError raised on any wait_for_selector timeout (T-04-04)"

key-files:
  created:
    - src/qcai/cloud_browser.py
  modified:
    - src/qcai/cli.py
    - tests/test_cloud_browser.py

key-decisions:
  - "Display 'Stars: N' instead of 'Rating: N.N' — CloudSearchResult.stars (int) exists; no float rating field in Cortex Cloud API (WAVE0 §4 correction)"
  - "_SEARCH_RESULT_SELECTOR uses 'main' HTML landmark (not data-testid) since WAVE0 §5 did not capture the DOM selector; update after Wave 1 dev run"
  - "SelectorDriftError raised from both _ensure_authenticated (120s timeout) and search() (5s timeout) for consistent error surface"
  - "test_cloudbrowser_enter_no_session_file added beyond plan spec — verifies the no-storage_state branch"
  - "Docstring text 'from qcai.session, qcai.codec, or qcai.transport' caused false-positive on unanchored grep -Ec pattern; actual import statements are zero (confirmed with anchored ^from check)"

patterns-established:
  - "Pattern: Playwright context manager — start in __enter__, browser.close then pw.stop in __exit__"
  - "Pattern: XHR filter triple — 'json' in content-type AND status 200 AND API host in URL"
  - "Pattern: Mocking sync_playwright — patch 'qcai.cloud_browser.sync_playwright'; chain .return_value.start.return_value = mock_pw"
  - "Pattern: SESSION_PATH patch for test isolation — patch('qcai.cloud_browser.SESSION_PATH', tmp_path / 'session.json')"

requirements-completed: [CLOUD-01, CLOUD-02]

duration: 4min
completed: 2026-12-07
---

# Phase 04 Plan 02: qc search vertical slice Summary

**CloudBrowser Playwright adapter with XHR interception for Cortex Cloud search, wired into `qc search` CLI — 12 tests, no USB required**

## Performance

- **Duration:** ~4 min
- **Started:** 2026-12-07T13:29:10Z
- **Completed:** 2026-12-07T13:32:41Z
- **Tasks:** 3
- **Files modified:** 3 (cloud_browser.py created, cli.py + test file updated)

## Accomplishments

- Created `src/qcai/cloud_browser.py` (220+ lines): CloudBrowser context manager with session persistence, authenticated probe via `svg[title*="User menu"]` (WAVE0 §2), XHR interception, URL-encoding, SelectorDriftError wiring
- Replaced all 4 Wave 1 skip stubs in `tests/test_cloud_browser.py` with 12 real passing tests (6 lifecycle + 6 search); tests use `_make_mock_pw_context` helper and `tmp_path` for session file isolation
- Added `qc search QUERY` to `src/qcai/cli.py` with SelectorDriftError / CloudError / Exception catch hierarchy, stdout-for-data stderr-for-errors contract, `No results found.` empty-state handling

## CloudBrowser Public Surface

```python
class CloudBrowser:
    def __init__(self, headless: bool = True) -> None: ...
    def __enter__(self) -> "CloudBrowser": ...
    def __exit__(self, *args) -> None: ...
    def _ensure_authenticated(self) -> None: ...
    def search(self, query: str, limit: int = 5) -> list[CloudSearchResult]: ...
    def _parse_search_responses(self, responses: list[dict], limit: int) -> list[CloudSearchResult]: ...
```

Module constants consumed from WAVE0:
- `SESSION_PATH = ~/.qcai/cloud_session.json`
- `CLOUD_URL = "https://cloud.neuraldsp.com/cloud"`
- `LOGIN_URL = "https://cloud.neuraldsp.com/cloud/login"`
- `POST_LOGIN_SELECTOR = 'svg[title*="User menu"]'` (WAVE0 §2)

## Wave 0 Selectors Consumed

| Finding | Constant | Status |
|---------|----------|--------|
| WAVE0 §1 — Login URL | `LOGIN_URL` | Used in _ensure_authenticated |
| WAVE0 §2 — Post-login selector | `POST_LOGIN_SELECTOR = 'svg[title*="User menu"]'` | Used in auth probe + re-login wait |
| WAVE0 §4 — XHR endpoint + field names | `_SEARCH_API_HOST`, `_SEARCH_API_PRESET_PATH`, `_SEARCH_API_CAPTURE_PATH` | Used in _handle_response filter + _parse_search_responses |
| WAVE0 §4 — productId→id, authorUsername→author | Mapping in `_parse_search_responses` | Verified |
| WAVE0 §5 — Result item selector | `_SEARCH_RESULT_SELECTOR = "main"` | NOT verified — used 'main' landmark as fallback |

## Wave 0 Findings That Need Plan 03 Attention

1. **WAVE0 §5 DOM selector unverified**: The search result list `data-testid` was not captured in Wave 0. The `_SEARCH_RESULT_SELECTOR = "main"` fallback should work for load-completion detection, but should be replaced with a specific `data-testid` selector after a live Wave 1 dev run.

2. **No `rating` field in API**: The plan spec said `rating: float`; actual API has `stars: int` and `downloads: int`. This was already corrected in Plan 01's `cloud_models.py` and is reflected in the CLI output (`Stars: N` instead of `Rating: N.N`).

## Manual Verification

Manual `qc search "plexi"` requires a live session. Automated tests use mocked XHR with the `tests/fixtures/cloud_search_response.json` fixture (2 Plexi preset results captured live in Wave 0). Result display format:
```
[1] Plexi  —  dferrer  |  preset
     Stars: 0
[2] Plexi  —  JoelHunt  |  preset
     Stars: 0
```

## Task Commits

1. **Task 1 + Task 2 (combined): CloudBrowser adapter + all tests** — `ba210d3` (feat)
2. **Task 3: qc search CLI command** — `125a2d0` (feat)

## Files Created/Modified

- `src/qcai/cloud_browser.py` — Created; CloudBrowser context manager, _ensure_authenticated, search, _parse_search_responses; 220+ lines; zero USB/codec imports
- `src/qcai/cli.py` — Added CloudBrowser/CloudError/SelectorDriftError imports; added `search` command (43 lines)
- `tests/test_cloud_browser.py` — Replaced all skip stubs; 12 real tests in TestCloudBrowserLifecycle (6) and TestCloudBrowserSearch (6)

## Decisions Made

- **Stars not rating in display**: `result.stars` used (not `result.rating`) since WAVE0 found no rating field. Display reads `Stars: N` per item.
- **'main' as search result selector**: WAVE0 §5 did not capture the DOM selector. Using `main` HTML landmark as a stable fallback that still exercises the SelectorDriftError path in production.
- **Tasks 1+2 committed together**: Both tasks operated on the same two files (cloud_browser.py + test_cloud_browser.py) so a single atomic commit was more coherent than two sequential partial commits.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Added test_cloudbrowser_enter_no_session_file**
- **Found during:** Task 1 (writing TestCloudBrowserLifecycle)
- **Issue:** Plan specified 5 lifecycle tests; the counter-case (no session file → new_context without storage_state) was not in the 5 but is required for correctness coverage of the branch
- **Fix:** Added `test_cloudbrowser_enter_no_session_file` as a 6th lifecycle test
- **Files modified:** tests/test_cloud_browser.py
- **Verification:** 12/12 tests pass
- **Committed in:** ba210d3

**2. [Rule 1 - Bug] Used 'Stars: N' instead of 'Rating: N.N'**
- **Found during:** Task 3 (wiring CLI)
- **Issue:** Plan spec said `result.rating:.1f` but `CloudSearchResult` has no `rating` field (corrected by WAVE0)
- **Fix:** Display `Stars: {result.stars}` instead; no float formatting needed
- **Files modified:** src/qcai/cli.py
- **Verification:** `uv run qc search --help` exits 0; output format correct
- **Committed in:** 125a2d0

---

**Total deviations:** 2 (1 missing test coverage auto-added, 1 field name corrected per WAVE0 findings)
**Impact on plan:** No scope changes; both fixes necessary for correctness.

## Issues Encountered

- Unanchored grep `-Ec "from qcai\.(session|codec|transport)"` from the plan's acceptance criteria matched the docstring text in cloud_browser.py (not an actual import). Verified with anchored `^from` pattern that zero prohibited imports exist.

## Threat Flags

None — all STRIDE threats in the plan's threat model were mitigated as specified:
- T-04-01: `SESSION_PATH.chmod(0o600)` applied immediately after `storage_state()` write; verified by `test_session_file_is_0o600`
- T-04-02: `urllib.parse.quote_plus(query)` before `page.goto()`; verified by `test_search_url_encodes_query`
- T-04-03: `CLOUD_URL` and `LOGIN_URL` are hardcoded constants; never built from user input
- T-04-04: `wait_for_selector(..., timeout=5000)` raises `SelectorDriftError` on timeout; verified by `test_search_selector_drift`
- T-04-06: `_handle_response` wraps `response.json()` in try/except; `_parse_search_responses` uses `.get()` with defaults

## Known Stubs

None — `block_count=None` is intentional and documented (absent from search API per WAVE0 §4; requires detail API call which is deferred to Plan 03).

## Next Phase Readiness

- `qc search "query"` is fully functional with a live session; imports succeed without USB device
- Plan 03 should update `_SEARCH_RESULT_SELECTOR` with a verified `data-testid` after a dev run
- Download capability (CLOUD-03) requires implementing `CloudBrowser.download_preset()` — Plan 03 scope

## Self-Check: PASSED

---
*Phase: 04-cortex-cloud*
*Completed: 2026-12-07*
