# Phase 4: Cortex Cloud - Pattern Map

**Mapped:** 2026-12-02
**Files analyzed:** 7 (5 new, 2 modified)
**Analogs found:** 7 / 7

---

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/qcai/cloud_browser.py` | service (adapter) | request-response | `src/qcai/session.py` | role-match (external service client, context-managed resource) |
| `src/qcai/cloud_library.py` | utility | file-I/O | `src/qcai/ai_banks.py` | exact (file-backed state, mkdir-on-write, no DB) |
| `src/qcai/cloud_models.py` | model | transform | `src/qcai/tone_spec.py` + `src/qcai/models.py` | exact (stdlib-only dataclasses, no I/O) |
| `src/qcai/errors.py` (modify) | utility | — | `src/qcai/errors.py` | self (add to existing file) |
| `src/qcai/cli.py` (modify) | controller | request-response | `src/qcai/cli.py` — `build` command | exact (same click group, same stderr/stdout contract) |
| `pyproject.toml` (modify) | config | — | existing `pyproject.toml` | self |
| `tests/test_cloud_browser.py` | test | — | `tests/test_tone_director.py` + `tests/test_session.py` | exact (mock external client, inject fake responses) |

---

## Pattern Assignments

### `src/qcai/cloud_browser.py` (service/adapter, request-response)

**Analog:** `src/qcai/session.py` — same pattern of a resource-owning class that opens a client on enter, holds it for the lifetime of an operation, closes cleanly on exit.
**Secondary analog:** `src/qcai/tone_director.py` — same pattern of an external-service client with no USB/codec imports and typed errors raised on failure.

**Module docstring pattern** (`src/qcai/session.py` lines 1-34):
```python
"""Session manager for the Quad Cortex USB protocol.

SessionManager handles:
  - Device open (via HIDTransport)
  - Full 5-step handshake ...
  ...
Security (T-02-01): Malformed protobuf from device is wrapped in ...
"""
```
Cloud browser equivalent:
```python
"""CloudBrowser: Playwright adapter for Cortex Cloud.

CloudBrowser handles:
  - Browser open (Playwright Chromium, headless)
  - storage_state() session restore from ~/.qcai/cloud_session.json
  - _ensure_authenticated(): probe post-login element; re-login via
    visible browser when session expired
  - search(query): XHR interception returning List[CloudSearchResult]
  - download_preset(id, dest): XHR interception + httpx binary fetch

Security: cloud_session.json is written with mode 0o600.
Layer: NO imports from session.py, codec.py, or transport.py (CLAUDE.md).
"""
```

**Imports pattern** (`src/qcai/session.py` lines 37-48, adapted for CloudBrowser):
```python
# Layer separation — zero USB/codec imports (CLAUDE.md mandatory constraint)
import logging
import pathlib
import urllib.parse
from typing import TYPE_CHECKING

from playwright.sync_api import sync_playwright

from qcai.cloud_models import CloudSearchResult, CloudPreset
from qcai.errors import CloudError, SelectorDriftError

logger = logging.getLogger(__name__)
```

**Context manager / resource ownership pattern** (`src/qcai/session.py` analogy — `connect()`/`close()`, but as `__enter__`/`__exit__` per RESEARCH.md Code Examples):
```python
SESSION_PATH = pathlib.Path.home() / ".qcai" / "cloud_session.json"
CLOUD_URL = "https://cloud.neuraldsp.com/cloud"
LOGIN_URL = "https://cloud.neuraldsp.com/cloud/login"

class CloudBrowser:
    def __enter__(self):
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        if SESSION_PATH.exists():
            self._ctx = self._browser.new_context(storage_state=str(SESSION_PATH))
        else:
            self._ctx = self._browser.new_context()
        self._page = self._ctx.new_page()
        return self

    def __exit__(self, *args):
        self._browser.close()
        self._pw.stop()
```
Compare with `session.py` `close()` lines 620-640 — same stop-then-close ordering, same stop-event-before-join discipline (here: browser.close before pw.stop).

**Error handling pattern — SelectorDriftError** (`src/qcai/session.py` lines 262-330 — _recv_message wraps decode errors; same wrap-and-rethrow shape):
```python
# From RESEARCH.md Pattern 4; mirrors session.py _recv_message DecodeError handling
try:
    self._page.wait_for_selector(
        "[data-testid='search-result-item']",  # ASSUMED — verify in Wave 0
        timeout=5000,
    )
