"""CloudBrowser: Playwright adapter for Cortex Cloud.

CloudBrowser handles:
  - Browser open (Playwright Chromium, headless by default)
  - storage_state() session restore from ~/.qcai/cloud_session.json
  - _ensure_authenticated(): probe post-login element; re-login via
    visible browser when session expired
  - search(query, limit): XHR interception returning List[CloudSearchResult]

Resource ownership: __enter__ / __exit__ (NOT connect/close — per PATTERNS.md
analog decision; context manager is the idiomatic Playwright lifecycle).

Layer separation — NO imports from qcai.session, qcai.codec, or qcai.transport.
This module is Cloud-only; USB transport is a separate layer (CLAUDE.md).

Security:
  - cloud_session.json is written with mode 0o600 immediately after storage_state
    write (T-04-01). Parent directory is created if absent.
  - User search query is URL-encoded via urllib.parse.quote_plus before use in
    page.goto() (T-04-02).
  - CLOUD_URL and LOGIN_URL are hardcoded constants; never built from user input
    (T-04-03).

Selectors: verified in WAVE0-DEVTOOLS-FINDINGS.md (2026-12-06).
  - POST_LOGIN_SELECTOR: 'svg[title*="User menu"]' (§2 of findings)
  - Search result wait: 'main' landmark element (§5 — data-testid not captured;
    update with verified selector after Wave 1 dev run)
  - XHR filter: "cloud-api.neuraldsp.com" in response.url (§4 of findings)
"""

from __future__ import annotations

import logging
import pathlib
import urllib.parse

from playwright.sync_api import sync_playwright

from qcai.cloud_models import CloudSearchResult
from qcai.errors import CloudError, SelectorDriftError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module constants — verified from WAVE0-DEVTOOLS-FINDINGS.md (2026-12-06)
# ---------------------------------------------------------------------------

SESSION_PATH = pathlib.Path.home() / ".qcai" / "cloud_session.json"

CLOUD_URL = "https://cloud.neuraldsp.com/cloud"
LOGIN_URL = "https://cloud.neuraldsp.com/cloud/login"

# Post-login selector: SVG title contains "User menu" (e.g. "hairnone - User menu").
# Source: WAVE0-DEVTOOLS-FINDINGS.md §2
POST_LOGIN_SELECTOR = 'svg[title*="User menu"]'

# Search results page — data-testid was not captured in Wave 0 (§5).
# 'main' is a stable HTML landmark that should be present on the search page.
# Replace with a verified data-testid selector after a Wave 1 dev run.
_SEARCH_RESULT_SELECTOR = "main"

# XHR host that carries search result JSON (WAVE0-DEVTOOLS-FINDINGS.md §4)
_SEARCH_API_HOST = "cloud-api.neuraldsp.com"
_SEARCH_API_PRESET_PATH = "/search/v1/for/preset"
_SEARCH_API_CAPTURE_PATH = "/search/v1/for/neuralCapture"


