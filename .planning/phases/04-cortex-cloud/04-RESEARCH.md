# Phase 4: Cortex Cloud - Research

**Researched:** 2026-12-02
**Domain:** Browser automation (Playwright Python), Cortex Cloud web scraping, preset file format, download architecture
**Confidence:** MEDIUM — Cortex Cloud DOM structure cannot be verified without live browser session; file format has HIGH confidence from pyquadcortex source; download mechanism is MEDIUM with critical caveats

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Two-step flow — `qc download <id>` saves the file to `~/.qcai/cloud/`, then `qc push <file>` (Phase 5) sends it to the device. No single-shot download+push. This gives the user a reusable local copy.
- **D-02:** Flat folder structure: `~/.qcai/cloud/presets/` for presets, `~/.qcai/cloud/captures/` for captures. One file per download. No SQLite catalogue, no manifest — just files on disk.
- **D-03:** Both presets AND captures are in scope for Phase 4 — download and push to device.
- **D-04:** The on-disk format downloaded from Cortex Cloud is **unknown — researcher must verify**. If the format is protobuf-compatible, `ProtobufCodec.decode_bytes()` reads it and `SessionManager.write_preset()` pushes it. If not, a conversion layer is needed. Planner must not assume format until researcher confirms.
- **D-05:** Captures have a different install path on the QC than presets — researcher must verify whether captures use `SessionManager.write_preset()` or a separate device command.
- **D-06:** Two-command flow: `qc search "<query>"` displays results, `qc download <id>` fetches the selected item. No interactive picker; no auto-download flag in Phase 4.
- **D-07:** `qc search` shows 5 results by default, displayed as a verbose list — name, author, rating, type (preset vs. capture), and description per item. Each item has an index number for use with `qc download`.
- **D-08:** After `qc download` completes: confirm the save path and print a `qc push <file>` hint. No auto-push, no interactive prompt to push immediately.
- **D-09:** Playwright Python `>=1.40` for all Cortex Cloud automation (decided in STACK.md, confirmed in PROJECT.md). Not Puppeteer.
- **D-10:** Thin adapter pattern: all Cortex Cloud selectors live in one adapter module (`cloud_browser.py` or `cloud_adapter.py`). Business logic (search results, download logic) is in a separate layer. When Neural DSP deploys a frontend change, only the adapter module changes.
- **D-11:** Semantic selectors only — `data-testid`, `aria-label`, visible text content. No CSS class selectors. `waitForSelector` with a short timeout; treat failure as `SelectorDriftError` (not a silent no-op).
- **D-12:** Session persistence via Playwright `storage_state()` — login cookies/localStorage serialized to `~/.qcai/cloud_session.json`. Reused on every run. When session expires, re-login required.

### Claude's Discretion

- Login flow design: best auth approach (interactive browser popup for first-time login, then session reuse). Not discussed by user — planner decides the UX for `qc cloud login` or equivalent.
- Error types: `CloudError` and `SelectorDriftError` should inherit from `QCToneAIError` (root exception, same pattern as Phase 2/3 typed errors).
- Display format details for `qc search` verbose list: exact column widths, truncation, rich styling — follow the "dense but scannable" pattern from `qc read` output.

### Deferred Ideas (OUT OF SCOPE)

- **AI curation of search results** — deferred to v2.
- **`qc cloud list`** — Command to browse local library — deferred to Phase 5.
- **`qc cloud login`** as an explicit subcommand — may be Phase 4 or Phase 5 CLI polish.
- **`qc search --limit N`** flag — deferred to Phase 5 CLI polish.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CLOUD-01 | User can search Cortex Cloud for captures and presets by keyword using Playwright browser automation | Playwright Python `>=1.40` confirmed; XHR interception pattern documented; login URL identified as `cloud.neuraldsp.com/cloud/login` |
| CLOUD-02 | User can browse search results with preset metadata (name, author, rating, block count) | Cortex Cloud web shows name/author/rating; block count presence unverified — marked ASSUMED; XHR interception best path to get structured JSON |
| CLOUD-03 | User can download a cloud preset or capture to a local library | CRITICAL: Cortex Cloud's browser "Download" button queues to device over WiFi — NOT to local disk. See Critical Finding §1 below. XHR interception of the preset data endpoint is the viable path. |
| CLOUD-04 | User can push a downloaded cloud preset directly to the Quad Cortex device in one command | Presets: `SessionManager.write_preset()` path is confirmed. Captures: different install path confirmed — requires `set_capture()` with a library key, NOT `write_preset()`. See Critical Finding §2. |
</phase_requirements>

---

## Summary

Phase 4 delivers Cortex Cloud integration via Playwright Python browser automation. Research uncovered two critical architectural constraints that change the implementation approach significantly:

**Critical Finding 1 — The "Download" button queues to device over WiFi, NOT to local disk.** Cortex Cloud's web UI download button adds items to a queue that syncs to the QC device over WiFi when you open the Downloads folder. It does not trigger a file download to the user's computer. This means the two-step flow in D-01 (`qc download` saves to `~/.qcai/cloud/`) cannot be implemented by clicking the web UI download button. The viable path is Playwright's network interception (`page.on("response")` or `page.route()`) to capture the preset binary data from the XHR API responses that the React SPA fetches. The specific API endpoint and binary format require verification against the live site.

