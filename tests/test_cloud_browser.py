"""Tests for CloudBrowser.

All tests mock sync_playwright — NEVER open a real browser or network connection.
Live-site tests are manual-only (require login + cloud.neuraldsp.com access).

Mock strategy: patch `cloud_browser.sync_playwright` with a MagicMock;
inject fake response objects via page.on("response", handler) call capture.
"""
from __future__ import annotations

import json
import pathlib
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch, ANY

import pytest

from qcai.cloud_browser import CloudBrowser, SESSION_PATH, CLOUD_URL, LOGIN_URL, POST_LOGIN_SELECTOR
from qcai.cloud_models import CloudSearchResult
from qcai.errors import CloudError, SelectorDriftError

# ---------------------------------------------------------------------------
# Fixture path
# ---------------------------------------------------------------------------

_FIXTURE_PATH = pathlib.Path(__file__).parent / "fixtures" / "cloud_search_response.json"


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _make_fake_response(url: str, json_body: dict, status: int = 200) -> SimpleNamespace:
    """Build a fake Playwright response object for XHR interception tests."""
    return SimpleNamespace(
        url=url,
        status=status,
        headers={"content-type": "application/json"},
        json=lambda: json_body,
    )


def _make_mock_pw_context(fake_responses: list = None):
    """Return (mock_pw, mock_page) with sync_playwright internals wired.

    mock_pw.chromium.launch() → mock_browser → mock_ctx → mock_page

    If fake_responses is provided, page.on("response", handler) will
    immediately invoke handler for each fake response (simulating XHR capture).
    page.wait_for_selector is set to return MagicMock() (simulates authenticated
    or search-result-ready state).
    """
    mock_page = MagicMock()
    mock_ctx = MagicMock()
    mock_browser = MagicMock()
    mock_pw = MagicMock()

    mock_pw.chromium.launch.return_value = mock_browser
    mock_browser.new_context.return_value = mock_ctx
    mock_ctx.new_page.return_value = mock_page

    # Simulate page.on("response", handler) — invoke handler immediately
    if fake_responses:
        def fake_on(event, handler):
            if event == "response":
                for resp in fake_responses:
                    handler(resp)
        mock_page.on.side_effect = fake_on

    # Suppress wait_for_selector (simulate authenticated and results-ready state)
    mock_page.wait_for_selector.return_value = MagicMock()

    return mock_pw, mock_page


# ---------------------------------------------------------------------------
# Task 1: CloudBrowser lifecycle and authentication
# ---------------------------------------------------------------------------