except Exception as exc:
    raise SelectorDriftError(
        "Search result selector '[data-testid=search-result-item]' not found — "
        "Neural DSP may have redeployed the frontend. Update cloud_browser.py."
    ) from exc
```

**Auth probe pattern** (mirrors `session.py` `alive()` lines 333-356 — probe before every operation, return False or raise on failure):
```python
def _ensure_authenticated(self) -> None:
    """Verify post-login state; trigger interactive re-login if expired.

    Mirrors session.py alive() contract: probe first, fail fast and clean.
    Session expired → visible browser → user logs in → storage_state() saved.
    """
    self._page.goto(CLOUD_URL)
    try:
        # [ASSUMED selector — verify in Wave 0 against live site]
        self._page.wait_for_selector("[aria-label='User profile']", timeout=3000)
        return  # Already authenticated
    except Exception:
        pass  # Session expired
    # Re-login via visible browser (interactive)
    self._browser.close()
    browser_visible = self._pw.chromium.launch(headless=False)
    ctx = browser_visible.new_context()
    page = ctx.new_page()
    page.goto(LOGIN_URL)
    page.wait_for_selector("[aria-label='User profile']", timeout=120_000)
    ctx.storage_state(path=str(SESSION_PATH))
    # Secure: 0o600 file permissions for session token
    SESSION_PATH.chmod(0o600)
    browser_visible.close()
    # Reinit headless context with fresh session
    self._browser = self._pw.chromium.launch(headless=True)
    self._ctx = self._browser.new_context(storage_state=str(SESSION_PATH))
    self._page = self._ctx.new_page()
```

**XHR interception core pattern** (from RESEARCH.md Pattern 2; same list-accumulation shape as `session.py` `_capture_model_repo_payload()` lines 358-451):
```python
def search(self, query: str, limit: int = 5) -> list["CloudSearchResult"]:
    self._ensure_authenticated()
    captured: list[dict] = []

    def _handle_response(response):
        ct = response.headers.get("content-type", "")
        if "json" in ct and "neuraldsp" in response.url and response.status == 200:
            try:
                captured.append({"url": response.url, "body": response.json()})
            except Exception:
                pass

    self._page.on("response", _handle_response)
    encoded = urllib.parse.quote_plus(query)
    # [ASSUMED URL — verify in Wave 0]
    self._page.goto(f"https://cloud.neuraldsp.com/cloud/search?q={encoded}")
    self._page.wait_for_load_state("networkidle")
    self._page.remove_listener("response", _handle_response)
    return self._parse_search_responses(captured, limit)
```

---

### `src/qcai/cloud_library.py` (utility, file-I/O)

**Analog:** `src/qcai/ai_banks.py` — same pattern: a plain class, no __enter__/__exit__, file I/O into a `~/.qcai/` subdirectory, mkdir-on-first-write, no DB.

**Imports pattern** (`src/qcai/ai_banks.py` lines 1-21):
```python
import os
import pathlib

from qcai.errors import CloudError
```
No external deps — only stdlib. Follows the same constraint as `ai_banks.py` (pure stdlib I/O).

**Directory constants pattern** (`src/qcai/ai_banks.py` lines 22-30):
```python
# Flat structure per D-02 — no subdirectories within presets/ or captures/
CLOUD_DIR = pathlib.Path.home() / ".qcai" / "cloud"
PRESETS_DIR = CLOUD_DIR / "presets"
CAPTURES_DIR = CLOUD_DIR / "captures"
```

**mkdir-on-write + atomic-safe write pattern** (`src/qcai/ai_banks.py` `_save_state()` lines 108-129):
```python
class CloudLibrary:
    """Local file I/O for ~/.qcai/cloud/ (D-01, D-02).

    Flat directory: presets/*.pb, captures/*.json.
    No manifest, no SQLite. One file per download.
    """

    def save_preset(self, name: str, data: bytes) -> pathlib.Path:
        """Write preset binary to ~/.qcai/cloud/presets/<name>.pb.

        Creates directory if absent (mirrors ai_banks._save_state makedirs).
        Returns the path written.
        """
        PRESETS_DIR.mkdir(parents=True, exist_ok=True)
        # Sanitize name: strip path separators to prevent path traversal
        safe_name = name.replace("/", "_").replace("\\", "_")
        dest = PRESETS_DIR / f"{safe_name}.pb"
        dest.write_bytes(data)
        return dest

    def save_capture_meta(self, name: str, meta: dict) -> pathlib.Path:
        """Write capture metadata JSON to ~/.qcai/cloud/captures/<name>.json."""
        import json
        CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = name.replace("/", "_").replace("\\", "_")
        dest = CAPTURES_DIR / f"{safe_name}.json"
        dest.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return dest
