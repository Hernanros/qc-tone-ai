# Wave 0 DevTools Findings — cloud.neuraldsp.com

Captured: 2026-12-06
Browser: Chrome (user session)

## 1. Login URL

https://cloud.neuraldsp.com/cloud/login

## 2. Post-login selector

data-testid: none found on parent element
aria-label: none found
SVG title pattern: `{username} - User menu` (e.g. "hairnone - User menu")
Playwright selector: `svg[title*="User menu"]` or `page.get_by_role("img", name=re.compile("User menu"))`

## 3. Search URL + input selector

Page navigation URL: `https://cloud.neuraldsp.com/cloud/search?q={encoded}` (assumed — matches RESEARCH.md pattern)
API query parameter: `query=` (NOT `q=` — verified from live request)
Input data-testid: not captured — verify during Wave 1 Playwright dev run

## 4. Search XHR response

Endpoint: `https://cloud-api.neuraldsp.com/search/v1/for/preset`
Method: GET
Query parameters: `page=0&query={term}&sort=relevance&sortDir=descending&size=18`
Full example: `https://cloud-api.neuraldsp.com/search/v1/for/preset?page=0&query=plexi&sort=relevance&sortDir=descending&size=18`

XHR interception filter: `"cloud-api.neuraldsp.com" in response.url`

JSON top-level keys: `requestId`, `type`, `numberOfResults`, `data`, `numberOfPages`, `page`, `sort`, `size`

Sample result object (verified field names):
```json
{
  "productId": "a1e5d143-bcab-4b1c-8b96-3962e39937f0",
  "name": "Plexi",
  "authorUsername": "dferrer",
  "authorImageUri": "https://cdn.neuraldsp.com/profile-images/...",
  "stars": 0,
  "likes": 0,
  "downloads": 10,
  "type": "preset",
  "description": "",
  "tags": [],
  "creatorVersion": "3.0.0",
  "downloadState": "not_downloaded",
  "metadata": {"instrumentType": "guitar"}
}
```

**CRITICAL — field name corrections vs. plan assumptions:**
- `productId` (not `id`) — use as the `qc download` argument
- `authorUsername` (not `author`) — map to CloudSearchResult.author
- NO `rating` field — API has `stars: int` and `downloads: int` instead
- `block_count` absent from search results — confirmed ASSUMED/absent

Sample saved to: tests/fixtures/cloud_search_response.json (2 representative results)

## 5. Result item selector

data-testid: not captured — verify during Wave 1 Playwright dev run
Fallback strategy: `page.on("response")` XHR interception does not need this selector
for search results (we capture the API response directly, not DOM scraping)

## 6. Preset detail XHR

Detail URL pattern: not captured — verify during Wave 1
Binary location: CDN URL expected (imageUri pattern is `cdn.neuraldsp.com/product-images/...`
  suggesting binary assets also on cdn.neuraldsp.com)
Content-type: not captured — verify during Wave 1
Sample binary: not captured (no free preset binary available via unauthenticated path)
Strategy: intercept `cloud-api.neuraldsp.com` responses on preset detail navigation

## 7. Download button

data-testid: not captured — verify during Wave 1
Note: code uses XHR interception, NOT click automation (per Research Critical Finding 1)

## 8. Captures

Endpoint: `https://cloud-api.neuraldsp.com/search/v1/for/neuralCapture?query={term}&...`
  — same host/path prefix; type segment is `neuralCapture` (not `capture`)
Same endpoint base as presets: YES
Top-level response `type`: `"neuralCapture"`
Per-item `type` field: `"neural_capture"` (underscore, not camelCase)
Content hash field: `hash` — 64-char hex string present on EVERY capture item (confirmed)
  Example: `"hash": "07c6ef5ca8babde0747414da6bed66490abe412ed25962bdbd34e20cce3c224d"`
Additional metadata fields vs. presets: `deviceType` ("pedal", "amp_combo", "amp_head", "default"), `gainType` (int)
Captures do NOT have `block_count` or preset-related fields

---

## Summary of Critical Findings for Downstream Plans

| Finding | Impact |
|---------|--------|
| API base: `cloud-api.neuraldsp.com` (separate from UI host) | XHR filter must match this domain |
| `query=` parameter (not `q=`) | URL construction in CloudBrowser.search() |
| `productId` is the item ID | CloudBrowser._parse_search_responses() mapping |
| `authorUsername` is the author field | CloudBrowser._parse_search_responses() mapping |
| No `rating` field — has `stars: int` | CloudSearchResult.rating → stars (dataclass updated) |
| `/search/v1/for/{type}` pattern | Captures use same endpoint with type=capture |
| DOM selectors for search input / result items | Deferred to Wave 1 dev run (XHR path doesn't require them) |