class TestCloudBrowserLifecycle:
    """Test 1-5 from Plan 04-02 Task 1 behaviors."""

    def test_cloudbrowser_enter_restores_session(self, tmp_path):
        """When SESSION_PATH exists, new_context is called with storage_state arg."""
        session_path = tmp_path / "cloud_session.json"
        session_path.write_text("{}")  # Create a fake session file

        mock_pw, mock_page = _make_mock_pw_context()

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                pass

        mock_browser = mock_pw.chromium.launch.return_value
        mock_browser.new_context.assert_called_once_with(
            storage_state=str(session_path)
        )

    def test_cloudbrowser_enter_no_session_file(self, tmp_path):
        """When SESSION_PATH does NOT exist, new_context is called without storage_state."""
        session_path = tmp_path / "cloud_session.json"
        # Do NOT create the file

        mock_pw, mock_page = _make_mock_pw_context()

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                pass

        mock_browser = mock_pw.chromium.launch.return_value
        # Called with no keyword args (no storage_state)
        mock_browser.new_context.assert_called_once_with()

    def test_cloudbrowser_exit_closes_browser(self, tmp_path):
        """__exit__ calls browser.close() before pw.stop()."""
        session_path = tmp_path / "cloud_session.json"
        mock_pw, mock_page = _make_mock_pw_context()
        call_order = []

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw

            mock_browser = mock_pw.chromium.launch.return_value
            mock_browser.close.side_effect = lambda: call_order.append("close")
            mock_pw.stop.side_effect = lambda: call_order.append("stop")

            with CloudBrowser() as browser:
                pass  # __exit__ fires here

        assert call_order == ["close", "stop"], (
            "browser.close() must be called before pw.stop()"
        )

    def test_ensure_authenticated_passes_when_profile_element_present(self, tmp_path):
        """When wait_for_selector succeeds, _ensure_authenticated returns without re-login."""
        session_path = tmp_path / "cloud_session.json"
        mock_pw, mock_page = _make_mock_pw_context()
        # wait_for_selector already returns MagicMock (default) = authenticated

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                browser._ensure_authenticated()

        # Only one launch call: the one in __enter__ (headless=True)
        assert mock_pw.chromium.launch.call_count == 1
        assert mock_pw.chromium.launch.call_args_list[0].kwargs.get("headless", True) is True

    def test_ensure_authenticated_triggers_relogin_on_timeout(self, tmp_path):
        """When session probe times out, a visible browser is launched for re-login."""
        session_path = tmp_path / "cloud_session.json"

        mock_page_headless = MagicMock()
        mock_ctx_headless = MagicMock()
        mock_browser_headless = MagicMock()

        mock_page_visible = MagicMock()
        mock_ctx_visible = MagicMock()
        mock_browser_visible = MagicMock()

        mock_browser_headless_new = MagicMock()
        mock_ctx_headless_new = MagicMock()
        mock_page_headless_new = MagicMock()

        mock_pw = MagicMock()
        mock_pw.chromium.launch.side_effect = [
            mock_browser_headless,       # __enter__: headless=True
            mock_browser_visible,        # re-login: headless=False
            mock_browser_headless_new,   # reinit: headless=True
        ]

        mock_browser_headless.new_context.return_value = mock_ctx_headless
        mock_ctx_headless.new_page.return_value = mock_page_headless

        # Probe fails — session expired
        mock_page_headless.wait_for_selector.side_effect = Exception("Timeout 3000ms")

        # Visible browser login succeeds
        mock_browser_visible.new_context.return_value = mock_ctx_visible
        mock_ctx_visible.new_page.return_value = mock_page_visible
        mock_page_visible.wait_for_selector.return_value = MagicMock()

        # storage_state creates a real file so chmod works
        def fake_storage_state(path):
            pathlib.Path(path).write_text("{}")

        mock_ctx_visible.storage_state.side_effect = fake_storage_state

        # Reinit context
        mock_browser_headless_new.new_context.return_value = mock_ctx_headless_new
        mock_ctx_headless_new.new_page.return_value = mock_page_headless_new

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                browser._ensure_authenticated()

        # Visible browser was launched with headless=False
        assert mock_pw.chromium.launch.call_count == 3
        assert mock_pw.chromium.launch.call_args_list[1].kwargs.get("headless") is False

        # storage_state was saved and wait was 120000ms
        mock_ctx_visible.storage_state.assert_called_once()
        mock_page_visible.wait_for_selector.assert_called_once_with(
            POST_LOGIN_SELECTOR, timeout=120_000
        )

    def test_session_file_is_0o600(self, tmp_path):
        """After re-login, SESSION_PATH file has mode 0o600."""
        session_path = tmp_path / "cloud_session.json"

        mock_page_headless = MagicMock()
        mock_ctx_headless = MagicMock()
        mock_browser_headless = MagicMock()

        mock_page_visible = MagicMock()
        mock_ctx_visible = MagicMock()
        mock_browser_visible = MagicMock()

        mock_browser_headless_new = MagicMock()
        mock_ctx_headless_new = MagicMock()
        mock_page_headless_new = MagicMock()

        mock_pw = MagicMock()
        mock_pw.chromium.launch.side_effect = [
            mock_browser_headless,
            mock_browser_visible,
            mock_browser_headless_new,
        ]

        mock_browser_headless.new_context.return_value = mock_ctx_headless
        mock_ctx_headless.new_page.return_value = mock_page_headless
        mock_page_headless.wait_for_selector.side_effect = Exception("Timeout 3000ms")

        mock_browser_visible.new_context.return_value = mock_ctx_visible
        mock_ctx_visible.new_page.return_value = mock_page_visible
        mock_page_visible.wait_for_selector.return_value = MagicMock()

        def fake_storage_state(path):
            pathlib.Path(path).write_text("{}")

        mock_ctx_visible.storage_state.side_effect = fake_storage_state

        mock_browser_headless_new.new_context.return_value = mock_ctx_headless_new
        mock_ctx_headless_new.new_page.return_value = mock_page_headless_new

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", session_path):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                browser._ensure_authenticated()

        assert session_path.exists(), "Session file must be created"
        assert session_path.stat().st_mode & 0o777 == 0o600, (
            "Session file must have mode 0o600 (owner-read-write only)"
        )


# ---------------------------------------------------------------------------
# Task 2: CloudBrowser.search() with XHR interception
# ---------------------------------------------------------------------------