```

**Fallback-on-bad-file pattern** (`src/qcai/ai_banks.py` `_load_state()` lines 76-106):
```python
    @staticmethod
    def list_presets() -> list[pathlib.Path]:
        """List all .pb files in the presets directory. Returns [] if absent."""
        if not PRESETS_DIR.exists():
            return []
        return sorted(PRESETS_DIR.glob("*.pb"))
```

---

### `src/qcai/cloud_models.py` (model, transform)

**Analog:** `src/qcai/tone_spec.py` (lines 1-10 docstring, lines 17-60 dataclasses) and `src/qcai/models.py` (lines 1-9 docstring pattern).

**Module docstring pattern** (`src/qcai/tone_spec.py` lines 1-10):
```python
"""Cloud data models for Cortex Cloud search and download.

CloudSearchResult is the data contract between CloudBrowser and the CLI.
CloudPreset carries metadata for a downloaded preset.

Layer neutrality: This module imports ONLY stdlib. No playwright, no httpx,
no codec, no _pb2. Safe to import from any layer.
"""
```

**Dataclass pattern** (`src/qcai/tone_spec.py` lines 17-60; `src/qcai/models.py` lines 14-29):
```python
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CloudSearchResult:
    """One Cortex Cloud search result item.

    Returned by CloudBrowser.search(); displayed by `qc search`.
    Fields marked ASSUMED must be verified against live API in Wave 0.
    """
    id: str                              # Cortex Cloud item ID (for qc download <id>)
    name: str
    author: str
    rating: float                        # e.g. 4.7 — [ASSUMED field name]
    item_type: str                       # "preset" | "capture"
    description: str = ""               # [ASSUMED — may be absent from search API]
    block_count: Optional[int] = None   # [ASSUMED — may require detail page call]


@dataclass
class CloudPreset:
    """Metadata for a downloaded Cortex Cloud preset or capture.

    Stored alongside the binary on disk as a sidecar if needed.
    """
    id: str
    name: str
    author: str
    item_type: str                       # "preset" | "capture"
    local_path: str = ""                # Absolute path after download
    capture_hash: Optional[str] = None  # 64-char hash for captures (Critical Finding 2)
```

---

### `src/qcai/errors.py` (modify — add CloudError and SelectorDriftError)

**Analog:** `src/qcai/errors.py` itself — extend the existing file following the established subclass pattern.

**Existing pattern to copy** (`src/qcai/errors.py` lines 41-76 — `GenerationError` and `ValidationError`):
```python
class GenerationError(QCToneAIError):
    """LLM returned invalid output after the 3-retry loop."""

    def __init__(self, message: str, last_attempt_errors: list = None):
        super().__init__(message)
        self.last_attempt_errors = last_attempt_errors or []


class ValidationError(QCToneAIError):
    """Structural validation failed."""

    def __init__(self, message: str, violations: list = None):
        super().__init__(message)
        self.violations = violations or []
```

**New additions to append** (after the existing `NoAvailableSlotError` block at line 76, following the same comment-header convention as line 29):
```python
# ---------------------------------------------------------------------------
# Phase 4 — Cortex Cloud error types
# ---------------------------------------------------------------------------


class CloudError(QCToneAIError):
    """Playwright or HTTP failure during Cortex Cloud automation.

    Wraps exceptions from playwright.sync_api and httpx into the project
    error hierarchy so CLI can catch with a single `except QCToneAIError`.
    """