**Critical Finding 2 — Captures and presets have fundamentally different device push paths.** A downloaded preset file uses `SessionManager.write_preset(preset_graph)` via `ProtobufCodec.decode_bytes()`. A Neural Capture is NOT a preset — it is a named library entry identified by a 64-character content hash, installed via `set_capture(cell, capture)` where `capture.key` is the hash. The local library stores these differently. Pushing a capture requires the device to already have the capture in its Neural Capture library (populated over WiFi from Cortex Cloud). This is a scope and architecture challenge for Phase 4.

**Primary recommendation:** Use Playwright network interception (`page.on("response")`) to capture the JSON API responses from Cortex Cloud's React SPA when performing a search, extract preset metadata from the JSON, and extract the preset binary data URL from the preset detail API endpoint. Actual binary download uses `httpx` or `requests` with the authenticated cookies extracted from Playwright. Store the raw `.pb` binary locally. The push path for presets is `ProtobufCodec.decode_bytes()` → `SessionManager.write_preset()`. Captures require a separate strategy (scope clarification needed with user).

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Search Cortex Cloud | Protocol Layer (CloudBrowser) | CLI | CloudBrowser owns Playwright; CLI calls it and formats output |
| Session auth/login | Protocol Layer (CloudBrowser) | Filesystem (`~/.qcai/cloud_session.json`) | Browser automation + cookie persistence |
| XHR interception | Protocol Layer (CloudBrowser) | — | Playwright `page.on("response")` runs inside browser context |
| Local library write | Filesystem | CLI | `~/.qcai/cloud/presets/` and `captures/` are pure I/O |
| Preset push | Protocol Layer (SessionManager) | ProtobufCodec | Existing USB push path unchanged |
| Capture push | Protocol Layer (SessionManager) | — | Different path from preset; requires research of `set_capture()` equivalent |
| Search result display | CLI | rich | `qc search` renders JSON from CloudBrowser |
| Error handling | CloudBrowser (adapter) | CLI | `SelectorDriftError` and `CloudError` surfaced at CLI |

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|-------------|
| playwright (Python) | `>=1.40` [VERIFIED: PyPI — 1.65.3 current] | Browser automation for Cortex Cloud | Only viable path; no public API; session persistence via `storage_state()` |
| Chromium (bundled) | Via `playwright install chromium` | Browser engine | Bundled; no separate install; works headless |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | `>=0.27` [ASSUMED] | Download binary bytes from API URL | After Playwright captures the asset URL and authenticated cookies; httpx reuses the auth cookie jar |
| rich | `>=13.0` [VERIFIED: pyproject.toml — already in project] | Terminal output for `qc search` display | Already in project; use `rich.table.Table` or `rich.console.Console` |
| click | `>=8.0` [VERIFIED: pyproject.toml — already in project] | CLI command definitions | Already in project; `qc search` and `qc download` follow `qc build` pattern |
| pathlib | stdlib | Local library path management | `~/.qcai/cloud/presets/` path construction |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|---------|
| Playwright XHR interception | DOM scraping | XHR gives clean JSON; DOM is fragile and fails on React re-renders |
| httpx for binary download | Playwright `expect_download()` | `expect_download()` only works if the site triggers a real browser download; Cortex Cloud's download button queues to device WiFi instead |
| `page.on("response")` passive capture | `page.route()` active interception | `page.on` is simpler for read-only capture; `page.route()` needed only if request modification is required |

**Installation:**
```bash
uv add "playwright>=1.40"
uv run playwright install chromium
# httpx if needed for binary downloads:
uv add "httpx>=0.27"
```

**Version verification:**
```bash
# Python PyPI confirmed:
# playwright: 1.65.3 (2026-12-02) [VERIFIED: PyPI]
# httpx: latest ~0.27.x [ASSUMED — needs verification]
```

---

## Package Legitimacy Audit

> slopcheck was not available at research time. All packages marked [ASSUMED] must be gated behind `checkpoint:human-verify` before install.

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| playwright | PyPI | 6+ yrs | Very high (Microsoft) | github.com/microsoft/playwright | [OK — Microsoft official] | Approved [VERIFIED: PyPI + official GitHub] |
| httpx | PyPI | 5+ yrs | Very high | github.com/encode/httpx | Not run | [ASSUMED] — checkpoint before install |
| rich | PyPI | — | — | — | Not needed | Already in project dependencies |
| click | PyPI | — | — | — | Not needed | Already in project dependencies |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none
**slopcheck not available:** `httpx` is tagged `[ASSUMED]` — planner must add `checkpoint:human-verify` before its install task.

---

## Architecture Patterns

### System Architecture Diagram