class CloudBrowser:
    """Playwright context manager for Cortex Cloud automation.

    Usage::

        with CloudBrowser() as browser:
            results = browser.search("plexi crunch", limit=5)

    On first run (no session file) or when the session expires, a visible browser
    window opens for the user to log in manually. After login, the session is saved
    to SESSION_PATH with 0o600 permissions and reused on subsequent runs.
    """

    def __init__(self, headless: bool = True) -> None:
        """Initialise CloudBrowser.

        Args:
            headless: Pass False to launch Chromium in a visible window (useful
                for debugging). Default True (no GUI).
        """
        self._headless = headless
        self._pw = None
        self._browser = None
        self._ctx = None
        self._page = None

    # ------------------------------------------------------------------
    # Context-manager lifecycle
    # ------------------------------------------------------------------

    def __enter__(self) -> "CloudBrowser":
        """Start Playwright, launch Chromium, restore session if available."""
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=self._headless)
        if SESSION_PATH.exists():
            self._ctx = self._browser.new_context(
                storage_state=str(SESSION_PATH)
            )
        else:
            self._ctx = self._browser.new_context()
        self._page = self._ctx.new_page()
        logger.debug("CloudBrowser: browser started (headless=%s)", self._headless)
        return self

    def __exit__(self, *args) -> None:
        """Close browser then stop Playwright (close-before-stop per session.py convention)."""
        if self._browser is not None:
            self._browser.close()
        if self._pw is not None:
            self._pw.stop()
        logger.debug("CloudBrowser: browser closed")

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def _ensure_authenticated(self) -> None:
        """Verify post-login state; trigger interactive re-login if expired.

        Mirrors session.py alive() contract — probe first, fail fast and clean.
        When the session is valid: returns immediately.
        When the session is expired or absent: launches a visible browser for the
        user to log in, saves storage_state to SESSION_PATH with 0o600 permissions,
        then reinitialises the headless context from the refreshed file.

        Raises:
            SelectorDriftError: If the post-login element is not found within
                120 seconds during interactive re-login (D-11).
        """
        self._page.goto(CLOUD_URL)
        try:
            self._page.wait_for_selector(POST_LOGIN_SELECTOR, timeout=3000)
            logger.debug("CloudBrowser: session valid")
            return
        except Exception:
            pass  # Session expired — fall through to re-login

        logger.info("CloudBrowser: session expired — opening visible browser for login")
        self._browser.close()
        browser_visible = self._pw.chromium.launch(headless=False)
        ctx = browser_visible.new_context()
        page = ctx.new_page()
        page.goto(LOGIN_URL)
        try:
            page.wait_for_selector(POST_LOGIN_SELECTOR, timeout=120_000)
        except Exception as exc:
            raise SelectorDriftError(
                f"Post-login selector '{POST_LOGIN_SELECTOR}' not found after 120 seconds. "
                "Login may not have completed or the Neural DSP frontend has changed. "
                "Update POST_LOGIN_SELECTOR in cloud_browser.py."
            ) from exc

        # Save session — parent dir may not exist on first run
        SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
        ctx.storage_state(path=str(SESSION_PATH))
        SESSION_PATH.chmod(0o600)  # T-04-01: restrict to owner only

        browser_visible.close()
        logger.info("CloudBrowser: session saved to %s (0o600)", SESSION_PATH)

        # Reinitialise headless context from the freshly written session file
        self._browser = self._pw.chromium.launch(headless=True)
        self._ctx = self._browser.new_context(storage_state=str(SESSION_PATH))
        self._page = self._ctx.new_page()

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(self, query: str, limit: int = 5) -> list[CloudSearchResult]:
        """Search Cortex Cloud for presets and captures by keyword.

        Uses Playwright XHR interception (page.on("response")) to capture the
        JSON responses from cloud-api.neuraldsp.com without DOM scraping.

        Args:
            query: Search term (e.g. "plexi crunch"). Will be URL-encoded.
            limit: Maximum results to return (default 5).

        Returns:
            List of CloudSearchResult objects, up to `limit` items.

        Raises:
            SelectorDriftError: If the page-settled selector times out (T-04-04).
                This signals that cloud_browser.py may need a selector update.
        """
        self._ensure_authenticated()
        captured: list[dict] = []

        def _handle_response(response):
            ct = response.headers.get("content-type", "")
            if (
                "json" in ct
                and response.status == 200
                and _SEARCH_API_HOST in response.url
            ):
                try:
                    captured.append({"url": response.url, "body": response.json()})
                except Exception:
                    # Swallow parse failures — never kill the handler (T-04-06)
                    pass

        self._page.on("response", _handle_response)

        # T-04-02: URL-encode the user query before interpolating into page.goto
        encoded = urllib.parse.quote_plus(query)
        self._page.goto(f"{CLOUD_URL}/search?q={encoded}")
        logger.debug("CloudBrowser: navigated to search page, query=%r", query)

        # Wait for the page to show results (T-04-04: timeout → SelectorDriftError)
        try:
            self._page.wait_for_selector(_SEARCH_RESULT_SELECTOR, timeout=5000)
        except Exception as exc:
            raise SelectorDriftError(
                f"Search result selector '{_SEARCH_RESULT_SELECTOR}' not found — "
                "Neural DSP may have redeployed the frontend. Update cloud_browser.py."
            ) from exc

        self._page.wait_for_load_state("networkidle")
        self._page.remove_listener("response", _handle_response)
        logger.debug(
            "CloudBrowser: captured %d XHR responses", len(captured)
        )
        return self._parse_search_responses(captured, limit)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _parse_search_responses(
        self, responses: list[dict], limit: int
    ) -> list[CloudSearchResult]:
        """Parse captured XHR responses into CloudSearchResult objects.

        Filters responses to the verified search API endpoints and maps
        field names per WAVE0-DEVTOOLS-FINDINGS.md §4:
          productId → id, authorUsername → author, stars/downloads preserved.

        Args:
            responses: List of dicts with keys "url" and "body".
            limit: Maximum results to return.

        Returns:
            List of CloudSearchResult, truncated to `limit`.
        """
        results: list[CloudSearchResult] = []

        for entry in responses:
            url = entry.get("url", "")
            body = entry.get("body", {})

            # Only process known search result endpoints (WAVE0 §4 and §8)
            if _SEARCH_API_HOST not in url:
                continue
            if (
                _SEARCH_API_PRESET_PATH not in url
                and _SEARCH_API_CAPTURE_PATH not in url
            ):
                continue

            data = body.get("data", [])
            if not isinstance(data, list):
                continue

            for item in data:
                if len(results) >= limit:
                    break

                # Map API field names to CloudSearchResult (WAVE0 §4)
                # productId → id; authorUsername → author; type → item_type
                raw_type = item.get("type", "preset")
                # Neural Capture type is "neural_capture" per WAVE0 §8
                item_type = raw_type if raw_type in ("preset", "neural_capture") else "preset"

                result = CloudSearchResult(
                    id=item.get("productId", ""),
                    name=item.get("name", ""),
                    author=item.get("authorUsername", ""),
                    item_type=item_type,
                    stars=int(item.get("stars", 0)),
                    downloads=int(item.get("downloads", 0)),
                    description=item.get("description", ""),
                    block_count=None,  # Absent from search results (WAVE0 §4)
                )
                results.append(result)

        return results[:limit]