class TestCloudBrowserSearch:
    """Test 1-6 from Plan 04-02 Task 2 behaviors."""

    def test_search_returns_results(self, tmp_path):
        """CloudBrowser.search() returns a non-empty list of CloudSearchResult."""
        fixture = json.loads(_FIXTURE_PATH.read_text())
        fake_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/search/v1/for/preset?query=plexi",
            fixture,
        )
        mock_pw, mock_page = _make_mock_pw_context([fake_resp])

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                results = browser.search("plexi")

        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(r, CloudSearchResult) for r in results)

    def test_search_result_metadata(self, tmp_path):
        """Each CloudSearchResult has non-empty id, name, author, item_type, and int stars."""
        fixture = json.loads(_FIXTURE_PATH.read_text())
        fake_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/search/v1/for/preset?query=plexi",
            fixture,
        )
        mock_pw, mock_page = _make_mock_pw_context([fake_resp])

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                results = browser.search("plexi")

        assert results, "Expected at least one result from fixture"
        for r in results:
            assert r.id, f"id must be non-empty, got {r.id!r}"
            assert r.name, f"name must be non-empty, got {r.name!r}"
            assert r.author, f"author must be non-empty, got {r.author!r}"
            assert r.item_type in ("preset", "neural_capture"), (
                f"item_type must be 'preset' or 'neural_capture', got {r.item_type!r}"
            )
            assert isinstance(r.stars, int), (
                f"stars must be int (no float rating field in API), got {type(r.stars)}"
            )

    def test_search_selector_drift(self, tmp_path):
        """SelectorDriftError is raised when expect_response times out in search()."""
        mock_pw, mock_page = _make_mock_pw_context()

        # Make expect_response's context manager raise a timeout on .value access
        mock_resp_ctx = MagicMock()
        mock_resp_ctx.__enter__ = MagicMock(return_value=mock_resp_ctx)
        mock_resp_ctx.__exit__ = MagicMock(return_value=False)
        type(mock_resp_ctx).value = property(
            lambda self: (_ for _ in ()).throw(Exception("Timeout 10000ms exceeded"))
        )
        mock_page.expect_response.return_value = mock_resp_ctx

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                with pytest.raises(SelectorDriftError) as exc_info:
                    browser.search("anything")

        assert "10 s" in str(exc_info.value)

    def test_search_url_encodes_query(self, tmp_path):
        """CloudBrowser.search() percent-encodes the query before passing to page.goto (T-04-02)."""
        mock_pw, mock_page = _make_mock_pw_context()

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                browser.search("hello world & more")

        # The search goto call is after _ensure_authenticated's goto
        goto_calls = mock_page.goto.call_args_list
        # _ensure_authenticated navigates to CLOUD_URL first, then search navigates
        # to /cloud/discover/preset?query={encoded} (verified 2026-12-08)
        discover_urls = [c[0][0] for c in goto_calls if "discover" in c[0][0]]
        assert discover_urls, "Expected at least one goto call for the discover/search URL"
        assert "hello+world+%26+more" in discover_urls[0], (
            f"Expected URL-encoded query in {discover_urls[0]!r}"
        )

    def test_search_limit_respected(self, tmp_path):
        """When fixture has 10 results and limit=5, returned list length is exactly 5."""
        # Build a fixture body with 10 items
        base_item = {
            "productId": "id-X",
            "name": "Preset X",
            "authorUsername": "user",
            "stars": 0,
            "downloads": 0,
            "type": "preset",
            "description": "",
        }
        items = [
            {**base_item, "productId": f"id-{i}", "name": f"Preset {i}"}
            for i in range(10)
        ]
        body = {"data": items, "type": "preset", "numberOfResults": 10}
        fake_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/search/v1/for/preset?query=test",
            body,
        )
        mock_pw, mock_page = _make_mock_pw_context([fake_resp])

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                results = browser.search("test", limit=5)

        assert len(results) == 5, f"Expected 5, got {len(results)}"

    def test_search_calls_ensure_authenticated(self, tmp_path):
        """CloudBrowser.search() calls _ensure_authenticated() before navigating."""
        mock_pw, mock_page = _make_mock_pw_context()

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw
            with CloudBrowser() as browser:
                with patch.object(browser, "_ensure_authenticated") as mock_ensure:
                    browser.search("test query")

        mock_ensure.assert_called_once()