```
qc search "plexi crunch"
        │
        ▼
   CloudBrowser (cloud_browser.py)
   ┌─────────────────────────────────────────┐
   │  Playwright Context                      │
   │  ┌─────────────────────────────────────┐│
   │  │ 1. Restore storage_state()          ││
   │  │    ~/.qcai/cloud_session.json       ││
   │  │                                     ││
   │  │ 2. Navigate to /cloud/search?q=...  ││
   │  │    page.on("response") intercepts   ││
   │  │    JSON API responses               ││
   │  │                                     ││
   │  │ 3. Wait for search results API call ││
   │  │    Extract: name, author, rating,   ││
   │  │    type (preset/capture), id        ││
   │  └─────────────────────────────────────┘│
   │                                          │
   │  Returns: List[CloudSearchResult]        │
   └─────────────────────────────────────────┘
        │
        ▼ (returned to CLI)
   qc search output: 5 results, numbered

qc download 2
        │
        ▼
   CloudBrowser.download_preset(id)
   ┌─────────────────────────────────────────┐
   │  1. Navigate to preset detail page      │
   │  2. Intercept API call that returns     │
   │     preset binary URL or binary bytes   │
   │  3. Fetch bytes with auth cookies       │
   │     (httpx + playwright cookie jar)     │
   │  4. Write bytes to local disk           │
   │     ~/.qcai/cloud/presets/<name>.pb     │
   └─────────────────────────────────────────┘
        │
        ▼
   CloudLibrary writes file, CLI prints path + hint:
   "Saved: ~/.qcai/cloud/presets/Plexi Crunch.pb"
   "Push with: qc push ~/.qcai/cloud/presets/Plexi\\ Crunch.pb"

── SESSION EXPIRY PATH ──────────────────────────────────
   CloudBrowser detects no post-login element
        │
        ▼
   Launch VISIBLE browser (headless=False)
   User logs in manually
        │
        ▼
   context.storage_state(path="~/.qcai/cloud_session.json")
   CloudBrowser retries original command
```

### Recommended Project Structure

```
src/qcai/
├── cloud_browser.py     # CloudBrowser adapter (ALL selectors here, no USB imports)
├── cloud_library.py     # CloudLibrary — local file I/O for ~/.qcai/cloud/
├── cloud_models.py      # CloudSearchResult dataclass (name, author, rating, type, id)
├── errors.py            # + CloudError, SelectorDriftError (new additions)
└── cli.py               # + qc search, qc download commands
```

### Pattern 1: Playwright Session Persistence (storage_state)

**What:** Save and restore browser auth cookies/localStorage across runs.
**When to use:** Every run after first login; avoids re-login latency and anti-bot triggers.

```python
# Source: https://qaskills.sh/blog/playwright-python-authentication-storage-state-guide
import pathlib
from playwright.sync_api import sync_playwright

SESSION_PATH = pathlib.Path.home() / ".qcai" / "cloud_session.json"

# Save after login:
context.storage_state(path=str(SESSION_PATH))

# Restore on subsequent runs:
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    if SESSION_PATH.exists():
        context = browser.new_context(storage_state=str(SESSION_PATH))
    else:
        context = browser.new_context()
    page = context.new_page()
```

### Pattern 2: XHR/Fetch Response Interception

**What:** Passively capture JSON API responses from a React SPA without DOM scraping.
**When to use:** When the page data comes from XHR/fetch calls (Cortex Cloud is a React SPA).

```python
# Source: https://medium.com/@benawk/capturing-network-requests-and-responses-using-python-and-playwright
import json

results = []

def handle_response(response):
    if "json" in response.headers.get("content-type", ""):
        # Filter to Cortex Cloud API calls only
        if "neuraldsp" in response.url and response.status == 200:
            try:
                data = response.json()
                results.append(data)
            except Exception:
                pass

page.on("response", handle_response)
page.goto("https://cloud.neuraldsp.com/cloud/search?q=plexi+crunch")
page.wait_for_load_state("networkidle")  # Wait for SPA to settle
# results now contains all JSON API responses
```

### Pattern 3: Session Validation Before Each Operation

**What:** Confirm authenticated state before any cloud operation; re-login if expired.
**When to use:** Every `qc search` and `qc download` invocation.

```python
# Source: https://dev.to/amals367/persisting-login-sessions-in-headless-playwright-automation-k07
def _ensure_authenticated(page, context, session_path):
    """Verify post-login state; trigger interactive re-login if expired."""
    page.goto("https://cloud.neuraldsp.com/cloud")
    # Check for a known post-login element (aria-label or data-testid for avatar/profile)
    # SELECTOR IS ASSUMED — must be verified against live site:
    try:
        page.wait_for_selector("[aria-label='User profile']", timeout=3000)
        return  # Already authenticated
    except Exception:
        pass  # Session expired — trigger re-login

    # Session expired: open visible browser for human login
    browser_visible = p.chromium.launch(headless=False)
    visible_ctx = browser_visible.new_context()
    visible_page = visible_ctx.new_page()
    visible_page.goto("https://cloud.neuraldsp.com/cloud/login")
    # Wait for user to complete login (detected by post-login element)
    visible_page.wait_for_selector("[aria-label='User profile']", timeout=120_000)
    visible_ctx.storage_state(path=str(session_path))
    browser_visible.close()
```

### Pattern 4: SelectorDriftError on waitForSelector Timeout

**What:** Treat selector timeout as a signalled contract violation, not a silent no-op.
**When to use:** Every Playwright locator operation in cloud_browser.py.

```python
# Pattern follows PITFALLS.md Pitfall 7 and D-11
from qcai.errors import SelectorDriftError

try:
    page.wait_for_selector("[data-testid='search-result-item']", timeout=5000)
except Exception as exc:
    raise SelectorDriftError(
        "Search result selector '[data-testid=search-result-item]' not found — "
        "Neural DSP may have redeployed the frontend. Update cloud_browser.py."
    ) from exc
```

### Anti-Patterns to Avoid

