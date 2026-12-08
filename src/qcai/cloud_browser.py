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

import httpx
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

# Discover pages — navigating with ?query={term} triggers the search XHR automatically.
# Verified 2026-12-08: /cloud/discover is the actual search route (not /cloud/search).
# The page redirects to /cloud/discover/preset (strips query param from URL bar)
# but fires cloud-api.neuraldsp.com/search/v1/for/preset?query={term}&... first.
_DISCOVER_PRESET_URL = "https://cloud.neuraldsp.com/cloud/discover/preset"
_DISCOVER_CAPTURE_URL = "https://cloud.neuraldsp.com/cloud/discover/neuralCapture"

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

        encoded = urllib.parse.quote_plus(query)
        # Navigate to the Discover page with the query as a URL param.
        # Verified 2026-12-08: /cloud/discover/preset?query={term} triggers the
        # search XHR before the default empty-query XHR fires on page load.
        search_url = f"{_DISCOVER_PRESET_URL}?query={encoded}"

        # Register handler before expect_response so we capture every matching
        # response (preset + capture XHRs), not just the first one.
        self._page.on("response", _handle_response)
        try:
            # Match specifically on path AND encoded query to avoid triggering
            # on the subsequent empty-query XHR that fires after page load.
            with self._page.expect_response(
                lambda r: r.status == 200
                    and _SEARCH_API_PRESET_PATH in r.url
                    and f"query={encoded}" in r.url,
                timeout=10_000,
            ) as _resp_info:
                self._page.goto(search_url)
                logger.debug("CloudBrowser: navigated to discover page, query=%r", query)
            _resp_info.value  # blocks here until the search XHR arrives
        except Exception as exc:
            self._page.remove_listener("response", _handle_response)
            raise SelectorDriftError(
                f"No search API response for query {query!r} within 10 s. "
                "Check your session or update cloud_browser.py."
            ) from exc

        self._page.remove_listener("response", _handle_response)
        logger.debug("CloudBrowser: captured %d XHR responses", len(captured))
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

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------

    def download(self, result: CloudSearchResult) -> tuple[None | dict, str]:
        """Queue a cloud preset for WiFi sync, or fetch capture metadata.

        Cortex Cloud does not expose a binary download URL for presets. The
        only supported flow is: click Download on the web → the item is queued
        in the cloud account → the QC device syncs it via WiFi automatically.

        For presets: navigates to the detail page, clicks the Download button
        (POST to api/v1/user/downloaded_products/{id}), and returns
        (None, "preset_queued") to signal that WiFi sync was triggered.

        For captures: navigates to the capture detail page, intercepts the XHR
        response that contains the 64-char content hash. Returns metadata only —
        capture binaries must be synced to the device via WiFi (Critical Finding 2).

        Args:
            result: A CloudSearchResult from a previous search() call.

        Returns:
            Tuple of (payload, item_type) where:
              - For presets: payload is None, item_type is "preset_queued"
              - For captures: payload is a dict with id/name/author/hash, item_type is "capture"

        Raises:
            SelectorDriftError: If the detail page selector times out (D-11).
            CloudError: If the item_type is unknown or the Download button is not found.
        """
        self._ensure_authenticated()

        item_type = result.item_type

        if item_type == "preset":
            return self._download_preset(result)
        elif item_type == "neural_capture":
            return self._download_capture(result)
        else:
            raise CloudError(f"Unknown item type: {item_type!r}")

    def _download_preset(
        self, result: CloudSearchResult
    ) -> tuple[None, str]:
        """Queue a preset for cloud WiFi sync by clicking Download on the detail page.

        Cortex Cloud has no binary download URL (Critical Finding 3, verified
        2026-12-08): clicking Download POSTs to api/v1/user/downloaded_products/{id}
        which queues the preset in the cloud account; the QC device syncs it via WiFi.

        Returns (None, "preset_queued") — no local file is saved.
        """
        _DETAIL_URL = f"https://cloud.neuraldsp.com/cloud/discover/preset/view/{result.id}"
        _PRODUCTS_API = f"/api/v1/products/{result.id}"

        # Navigate to the correct detail page; wait for product metadata XHR.
        try:
            with self._page.expect_response(
                lambda r: _PRODUCTS_API in r.url and r.status == 200,
                timeout=10_000,
            ) as _resp:
                self._page.goto(_DETAIL_URL)
                logger.debug("CloudBrowser: navigating to preset detail page, id=%r", result.id)
            _resp.value
        except Exception as exc:
            raise SelectorDriftError(
                f"No product-detail API response for preset {result.id!r} within 10 s. "
                "Update cloud_browser.py."
            ) from exc

        # Wait for React to finish rendering the Download/Downloaded button.
        self._page.wait_for_load_state("networkidle")

        # Click the Download button — fires POST to downloaded_products/{id}.
        # If already queued, the button reads "Downloaded" (past tense) — treat as success.
        # exact=True required: Playwright substring-matches by default, so "Download"
        # matches "Downloaded". We need to distinguish the two states.
        btn_download = self._page.get_by_role("button", name="Download", exact=True)
        btn_downloaded = self._page.get_by_role("button", name="Downloaded", exact=True)

        if btn_downloaded.count() > 0:
            # Already in cloud download queue — no POST needed.
            logger.debug("CloudBrowser: preset %r already queued for cloud WiFi sync", result.name)
            return None, "preset_queued"

        if btn_download.count() == 0:
            raise CloudError(
                f"Download button not found on detail page for preset {result.id!r}. "
                "cloud_browser.py may need a selector update (D-11)."
            )

        try:
            with self._page.expect_response(
                lambda r: "downloaded_products" in r.url,
                timeout=10_000,
            ) as _post_resp:
                btn_download.click()
                logger.debug("CloudBrowser: clicked Download for preset %r", result.name)
            _post_resp.value  # raises TimeoutError if POST never fires
        except Exception as exc:
            raise SelectorDriftError(
                f"Download POST did not fire for preset {result.id!r} within 10 s. "
                "Update cloud_browser.py."
            ) from exc

        logger.debug("CloudBrowser: preset %r queued for cloud WiFi sync", result.name)
        return None, "preset_queued"

    def _download_capture(
        self, result: CloudSearchResult
    ) -> tuple[dict, str]:
        """Download capture metadata (64-char hash) via XHR interception.

        Captures require WiFi sync to the device; binary download is not
        supported (Research Critical Finding 2). This method saves the metadata
        only: id, name, author, and the 64-char content hash.
        """
        capture_hash: str | None = None

        def _capture_hash_handler(response):
            nonlocal capture_hash
            ct = response.headers.get("content-type", "")
            if (
                "json" in ct
                and response.status == 200
                and _SEARCH_API_HOST in response.url
            ):
                try:
                    data = response.json()
                    # Look for the 64-char hex hash in the XHR response
                    h = data.get("hash")
                    if h and isinstance(h, str) and len(h) == 64:
                        capture_hash = h
                except Exception:
                    pass

        self._page.on("response", _capture_hash_handler)

        # Navigate to capture detail page; same SPA race fix as search().
        try:
            with self._page.expect_response(
                lambda r: _SEARCH_API_HOST in r.url and r.status == 200,
                timeout=10_000,
            ) as _resp:
                self._page.goto(f"{CLOUD_URL}/neural-capture/{result.id}")
                logger.debug("CloudBrowser: navigating to capture detail page, id=%r", result.id)
            _resp.value
        except Exception as exc:
            self._page.remove_listener("response", _capture_hash_handler)
            raise SelectorDriftError(
                f"No detail-page API response for capture {result.id!r} within 10 s. "
                "Update cloud_browser.py."
            ) from exc

        self._page.remove_listener("response", _capture_hash_handler)

        if not capture_hash:
            raise CloudError(
                f"No content hash found for capture {result.id!r} — "
                "capture may not be downloadable via this path."
            )

        metadata = {
            "id": result.id,
            "name": result.name,
            "author": result.author,
            "hash": capture_hash,
        }
        logger.debug(
            "CloudBrowser: captured hash for %r: %s", result.name, capture_hash[:8]
        )
        return metadata, "capture"