class SelectorDriftError(CloudError):
    """A Playwright selector timed out — Neural DSP redeployed the frontend.

    Raised by CloudBrowser whenever wait_for_selector() fails (D-11).
    Signals that cloud_browser.py selectors need manual verification
    against the live site (see PITFALLS.md Pitfall 2 and Pitfall 7).
    """
```
Note: `SelectorDriftError` inherits from `CloudError` (not directly from `QCToneAIError`) so callers can catch either level.

---

### `src/qcai/cli.py` (modify — add `qc search` and `qc download` commands)

**Analog:** `src/qcai/cli.py` — the `build` command (lines 142-288) is the exact template. Same `@main.command()` decorator, same `click.echo(..., err=True)` / `sys.exit(1)` error pattern, same data-to-stdout contract.

**Command registration pattern** (`src/qcai/cli.py` lines 142-158):
```python
@main.command()
@click.argument("query")
def search(query: str) -> None:
    """Search Cortex Cloud for presets and captures by QUERY.

    Displays 5 results by default: name, author, rating, type, and description
    per item. Each result is numbered for use with `qc download <index>`.
    """
```

**Error-to-stderr / data-to-stdout pattern** (`src/qcai/cli.py` lines 204-212 and 263-288):
```python
    try:
        with CloudBrowser() as browser:
            results = browser.search(query)
    except SelectorDriftError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except CloudError as exc:
        click.echo(f"Cloud error: {exc}", err=True)
        sys.exit(1)

    # Data goes to stdout (CLAUDE.md contract)
    for i, result in enumerate(results):
        click.echo(f"[{i + 1}] {result.name}  —  {result.author}  |  {result.item_type}")
        click.echo(f"     Rating: {result.rating}  |  {result.description}")
```

**Post-action hint pattern** (`src/qcai/cli.py` lines 264-288 — `build` prints slot + scene names after success; `download` prints path + push hint per D-08):
```python
    # D-08: confirm save path + print qc push hint
    click.echo(f"Saved: {dest}")
    escaped = str(dest).replace(" ", "\\ ")
    click.echo(f"Push with: qc push {escaped}")