- **DOM scraping with CSS class selectors:** React generates hashed class names (`sc-abc123`). They change on every deploy. Never use them.
- **Hard sleeps (`page.wait_for_timeout(3000)`):** Use `wait_for_selector`, `wait_for_load_state("networkidle")`, or `wait_for_response()`. No hard-coded delays.
- **Clicking the Cortex Cloud "Download" button:** This queues for WiFi delivery to the QC device, NOT a file download to the local computer. The downloaded file never lands in the browser's download directory.
- **Storing raw credentials in code:** Use `~/.qcai/cloud_session.json` for session persistence. Never hardcode password or store it in a config file.
- **Importing USB/codec modules into CloudBrowser:** `cloud_browser.py` must have zero imports from `session.py`, `codec.py`, or `transport.py`. Layer separation is mandatory (CLAUDE.md).
- **Assuming captures use the same push path as presets:** They do not — see Critical Finding §2 and the Captures section below.

---

## Critical Findings (D-04 and D-05 Resolved)

### Critical Finding 1: Download Mechanism — XHR Interception Required (D-04 partial resolution)

**Finding:** Cortex Cloud's "Download" button on the web UI does NOT trigger a browser file download. It queues the item for WiFi sync to the connected QC device. The user must then open the Downloads folder on the device to pull the file over WiFi. [CITED: Neural DSP official documentation via web research]

**Implication for D-01:** `qc download <id>` cannot work by clicking the web UI download button. The binary preset data must be obtained via one of these approaches:

1. **XHR interception (RECOMMENDED):** Intercept the JSON API calls that the React SPA makes when browsing preset details. The API likely returns a URL to the binary preset file (or the binary itself). Use Playwright's `page.on("response")` to capture the response containing the preset binary URL, then fetch the bytes with `httpx` using the authenticated cookie jar extracted from Playwright.

2. **Direct API call with auth token:** After logging in via Playwright and saving `storage_state()`, extract the JWT access token from localStorage (`origins[].localStorage`), then make authenticated REST/GraphQL requests directly to the Cortex Cloud API endpoint. This avoids running a full browser for each download.

**On-disk format:** The QC device stores presets internally as `.pb` files (protobuf binary, path: `/media/p4/Presets/My Presets/<name>.pb`). [CITED: pyquadcortex changelog + source code showing `<setlist>/<name>.pb` wire shape] The `.cor` extension seen in third-party preset packs is a container/zip format used for distributing packs via USB — NOT what the QC uses internally and NOT what `ProtobufCodec.decode_bytes()` reads directly. The actual preset bytes from the cloud API are likely raw protobuf (possibly gzip-compressed, as `codec.py` already handles gzip magic bytes).

**[ASSUMED]** The exact binary format returned by the Cortex Cloud API endpoint (protobuf vs. base64-encoded protobuf vs. JSON-wrapped vs. something else) is UNKNOWN until verified against the live API. Plan must include a Wave 0 investigation task where the developer inspects the network traffic on `cloud.neuraldsp.com` using browser DevTools.

### Critical Finding 2: Captures Require a Different Push Path (D-05 resolution)

**Finding:** A Neural Capture is NOT a preset. It is a named library entry identified by a 64-character content hash. [CITED: pyquadcortex `client.py` `set_capture()` method and `captures()` method]

The device's capture library contains 2000+ entries (factory + user). To "install" a capture on the device, Cortex Cloud adds the capture to the QC's Downloads folder (via WiFi sync), after which the capture appears in the device's Neural Capture library at `local_nc_root`. The capture is then placed on the grid by calling a protocol command equivalent to `set_capture(cell, capture)` where `capture.key` is the 64-char hash and `capture.name` is the display name.

**Push path for captures:**
- Preset: `ProtobufCodec.decode_bytes(raw_bytes)` → `PresetGraph` → `SessionManager.write_preset(preset_graph, slot=N)` — a full write of a preset to a slot.
- Capture: First needs to exist in the device's local capture library (populated from cloud over WiFi). Then placed on the grid cell with a USB command that sets the `file_name` parameter to `<64-char-hash><display-name>`.

**Implication for Phase 4 scope:** `qc push <capture-file>` for a capture cannot work the same way as for a preset. If the capture has never been downloaded to the device over WiFi, the content hash does not exist in `local_nc_root` and the placement command fails. The two-step flow for captures is therefore: (1) queue cloud download via Playwright, (2) wait for WiFi sync to device, (3) place capture in a preset slot.

**Recommendation for planner:** Phase 4 should initially scope the push path to **presets only** for `qc push`. Capture push requires the user to have WiFi sync the capture to the device first, which is outside the USB push flow. Alternatively, `qc download` for a capture can save the metadata (name + hash) locally as a `.json` sidecar, with `qc push` for captures queuing via Playwright (not USB). This is a discretion decision for the planner — the user has not specified.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Browser session management | Custom cookie serialization | Playwright `storage_state()` | Handles cookies + localStorage atomically; battle-tested |
| File download tracking | Custom download event loop | `page.expect_download()` | Handles race conditions; provides `suggested_filename` and `save_as()` |
| JSON API discovery | Manual URL guessing | `page.on("response")` with content-type filter | Passively captures all XHR/fetch; works even when API URLs are obscure |
| Session expiry detection | Polling the login URL | `wait_for_selector(post_login_element, timeout)` with fallback | Standard pattern; short timeout = fast expiry detection |
| Auth credential storage | Local config file | macOS Keychain (Phase 5 concern) | For Phase 4 MVP, `storage_state()` avoids storing credentials at all |
| HTTP requests with auth | Re-implementing cookie headers | `httpx` with cookies extracted from Playwright storage_state | `storage_state` JSON contains cookies; httpx can consume them directly |

---

## Runtime State Inventory