# ---------------------------------------------------------------------------
# Task 2: CloudBrowser.download() — preset binary + capture metadata
# ---------------------------------------------------------------------------

class TestCloudBrowserDownload:
    """6 download tests from Plan 04-03 Task 2 behaviors."""

    def _make_mock_pw_for_download(self, detail_responses=None):
        """Build mock_pw/mock_page wired for download() tests.

        detail_responses: list of fake XHR responses to inject when page.on("response")
        is registered (simulating the detail-page XHR interception).
        """
        mock_page = MagicMock()
        mock_ctx = MagicMock()
        mock_browser = MagicMock()
        mock_pw = MagicMock()

        mock_pw.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_ctx
        mock_ctx.new_page.return_value = mock_page

        if detail_responses:
            def fake_on(event, handler):
                if event == "response":
                    for resp in detail_responses:
                        handler(resp)
            mock_page.on.side_effect = fake_on

        mock_page.wait_for_selector.return_value = MagicMock()
        # storage_state returns cookies
        mock_ctx.storage_state.return_value = {
            "cookies": [{"name": "sessionToken", "value": "tok123"}]
        }
        return mock_pw, mock_page, mock_ctx

    def test_download_preset_returns_bytes(self, tmp_path):
        """download(preset_result) with mocked XHR + mocked httpx returns (bytes, 'preset')."""
        binary_url = "https://cdn.neuraldsp.com/presets/abc.pb"
        # Fake XHR response from the detail page containing the binary URL
        fake_detail_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/preset/abc",
            {"downloadUrl": binary_url, "id": "abc"},
        )
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download([fake_detail_resp])

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="abc", name="Plexi", author="user", item_type="preset"
        )

        fake_bytes = b"\x50\x42binary_data"
        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"), \
             patch("qcai.cloud_browser.httpx") as mock_httpx:
            mock_sync_pw.return_value.start.return_value = mock_pw
            mock_httpx.get.return_value.status_code = 200
            mock_httpx.get.return_value.content = fake_bytes

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                payload, item_type = browser.download(result)

        assert item_type == "preset"
        assert payload == fake_bytes

    def test_download_preset_uses_auth_cookies(self, tmp_path):
        """httpx GET is called with cookies= derived from storage_state().cookies."""
        binary_url = "https://cdn.neuraldsp.com/presets/abc.pb"
        fake_detail_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/preset/abc",
            {"downloadUrl": binary_url, "id": "abc"},
        )
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download([fake_detail_resp])

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="abc", name="Plexi", author="user", item_type="preset"
        )

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"), \
             patch("qcai.cloud_browser.httpx") as mock_httpx:
            mock_sync_pw.return_value.start.return_value = mock_pw
            mock_httpx.get.return_value.status_code = 200
            mock_httpx.get.return_value.content = b"bytes"

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                browser.download(result)

        # cookies= kwarg must be non-empty
        call_kwargs = mock_httpx.get.call_args[1]
        assert "cookies" in call_kwargs, "httpx.get must be called with cookies= kwarg"
        assert call_kwargs["cookies"], "cookies= must be non-empty (auth required)"

    def test_download_capture_returns_metadata(self, tmp_path):
        """download(capture_result) returns (dict, 'capture') with id/name/author/hash; no httpx call."""
        capture_hash = "07c6ef5ca8babde0747414da6bed66490abe412ed25962bdbd34e20cce3c224d"
        fake_detail_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/neural-capture/xyz",
            {"hash": capture_hash, "id": "xyz", "name": "My Cap", "authorUsername": "user"},
        )
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download([fake_detail_resp])

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="xyz", name="My Cap", author="user", item_type="neural_capture"
        )

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"), \
             patch("qcai.cloud_browser.httpx") as mock_httpx:
            mock_sync_pw.return_value.start.return_value = mock_pw

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                payload, item_type = browser.download(result)

        assert item_type == "capture"
        assert isinstance(payload, dict)
        assert payload["id"] == "xyz"
        assert payload["name"] == "My Cap"
        assert len(payload["hash"]) == 64
        # No httpx call for captures
        mock_httpx.get.assert_not_called()

    def test_download_selector_drift_raises(self, tmp_path):
        """When expect_response times out on the detail page, raises SelectorDriftError."""
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download()
        # Make expect_response timeout by raising on .value access
        mock_resp_ctx = MagicMock()
        mock_resp_ctx.__enter__ = MagicMock(return_value=mock_resp_ctx)
        mock_resp_ctx.__exit__ = MagicMock(return_value=False)
        type(mock_resp_ctx).value = property(
            lambda self: (_ for _ in ()).throw(Exception("Timeout 10000ms exceeded"))
        )
        mock_page.expect_response.return_value = mock_resp_ctx

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="abc", name="Plexi", author="user", item_type="preset"
        )

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                with pytest.raises(SelectorDriftError):
                    browser.download(result)

    def test_download_missing_binary_url_raises_cloud_error(self, tmp_path):
        """When detail XHR completes but no binary URL found, raises CloudError (D-11)."""
        # Fake detail response with NO downloadUrl field
        fake_detail_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/preset/abc",
            {"id": "abc", "name": "Plexi"},  # No downloadUrl
        )
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download([fake_detail_resp])

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="abc", name="Plexi", author="user", item_type="preset"
        )

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"):
            mock_sync_pw.return_value.start.return_value = mock_pw

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                with pytest.raises(CloudError, match="No binary URL found"):
                    browser.download(result)

    def test_download_malformed_binary_raises_cloud_error(self, tmp_path):
        """When httpx returns non-200 status, raises CloudError with status code in message."""
        binary_url = "https://cdn.neuraldsp.com/presets/abc.pb"
        fake_detail_resp = _make_fake_response(
            "https://cloud-api.neuraldsp.com/preset/abc",
            {"downloadUrl": binary_url, "id": "abc"},
        )
        mock_pw, mock_page, mock_ctx = self._make_mock_pw_for_download([fake_detail_resp])

        from qcai.cloud_models import CloudSearchResult
        result = CloudSearchResult(
            id="abc", name="Plexi", author="user", item_type="preset"
        )

        with patch("qcai.cloud_browser.sync_playwright") as mock_sync_pw, \
             patch("qcai.cloud_browser.SESSION_PATH", tmp_path / "session.json"), \
             patch("qcai.cloud_browser.httpx") as mock_httpx:
            mock_sync_pw.return_value.start.return_value = mock_pw
            mock_httpx.get.return_value.status_code = 403
            mock_httpx.get.return_value.content = b""

            with CloudBrowser() as browser:
                browser._ensure_authenticated = MagicMock()
                with pytest.raises(CloudError, match="403"):
                    browser.download(result)