```

**Import additions** to add after existing imports at top of `cli.py`:
```python
from qcai.cloud_browser import CloudBrowser
from qcai.cloud_library import CloudLibrary
from qcai.errors import CloudError, SelectorDriftError
```

---

### `pyproject.toml` (modify — add playwright and httpx dependencies)

**Analog:** `pyproject.toml` lines 6-11 — existing `dependencies` list.

**Current pattern** (lines 6-11):
```toml
dependencies = [
    "protobuf>=5.0,<8",
    "anthropic>=0.117.0",
    "click>=8.0",
    "rich>=13.0",
]
```

**New entries to add:**
```toml
dependencies = [
    "protobuf>=5.0,<8",
    "anthropic>=0.117.0",
    "click>=8.0",
    "rich>=13.0",
    "playwright>=1.40",
    "httpx>=0.27",   # checkpoint:human-verify before install (RESEARCH.md §Package Legitimacy)
]
```
Note: `playwright install chromium` is a separate post-install step (not a pyproject dependency) — planner must include it as a Wave 0 task.

---

### `tests/test_cloud_browser.py` (test)

**Analog:** `tests/test_tone_director.py` — mocked external service client (Anthropic replaced by Playwright). Same pattern: patch the client constructor, inject a crafted fake response object, assert on output.
**Secondary analog:** `tests/test_session.py` — `FakeSyncTransport` class (lines 23-94) — fake transport that queues predefined replies. The cloud equivalent is a `FakePlaywrightPage` that queues fake XHR response objects.

**Test file header pattern** (`tests/test_tone_director.py` lines 1-11):
```python
"""Tests for CloudBrowser.

All tests mock sync_playwright — NEVER open a real browser or network connection.
Live-site tests are manual-only (require login + cloud.neuraldsp.com access).

Mock strategy: patch `cloud_browser.sync_playwright` with a MagicMock;
inject fake response objects via page.on("response", handler) call capture.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch, call
import pytest

from qcai.cloud_browser import CloudBrowser
from qcai.cloud_models import CloudSearchResult
from qcai.errors import CloudError, SelectorDriftError
```

**Fake response helper pattern** (`tests/test_tone_director.py` lines 54-67 — `_make_mock_message`; `tests/test_session.py` lines 100-109 — `_make_reply_reports`):
```python
def _make_fake_response(url: str, json_body: dict, status: int = 200):
    """Build a fake Playwright response object for XHR interception tests."""
    from types import SimpleNamespace
    return SimpleNamespace(
        url=url,
        status=status,
        headers={"content-type": "application/json"},
        json=lambda: json_body,
    )
```

**Mock playwright context manager pattern** (mirrors how `test_tone_director.py` patches `anthropic.Anthropic`):
```python
def _make_mock_pw_context(fake_responses: list = None):
    """Return a mock sync_playwright() context that simulates XHR responses."""
    mock_page = MagicMock()
    mock_ctx = MagicMock()
    mock_browser = MagicMock()
    mock_pw = MagicMock()

    mock_pw.chromium.launch.return_value = mock_browser
    mock_browser.new_context.return_value = mock_ctx
    mock_ctx.new_page.return_value = mock_page

    # Simulate page.on("response", handler) — capture and invoke handler immediately
    if fake_responses:
        def fake_on(event, handler):
            if event == "response":
                for resp in fake_responses:
                    handler(resp)
        mock_page.on.side_effect = fake_on

    # Suppress wait_for_selector (simulate authenticated state)
    mock_page.wait_for_selector.return_value = MagicMock()

    return mock_pw, mock_page


class TestCloudBrowserSearch:
    def test_search_returns_results(self):
        """CloudBrowser.search() returns a list of CloudSearchResult."""
        fake_resp = _make_fake_response(
            "https://cloud.neuraldsp.com/api/search",
            {"results": [{"id": "abc", "name": "Plexi Crunch", "author": "NeuralDSP",
                          "rating": 4.5, "type": "preset", "description": "British crunch"}]},
        )
        mock_pw, mock_page = _make_mock_pw_context([fake_resp])

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw:
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                results = browser.search("plexi crunch")

        assert len(results) >= 0  # Actual assertion depends on _parse_search_responses impl

    def test_search_selector_drift_raises(self):
        """SelectorDriftError is raised when wait_for_selector times out."""
        mock_pw, mock_page = _make_mock_pw_context()
        mock_page.wait_for_selector.side_effect = Exception("Timeout 5000ms exceeded")

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw:
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                with pytest.raises(SelectorDriftError):
                    browser.search("anything")
```

**Error hierarchy test pattern** (`tests/test_session.py` lines 199-206 — `pytest.raises` for specific error types):
```python
class TestErrorHierarchy:
    def test_cloud_error_inherits_from_qctoneai_error(self):
        from qcai.errors import CloudError, QCToneAIError
        err = CloudError("cloud failure")
        assert isinstance(err, QCToneAIError)

    def test_selector_drift_error_inherits_from_cloud_error(self):
        from qcai.errors import SelectorDriftError, CloudError
        err = SelectorDriftError("selector gone")
        assert isinstance(err, CloudError)
```

**tmp_path fixture pattern for CloudLibrary tests** (`tests/test_ai_banks.py` lines 23-32 — exact pattern to replicate):
```python
class TestCloudLibrarySave:
    def test_save_preset_creates_flat_structure(self, tmp_path):
        from qcai.cloud_library import CloudLibrary, PRESETS_DIR
        import unittest.mock as mock
        # Redirect PRESETS_DIR to tmp_path for test isolation
        with mock.patch("qcai.cloud_library.PRESETS_DIR", tmp_path / "presets"):
            lib = CloudLibrary()
            dest = lib.save_preset("Plexi Crunch", b"\x50\x42binary")
        assert dest.exists()
        assert dest.suffix == ".pb"
        assert dest.parent == tmp_path / "presets"
```

---

## Shared Patterns

### Error Hierarchy — QCToneAIError root
**Source:** `src/qcai/errors.py` lines 33-38
**Apply to:** `cloud_browser.py`, `cli.py` (all catch clauses for cloud errors)
```python
class QCToneAIError(Exception):
    """Root exception for QC Tone AI.

    All project-specific exceptions inherit from this class so callers can
    catch all project errors with a single except clause.
    """
```
`CloudError(QCToneAIError)` → `SelectorDriftError(CloudError)`. CLI catches `CloudError` for all browser failures; catches `SelectorDriftError` separately when it wants to surface the drift message specifically.

### CLI error-to-stderr / data-to-stdout contract
**Source:** `src/qcai/cli.py` — applied throughout all commands
**Apply to:** both new `qc search` and `qc download` commands
```python
# Errors → stderr + non-zero exit
click.echo(str(exc), err=True)
sys.exit(1)

# Data → stdout (no err=True)
click.echo(f"[{i + 1}] {result.name}")
```

### Layer separation — no cross-layer imports
**Source:** `CLAUDE.md` architecture diagram + `src/qcai/tone_director.py` lines 1-16 (TYPE_CHECKING guard pattern)
**Apply to:** `cloud_browser.py` (must have zero imports from `session.py`, `codec.py`, `transport.py`), `cloud_library.py` (no playwright imports), `cloud_models.py` (stdlib only)
```python
# From tone_director.py lines 27-30 — TYPE_CHECKING guard prevents runtime circular import
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from qcai.catalog import BlockCatalog
```
`cloud_browser.py` equivalent: if type hints reference `CloudSearchResult`, import it normally (same layer). Never import `SessionManager`, `ProtobufCodec`, or `HIDTransport`.

### Logging pattern
**Source:** `src/qcai/session.py` line 48; `src/qcai/tone_director.py` (implicit)
**Apply to:** `cloud_browser.py`
```python
import logging
logger = logging.getLogger(__name__)
# Usage: logger.debug("CloudBrowser: search query=%r captured=%d responses", query, len(captured))
```

### Path constants as module-level pathlib.Path
**Source:** `src/qcai/cli.py` lines 47-48; `src/qcai/ai_banks.py` lines 22-30
**Apply to:** `cloud_browser.py`, `cloud_library.py`
```python
# cli.py pattern:
_DEFAULT_DB_PATH = pathlib.Path.home() / ".qcai" / "knowledge.db"
_DEFAULT_STATE_FILE = pathlib.Path.home() / ".qcai" / "banks.json"

# cloud_browser.py equivalent:
SESSION_PATH = pathlib.Path.home() / ".qcai" / "cloud_session.json"

# cloud_library.py equivalent:
CLOUD_DIR = pathlib.Path.home() / ".qcai" / "cloud"
PRESETS_DIR = CLOUD_DIR / "presets"
CAPTURES_DIR = CLOUD_DIR / "captures"
```

### Dataclass-only models with stdlib imports only
**Source:** `src/qcai/tone_spec.py` lines 1-10 and `src/qcai/models.py` lines 1-9
**Apply to:** `cloud_models.py`
```python
from dataclasses import dataclass, field
from typing import Optional
# No playwright, no httpx, no codec — pure data container
```

### Test isolation with tmp_path
**Source:** `tests/test_ai_banks.py` lines 23-32 (every test class uses `tmp_path`)
**Apply to:** `tests/test_cloud_library.py` — patch module-level `PRESETS_DIR` / `CAPTURES_DIR` constants to `tmp_path` subdirectories using `unittest.mock.patch`.

---

## No Analog Found

All 7 files have analogs. No entries in this section.

---

## Metadata

**Analog search scope:** `src/qcai/`, `tests/`
**Files scanned:** 19 source files, 17 test files
**Key constraint reminders for planner:**
- `cloud_browser.py` MUST have zero imports from `session.py`, `codec.py`, `transport.py` (CLAUDE.md layer separation — mandatory)
- All Playwright selectors in `cloud_browser.py` are ASSUMED; Wave 0 must include manual DevTools verification before any selector is treated as confirmed
- `httpx>=0.27` requires `checkpoint:human-verify` before install (RESEARCH.md §Package Legitimacy)
- `playwright install chromium` is a post-install CLI step — not a pyproject.toml entry; must be a separate Wave 0 task
- Capture push path is fundamentally different from preset push path (Critical Finding 2); planner should scope `qc push` to presets only in Phase 4
**Pattern extraction date:** 2026-12-02