> Phase 4 adds new persistent state. Not a rename/migration phase, but new state must be inventoried.

| Category | Items | Action Required |
|----------|-------|----------------|
| Stored data | `~/.qcai/cloud_session.json` — Playwright storage_state; `~/.qcai/cloud/presets/*.pb` and `captures/*.json` | Directories created on first use; no migration needed |
| Live service config | Cortex Cloud web login session (server-side) | None — handled by storage_state persistence |
| OS-registered state | None | None |
| Secrets/env vars | No password stored; session token only via storage_state | No .env changes required; session file is gitignored by default |
| Build artifacts | None | None |

---

## Common Pitfalls

### Pitfall 1: Clicking the "Download" Button Expecting a File
**What goes wrong:** Automation clicks the star/download button on `cloud.neuraldsp.com`, waits for a file download, and times out forever. No browser download event fires.
**Why it happens:** The button queues for device WiFi sync, not a local file. This is the most common misunderstanding about the Cortex Cloud download flow.
**How to avoid:** Never use `expect_download()` for the cloud download button. Use `page.on("response")` to intercept the preset data from API calls instead.
**Warning signs:** `expect_download()` timeout after clicking the download button.

### Pitfall 2: Selector Drift After Neural DSP Frontend Deploy
**What goes wrong:** `wait_for_selector("[data-testid='search-result']")` times out even though the page loaded. Neural DSP redeployed the frontend and changed element identifiers.
**Why it happens:** React SPAs deploy continuously. `data-testid` attributes are more stable than CSS classes, but not immutable. Neural DSP confirmed this risk (Pitfall 7 in PITFALLS.md).
**How to avoid:** Thin adapter pattern — all selector strings live in `cloud_browser.py` only. When one breaks, change one file. Treat timeout as `SelectorDriftError`, not a generic exception.
**Warning signs:** `page.wait_for_selector()` raises `TimeoutError`; page renders visually but automation can't find elements.

### Pitfall 3: Session Expiry Mid-Operation
**What goes wrong:** `cloud_session.json` was saved 8 days ago. JWT access token has expired. Playwright navigates to a preset detail page but gets redirected to login. The automation tries to scrape the login page and returns empty results.
**Why it happens:** Cortex Cloud uses JWT tokens; access tokens expire (typically 15-60 min), refresh tokens expire (typically 7-30 days). After expiry, `cloud.neuraldsp.com` redirects to `/cloud/login`.
**How to avoid:** Always check for a known post-login element (profile avatar aria-label) before any operation. On failure, trigger interactive visible browser for human re-login, then save new storage_state. See Pattern 3 above.
**Warning signs:** Current URL contains `/login` after navigating to a preset URL.

### Pitfall 4: Capturing Binary Data vs. JSON Metadata
**What goes wrong:** XHR interception captures the search result JSON (preset names, authors) but not the actual binary preset bytes. When `qc download` tries to get the bytes, it only has metadata.
**Why it happens:** The search endpoint returns metadata (JSON). The binary download requires a separate API call, often to a CDN URL embedded in the metadata.
**How to avoid:** Two-stage extraction — (1) intercept search API for metadata, (2) navigate to preset detail page and intercept the response that contains the binary URL or binary data. The binary URL will typically be a signed CDN URL.
**Warning signs:** `result["preset_data"]` is a URL string, not bytes; `base64.b64decode()` raises because the value is a URL.

### Pitfall 5: Capture Push Path Confusion
**What goes wrong:** `qc push ~/.qcai/cloud/captures/My Capture.json` calls `SessionManager.write_preset()` with a capture file. The command either errors or silently writes garbage to the device.
**Why it happens:** Captures are not presets. They are referenced by content hash and must already exist in the device's Neural Capture library at `local_nc_root`.
**How to avoid:** Separate the push codepath by type. Preset files use `write_preset()`. Capture push must use the protocol command equivalent to `set_capture()`. In Phase 4 MVP, `qc push` for captures should print an informative error: "Captures must be synced to the device via WiFi (open Downloads folder on QC). Then use `qc place-capture`."
**Warning signs:** `write_preset()` succeeds but the device shows a blank block.

### Pitfall 6: Playwright Selector Assumptions
**What goes wrong:** Research documents assumed selectors like `[data-testid='search-result-item']` or `[aria-label='User profile']`. Implementation uses these without verifying them on the live site, and they don't exist.
**Why it happens:** Cortex Cloud's exact DOM structure was not inspectable during research (requires login + live browser). All selectors in this research are ASSUMED.
**How to avoid:** Wave 0 of Phase 4 must include a task: "Open `cloud.neuraldsp.com` in a real browser with DevTools, inspect the actual `data-testid` and `aria-label` attributes for: login form, search box, search result list items, preset detail page, and download/star button. Update `cloud_browser.py` with verified selectors."
**Warning signs:** All selectors fail on first run.

---

## Code Examples

### Session Restore and First-Login Flow