# ---------------------------------------------------------------------------
# Task 3: qc download CLI integration test
# ---------------------------------------------------------------------------

def test_download_cli_flow(tmp_path):
    """qc download 1 uses last_search.json, calls CloudBrowser.download, prints Saved: path."""
    import json
    from click.testing import CliRunner
    from qcai.cli import main

    # Pre-populate last search file
    last_search = {
        "query": "plexi",
        "results": [
            {
                "index": 1,
                "id": "abc123",
                "name": "Plexi Crunch",
                "author": "user",
                "item_type": "preset",
                "stars": 5,
                "description": "British crunch",
            }
        ],
    }
    last_search_file = tmp_path / "last_search.json"
    last_search_file.write_text(json.dumps(last_search), encoding="utf-8")

    # Fake saved preset path
    fake_dest = tmp_path / "presets" / "Plexi Crunch.pb"
    fake_dest.parent.mkdir(parents=True)
    fake_dest.write_bytes(b"fake")

    runner = CliRunner()

    with patch("qcai.cli._LAST_SEARCH_FILE", last_search_file), \
         patch("qcai.cli.CloudBrowser") as mock_browser_cls, \
         patch("qcai.cli.CloudLibrary") as mock_lib_cls:
        # Wire CloudBrowser.download to return fake bytes
        mock_browser_instance = MagicMock()
        mock_browser_cls.return_value.__enter__ = MagicMock(return_value=mock_browser_instance)
        mock_browser_cls.return_value.__exit__ = MagicMock(return_value=False)
        mock_browser_instance.download.return_value = (b"\x50\x42binary", "preset")

        # Wire CloudLibrary.save_preset to return fake_dest
        mock_lib_instance = MagicMock()
        mock_lib_cls.return_value = mock_lib_instance
        mock_lib_instance.save_preset.return_value = fake_dest

        result = runner.invoke(main, ["download", "1"])

    assert result.exit_code == 0, f"Expected exit 0, got {result.exit_code}: {result.output}"
    assert "Saved:" in result.output, f"Expected 'Saved:' in output: {result.output!r}"
    assert "Push with: qc push" in result.output, (
        f"Expected push hint in output: {result.output!r}"
    )
