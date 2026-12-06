---
plan: 04-01
phase: 04-cortex-cloud
status: complete
completed_at: 2026-12-06
---

# Plan 04-01 Summary: Wave 0 Foundation

## What Was Built

Installed Playwright 1.65.3 + Chromium (Chrome for Testing 159.0.8154.6) and httpx 0.29.0.
Extended the error hierarchy with `CloudError(QCToneAIError)` and `SelectorDriftError(CloudError)`.
Created `cloud_models.py` with `CloudSearchResult` and `CloudPreset` dataclasses (stdlib only).
Scaffolded four Phase 4 test files with 6 skipped stubs (Wave 1/2/3) and 4 passing hierarchy tests.
Completed mandatory DevTools investigation on cloud.neuraldsp.com.

## Key Files

- `pyproject.toml` — playwright>=1.40, httpx>=0.27 added
- `src/qcai/errors.py` — CloudError + SelectorDriftError appended
- `src/qcai/cloud_models.py` — new; CloudSearchResult + CloudPreset dataclasses
- `tests/test_errors.py` — 4 passing hierarchy tests
- `tests/test_cloud_browser.py`, `test_cloud_library.py`, `test_cloud_push.py` — 6 skipped stubs
- `tests/fixtures/cloud_search_response.json` — real captured XHR response
- `.planning/phases/04-cortex-cloud/WAVE0-DEVTOOLS-FINDINGS.md` — verified API findings

## Critical Findings vs. Plan Assumptions

| Assumption | Reality |
|------------|---------|
| `rating: float` field | No rating field — has `stars: int` and `downloads: int` |
| Item ID field: `id` | API field is `productId` — mapped to `CloudSearchResult.id` |
| Author field: `author` | API field is `authorUsername` — mapped to `CloudSearchResult.author` |
| Captures endpoint: `/for/capture` | Actual endpoint: `/for/neuralCapture` |
| Captures hash field: unverified | Confirmed: `hash` (64-char hex) on every capture |

## API Endpoints (Verified)

- Presets: `https://cloud-api.neuraldsp.com/search/v1/for/preset?query={term}&page=0&sort=relevance&sortDir=descending&size=18`
- Captures: `https://cloud-api.neuraldsp.com/search/v1/for/neuralCapture?query={term}&...`
- XHR interception filter: `"cloud-api.neuraldsp.com" in response.url`

## Test Results

```
4 passed, 6 skipped — 0 failures, 0 errors
```

## Self-Check: PASSED