```python
# Source: https://qaskills.sh/blog/playwright-python-authentication-storage-state-guide
# Source: https://dev.to/amals367/persisting-login-sessions-in-headless-playwright-automation-k07

import pathlib
from playwright.sync_api import sync_playwright

SESSION_FILE = pathlib.Path.home() / ".qcai" / "cloud_session.json"
LOGIN_URL = "https://cloud.neuraldsp.com/cloud/login"
CLOUD_URL = "https://cloud.neuraldsp.com/cloud"

class CloudBrowser:
    def __enter__(self):
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        if SESSION_FILE.exists():
            self._ctx = self._browser.new_context(
                storage_state=str(SESSION_FILE)
            )
        else:
            self._ctx = self._browser.new_context()
        self._page = self._ctx.new_page()
        return self

    def __exit__(self, *args):
        self._browser.close()
        self._pw.stop()

    def _ensure_authenticated(self):
        self._page.goto(CLOUD_URL)
        try:
            # [ASSUMED selector — verify against live site]
            self._page.wait_for_selector(
                "[aria-label='User profile']", timeout=3000
            )
            return
        except Exception:
            pass
        # Session expired — interactive re-login
        self._browser.close()
        browser_visible = self._pw.chromium.launch(headless=False)
        ctx = browser_visible.new_context()
        page = ctx.new_page()
        page.goto(LOGIN_URL)
        # Wait up to 2 minutes for user to complete login
        page.wait_for_selector("[aria-label='User profile']", timeout=120_000)
        ctx.storage_state(path=str(SESSION_FILE))
        browser_visible.close()
        # Reinit headless context with fresh session
        self._browser = self._pw.chromium.launch(headless=True)
        self._ctx = self._browser.new_context(storage_state=str(SESSION_FILE))
        self._page = self._ctx.new_page()
```

### XHR Interception for Search Results

```python
# Source: https://medium.com/@benawk/capturing-network-requests-and-responses-using-python-and-playwright
import json

def search(self, query: str, limit: int = 5) -> list:
    captured_responses = []

    def handle_response(response):
        ct = response.headers.get("content-type", "")
        if "json" in ct and "neuraldsp" in response.url:
            try:
                captured_responses.append({
                    "url": response.url,
                    "body": response.json()
                })
            except Exception:
                pass

    self._page.on("response", handle_response)
    # [ASSUMED URL pattern — verify against live site]
    self._page.goto(
        f"https://cloud.neuraldsp.com/cloud/search?q={query}"
    )
    self._page.wait_for_load_state("networkidle")
    self._page.remove_listener("response", handle_response)
    # Parse captured_responses to find the search results API call
    return self._parse_search_responses(captured_responses, limit)
```

### Download with Authenticated Cookie Reuse

```python
# Source: storage_state JSON structure from official Playwright docs
import httpx

def download_preset(self, preset_id: str, dest_dir: pathlib.Path) -> pathlib.Path:
    # Navigate to preset detail page; capture the binary URL from XHR
    binary_url = None  # Set by response handler [ASSUMED — verify URL structure]

    def capture_binary_url(response):
        nonlocal binary_url
        if "neuraldsp" in response.url and "preset" in response.url:
            try:
                data = response.json()
                # [ASSUMED key — verify against live API response]
                binary_url = data.get("download_url") or data.get("file_url")
            except Exception:
                pass

    self._page.on("response", capture_binary_url)
    # [ASSUMED URL pattern — verify]
    self._page.goto(f"https://cloud.neuraldsp.com/cloud/preset/{preset_id}")
    self._page.wait_for_load_state("networkidle")

    if not binary_url:
        raise CloudError(f"No binary URL found for preset {preset_id}")

    # Extract cookies from storage_state for httpx
    state = self._ctx.storage_state()
    cookies = {c["name"]: c["value"] for c in state.get("cookies", [])}
    response = httpx.get(binary_url, cookies=cookies, follow_redirects=True)
    response.raise_for_status()

    dest_dir.mkdir(parents=True, exist_ok=True)
    # [ASSUMED] Filename from response header or preset name
    filename = response.headers.get("content-disposition", "").split("filename=")[-1].strip('"') or f"{preset_id}.pb"
    dest = dest_dir / filename
    dest.write_bytes(response.content)
    return dest
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|-----------------|--------------|--------|
| Playwright `storage_state` saves cookies only | Now also saves `indexed_db=True` opt-in for IndexedDB | Playwright 1.46 | Cortex Cloud may use IndexedDB for auth — test both |
| Puppeteer Python bindings (pyppeteer) | `playwright` Python package | 2023 | playwright overtook puppeteer 3-4x downloads; pyppeteer is unmaintained |
| Star system in Cortex Cloud app | Download queue system (no star) | Cortex Cloud 2.0 (2023) | "Star" vocabulary gone; use "download queue" |
| `cloud.neuraldsp.com/cloud/login` | Confirmed login URL | — | Login page URL confirmed from web search |

**Deprecated/outdated:**
- `pyppeteer`: Unmaintained Python Puppeteer port. Never use.
- Cortex Cloud "Star" terminology: Replaced by "Download" (queue to device). Documentation using "star" is outdated.

---

## Open Questions

1. **What is the exact Cortex Cloud API endpoint for preset binary data?**
   - What we know: The site is a React SPA that fetches JSON from the Neural DSP backend. The search results show preset metadata. Preset binary bytes are protobuf (possibly gzip-compressed).
   - What's unclear: Whether the API returns a CDN URL for the binary or the binary bytes directly. Whether the API uses REST, GraphQL, or something custom.
   - Recommendation: Wave 0 investigation task — developer opens DevTools Network tab on `cloud.neuraldsp.com`, performs a search and preset detail view, identifies the JSON response that contains the binary URL or binary data.

2. **What `data-testid` and `aria-label` attributes does `cloud.neuraldsp.com` actually use?**
   - What we know: The site was described as accessibility-first by Neural DSP ("supports keyboard navigation & screen readers"). This is a strong signal that semantic attributes exist.
   - What's unclear: Exact attribute names for: login form fields, search input, search result list items, preset detail view, download button.
   - Recommendation: Wave 0 task — inspect live DOM with DevTools. All selectors in `cloud_browser.py` are placeholders until this is done.

3. **What metadata does the search results API return? Does it include block count?**
   - What we know: The UI shows name, author, rating, type. Block count visibility is unconfirmed.
   - What's unclear: Whether `block_count` is a field in the search results JSON or requires a separate detail API call.
   - Recommendation: Accept that block count may not be available from the search API. CLOUD-02 says "block count" but it may need to be omitted if not in the search response.

4. **Capture push: scope in Phase 4 or defer to Phase 5?**
   - What we know: Captures cannot be pushed via `write_preset()`. They require WiFi sync to the device first, then a grid placement command with the content hash.
   - What's unclear: Whether the user wants a full capture push capability in Phase 4 or if documenting the limitation is sufficient.
   - Recommendation: Planner decision. Phase 4 MVP scope can be: preset download + push fully automated; capture download saves metadata locally; capture push prints "sync to device via WiFi first" guidance.

5. **Is the Cortex Cloud login `cloud.neuraldsp.com/cloud/login` or `neuraldsp.com/login`?**
   - What we know: Web search returned both `cloud.neuraldsp.com/cloud/login` and `neuraldsp.com/login` as login URLs.
   - What's unclear: Whether authentication is SSO (one login for both) or separate.
   - Recommendation: Wave 0 task — visit `cloud.neuraldsp.com` and observe the actual redirect for unauthenticated users.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | All code | ✓ | 3.12 (confirmed from project) | — |
| uv | Package management | ✓ | latest (confirmed from CLAUDE.md) | — |
| playwright (Python) | CloudBrowser | ✗ — not in pyproject.toml yet | — (1.65.3 on PyPI) | None — must add |
| Chromium browser engine | Playwright | ✗ — not installed | — | None — `playwright install chromium` required |
| httpx | Binary download | ✗ — not in pyproject.toml yet | — (~0.27.x on PyPI) | `requests` (alternative if httpx flagged) |

**Missing dependencies with no fallback:**
- `playwright>=1.40` — must be added to `pyproject.toml` and `playwright install chromium` must be run. Wave 0 task.

**Missing dependencies with fallback:**
- `httpx` — if slopcheck flags it, can substitute `requests>=2.28` (stdlib-adjacent, very well established). Requests is [ASSUMED] by the project would already have it via transitive deps but not guaranteed.

---

## Validation Architecture

> `nyquist_validation: true` in `.planning/config.json` — section required.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.x |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` `testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_cloud_browser.py -x` |
| Full suite command | `uv run pytest tests/ -x` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CLOUD-01 | CloudBrowser.search() returns CloudSearchResult list from mocked XHR | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_returns_results -x` | ❌ Wave 0 |
| CLOUD-01 | SelectorDriftError raised when search selector times out | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_selector_drift -x` | ❌ Wave 0 |
| CLOUD-02 | Search results contain name, author, rating, type fields | unit (mock) | `pytest tests/test_cloud_browser.py::test_search_result_metadata -x` | ❌ Wave 0 |
| CLOUD-03 | CloudBrowser.download_preset() writes bytes to correct path | unit (mock) | `pytest tests/test_cloud_browser.py::test_download_writes_file -x` | ❌ Wave 0 |
| CLOUD-03 | CloudLibrary.save() creates flat directory structure | unit | `pytest tests/test_cloud_library.py::test_save_flat_structure -x` | ❌ Wave 0 |
| CLOUD-04 | ProtobufCodec.decode_bytes() reads .pb file from cloud library | unit | `pytest tests/test_cloud_push.py::test_push_preset_roundtrip -x` | ❌ Wave 0 |
| CLOUD-04 | CloudError inherits from QCToneAIError | unit | `pytest tests/test_errors.py::test_cloud_error_hierarchy -x` | ❌ Wave 0 |
| CLOUD-04 | SelectorDriftError inherits from QCToneAIError | unit | `pytest tests/test_errors.py::test_selector_drift_error_hierarchy -x` | ❌ Wave 0 |

**Note:** All cloud tests must mock Playwright. Live browser tests are `manual-only` (require login + live site). Testing strategy: mock `sync_playwright` and inject captured fixture responses.

### Sampling Rate

- **Per task commit:** `uv run pytest tests/test_cloud_browser.py tests/test_cloud_library.py tests/test_errors.py -x`
- **Per wave merge:** `uv run pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_cloud_browser.py` — covers CLOUD-01, CLOUD-02, CLOUD-03 (mocked Playwright)
- [ ] `tests/test_cloud_library.py` — covers CLOUD-03 local file I/O
- [ ] `tests/test_cloud_push.py` — covers CLOUD-04 preset decode + push path
- [ ] `tests/test_errors.py` — verify `CloudError` and `SelectorDriftError` hierarchy
- [ ] `tests/fixtures/cloud_search_response.json` — captured fixture from live API (Wave 0 investigation)
- [ ] `tests/fixtures/cloud_preset_binary.pb` — sample binary preset from cloud (Wave 0 investigation)
- [ ] Install task: `uv add "playwright>=1.40"` + `uv run playwright install chromium`

---

## Security Domain

> `security_enforcement` absent from config — treated as enabled.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes — Cortex Cloud login | Playwright `storage_state()` — no password stored; session token only |
| V3 Session Management | Yes — `cloud_session.json` | File permissions `0600`; gitignored; never committed |
| V4 Access Control | No — single-user personal tool | — |
| V5 Input Validation | Yes — user search query passed to URL | URL-encode search query before `page.goto()`; no shell injection risk since query goes into URL not shell |
| V6 Cryptography | No — session token stored as-is | No sensitive key derivation needed |

### Known Threat Patterns for Playwright + Cloud Auth

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Session token file readable by other users | Information Disclosure | `cloud_session.json` created with mode `0600`; check at write time |
| Playwright navigating to attacker-controlled URL | Tampering | Hardcode base URL `cloud.neuraldsp.com`; never interpolate user input as the domain |
| Search query injected into URL | Tampering | Use `urllib.parse.quote_plus(query)` before URL construction |
| Binary file from cloud is not a valid protobuf | Tampering | Wrap `ProtobufCodec.decode_bytes()` in try/except; raise `CloudError` on parse failure before writing to local library |

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The Cortex Cloud API returns preset binary data in raw protobuf format (gzip or plain), compatible with `ProtobufCodec.decode_bytes()` | Critical Finding 1, D-04 | If wrong: conversion layer needed; `qc push` for cloud downloads may be blocked until conversion is built |
| A2 | The Cortex Cloud web app uses `data-testid` or `aria-label` attributes on key interactive elements (search input, result list, login form) | Architecture Patterns, all selectors | If wrong: DOM selectors must be rebuilt from scratch after live inspection |
| A3 | The login page URL is `cloud.neuraldsp.com/cloud/login` | Pattern 3, Open Questions Q5 | If wrong: auth flow uses different URL; minor fix |
| A4 | The session validation element is `[aria-label='User profile']` or similar post-login avatar indicator | Pattern 1, Pattern 3 | If wrong: session expiry detection fails; re-login flow never triggered |
| A5 | The search results JSON response includes `name`, `author`, `rating`, `type` fields (preset vs. capture) | CLOUD-02, Open Questions Q3 | If wrong: metadata must be scraped from DOM or additional API call needed; display format may differ |
| A6 | `block_count` is available in the search API response | CLOUD-02 | If wrong (medium risk): omit block_count from `qc search` output |
| A7 | The preset binary URL is embedded in the JSON response for the preset detail page (not in a separate "export" API call) | Code Examples: download_preset() | If wrong: different API endpoint needed to get binary; download workflow changes |
| A8 | `httpx>=0.27` is a valid package for binary HTTP downloads with cookie auth | Standard Stack | If wrong (very low risk): substitute `requests>=2.28` |
| A9 | Playwright `storage_state()` with `indexed_db=False` (default) is sufficient for Cortex Cloud session persistence | Pattern 1 | If wrong: add `indexed_db=True` to `storage_state()` call |

---

## Sources

### Primary (HIGH confidence)
- pyquadcortex `src/pyquadcortex/protocol/client.py` — `write_preset()`, `set_capture()`, `captures()`, `save_current_preset()` — confirms preset vs capture push path difference and `.pb` file format
- pyquadcortex `changelog.md` — confirms `<setlist>/<name>.pb` wire shape, `is_downloads` field, `.pb` as the internal preset file format
- Playwright official site (playwright.dev) — `storage_state()` API, `expect_download()`, `page.on("response")` patterns
- PyPI `playwright` package (microsoft/playwright) — version 1.65.3, confirmed Microsoft official package

### Secondary (MEDIUM confidence)
- Neural DSP official announcement: Cortex Cloud 2.0 download queue system (replaces star) — WiFi sync mechanism confirmed
- Preset Bridge blog post (ilikekillnerds.com 2026-08-10) — confirms Puppeteer-based approach; confirms no public REST API; sharing via friend system
- cortexpresets.com — `.cor` extension for third-party preset packs (NOT the internal protobuf format)
- Playwright Python authentication patterns (qaskills.sh, dev.to) — storage_state save/restore patterns

### Tertiary (LOW confidence — marked ASSUMED)
- All Cortex Cloud DOM selectors — cannot verify without live login session
- Cortex Cloud API endpoint structure — not publicly documented; requires live DevTools inspection
- `httpx>=0.27` for binary download — standard Python HTTP library, well-known, but not verified against project

---

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH — Playwright is confirmed Microsoft package; session persistence pattern is well-documented
- Architecture (download mechanism): LOW-MEDIUM — The fundamental "no direct file download via browser button" finding is HIGH confidence; the XHR interception path is MEDIUM confidence (approach is correct; specific API responses are ASSUMED)
- Architecture (push path): HIGH for presets; MEDIUM for captures (confirmed from pyquadcortex source)
- Pitfalls: HIGH — derived from Playwright official docs + existing PITFALLS.md research
- DOM selectors: LOW — cannot verify without live session; all ASSUMED

**Research date:** 2026-12-02
**Valid until:** 2026-12-16 (14 days — Cortex Cloud frontend may change; selectors especially volatile)

**Critical pre-implementation requirement:** Wave 0 of Phase 4 MUST include a manual investigation task: open `cloud.neuraldsp.com` with DevTools, perform a search, view a preset detail, and record the actual `data-testid`/`aria-label` attributes and the JSON API response shapes. Without this, the Phase 4 implementation will be coding against assumed selectors and assumed API shapes.
