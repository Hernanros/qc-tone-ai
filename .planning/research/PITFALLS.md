# Domain Pitfalls

**Domain:** USB-HID device automation + AI tone generation + browser automation
**Researched:** 2026-11-29
**Confidence:** HIGH (USB/HID pitfalls from real pyquadcortex issues and node-hid bugs), MEDIUM (AI pitfalls from real-world LLM preset generation projects), HIGH (Puppeteer pitfalls from documented anti-patterns)

---

## Critical Pitfalls

Mistakes that cause rewrites, data corruption, or permanently broken states.

---

### Pitfall 1: HID Handle Wedge After Timeout — Silently Stale Connection

**What goes wrong:** When the QC stops receiving KeepAlive frames (or when a USB disconnect/reconnect occurs), the node-hid handle enters a wedged state. Subsequent `write()` or `read()` calls do not throw immediately — they hang or return stale data, making the problem invisible. The firmware drops the reply in-flight after ~0.75 seconds of silence. Your code believes the session is still live.

**Why it happens:** hidapi on macOS keeps its IOHIDManager on the run loop of the thread that initializes it. If the KeepAlive timer fires from a different thread context, or if the event loop is blocked, the heartbeat lands late. The firmware applies a strict 200ms window; missing it starts a countdown to session drop. The connection object never becomes `null` — it just stops working.

**Consequences:** Preset writes appear to succeed (Promise resolves), but no data was committed. Reads return the last cached value. Users see no error; the preset on the device is unchanged.

**Prevention:**
- Implement `alive()` check: send a Version or KeepAlive probe with a 150ms timeout before every substantive operation. Fail fast if no reply.
- Keep the KeepAlive timer strictly on the same event loop tick as the HID write path — never delegate to a worker thread.
- Treat `DeviceLostError` message text as unreliable (it can say "Device is disconnected" or stale error codes depending on how the disconnect happened). Catch the exception type, not the message string.
- Implement bounded exponential reconnect backoff: 250ms → 500ms → 1s → 2s → 5s. After 5 retries, surface a clear user-visible error.

**Detection:** KeepAlive round-trip latency suddenly exceeds 180ms. Write returns resolved but a subsequent read returns old value.

**Phase:** USB protocol layer (Phase 1). Must be solved before any higher-level feature builds on top.

---

### Pitfall 2: Exclusive Session — Cortex Control Still Running

**What goes wrong:** Cortex Control holds the HID interface exclusively. Any attempt to open the device while Cortex Control is running returns a "device already open" error on macOS. The user will forget this constantly, especially since Cortex Control may launch at startup.

**Why it happens:** macOS HID exclusive access is at the OS level. `nonExclusive: true` in node-hid allows opening in non-exclusive mode, but this only works for reading — writes to a device opened non-exclusively by another process are silently dropped or return errors on some macOS versions.

**Consequences:** Every run of your tool fails with a cryptic OS error unless the user has manually quit Cortex Control. This is the number one onboarding friction point.

**Prevention:**
- On startup, attempt to open the device and explicitly detect the "already open" error. Surface a human-readable message: "Quit Cortex Control first."
- Do NOT use `nonExclusive: true` as a workaround — writes will silently fail.
- Optionally: use AppleScript/osascript to detect if Cortex Control is running and prompt the user, or offer to quit it automatically.
- Document this requirement prominently in the README as the first setup step.

**Detection:** `HID.open()` throws with error code matching "device busy" or "access denied."

**Phase:** USB protocol layer (Phase 1). Error handling must ship before any user-facing feature.

---

### Pitfall 3: Protobuf Schema Drift on Firmware Updates

**What goes wrong:** The Quad Cortex USB protocol carries no version identifier. Neural DSP has changed parameter scales, block names, enum values, and message fields in documented updates (CorOS 3.0.0 broke Windows USB recognition entirely; CorOS 4.1.0 changed how native COPY works; parameter 4 polarity was inverted in the library). When firmware updates, your hardcoded protobuf schema is wrong — but the device still accepts messages (protobuf unknown fields are silently ignored), so failures are silent.

**Why it happens:** Protobuf's design is forward-compatible: fields not present in the receiver's schema are ignored. This means a firmware-updated device will accept your old messages without error, but the values written to unknown or renamed fields do nothing.

**Consequences:** After a firmware update, preset writes appear to succeed but produce wrong or no-op results. Block names that no longer exist in the new firmware are ignored. Parameter ranges that changed now clip silently.

**Prevention:**
- Version-gate all protocol interactions. At connect time, read the CorOS version string from the device. Refuse to operate on untested firmware versions with a clear message: "This firmware version has not been tested. Check for a library update."
- Maintain a versioned catalog of block models and parameter definitions (the pyquadcortex pattern: `catalogs/coros_4_0_1/`, `catalogs/coros_4_1_0/`). Bind your client to a specific catalog at connect time.
- When Neural DSP releases a firmware update, treat the entire block catalog as suspect until re-verified against the actual device.
- Subscribe to Neural DSP release notes. Treat any CorOS minor version bump as a potential breaking change.

**Detection:** `connect()` returns an `UnsupportedDevice` indicator. Known block operations return success but reads return unchanged state.

**Phase:** USB protocol layer (Phase 1) for version detection; ongoing maintenance concern for all phases.

---

### Pitfall 4: Read-After-Write Stale Values

**What goes wrong:** A `read()` issued within ~11ms of a `write()` returns the previous value, not the written value. This looks exactly like a silent write failure. If your code validates writes by immediately reading back the value, it will report failures that aren't failures — and retry loops will pound the device with unnecessary traffic.

**Why it happens:** The device's internal state update is not synchronous with the USB ACK. The write is acknowledged at the transport level, but the new value is not committed to the readable state for 2–11ms.

**Consequences:** Retry logic goes into infinite loops. Write-and-verify patterns emit false negatives. Users see "write failed" on successful writes.

**Prevention:** Never use immediate read-back as write confirmation. If you must verify, wait at least 20ms before reading. Use the write ACK itself as the success signal.

**Detection:** Write appears to return success but read returns old value. Adding a 25ms delay between write and read resolves the apparent failure.

**Phase:** USB protocol layer (Phase 1). Must be documented before any preset write feature.

---

### Pitfall 5: LLM Hallucinated Block Names and Invalid Parameter Values

**What goes wrong:** Claude generates a preset JSON containing a block model ID that does not exist on the device (e.g., `"model_id": "MesaBoogie_MK4"` when the device only has `"Neural_Quad_Cortex_Mesa_MkIV"`), or a parameter value outside the valid 0.0–1.0 encoded range, or the wrong parameter name for a given block. The JSON is syntactically valid; schema validation passes; the write to the device silently ignores the unknown model or clamps the value.

**Why it happens:** LLMs are trained on general knowledge about guitar gear. They know what a Mesa Boogie Mark IV is, but they do not know the exact string the QC firmware uses as the model identifier. Without a grounded vocabulary list in the prompt, the model invents plausible-sounding names. Claude's structured output guarantees valid JSON structure — it does not guarantee that string values are drawn from a closed enum.

**Consequences:** AI-generated presets write without error but load a blank or incorrect block on the device. Users see a preset with empty amp slots. The error is completely invisible at every layer unless you validate model IDs against the catalog before writing.

**Prevention:**
- Include the complete list of valid model IDs for the current firmware version in the system prompt or as a tool-accessible reference. This is a closed enum; treat it as one.
- Use `enum` constraints in your JSON schema for model_id fields. Claude's constrained generation will select from the list rather than hallucinate.
- Validate every generated preset against the firmware catalog before writing to the device. Reject presets with unknown model IDs before they reach USB.
- Keep the model ID catalog versioned alongside the protobuf schema. When firmware updates arrive, re-verify the catalog before allowing AI generation against new firmware.

**Detection:** Generated preset writes successfully, but the device shows a blank or missing block at the expected grid position.

**Phase:** AI generation layer (Phase 2). The catalog grounding must be built before AI generation is attempted.

---

### Pitfall 6: Neural Capture Parameter Reset on Placement

**What goes wrong:** When you place a Capture block programmatically, the device silently resets all non-default parameters on that block. Any parameter values written before the block load are discarded. This is a confirmed device behavior, not a library bug.

**Why it happens:** The firmware reloads the Capture engine when a capture block is placed, resetting its state to defaults in the process.

**Consequences:** AI-generated presets that set Capture block parameters before placing the block lose all those parameters silently. The preset sounds different from what was generated.

**Prevention:** Always use `set_capture(params=...)` to pass parameters at placement time, or write parameters after block placement (never before). In AI generation, the block placement + parameterization must happen as an atomic operation.

**Detection:** Capture block parameters read back as defaults after a placement sequence that pre-wrote parameters.

**Phase:** Preset write layer (Phase 1/2). Must be handled in the block-placement abstraction before AI generation builds on it.

---

## Moderate Pitfalls

---

### Pitfall 7: Cortex Cloud Selector Brittleness

**What goes wrong:** Cortex Cloud is a React SPA with no public API and no stable selector contract. Any frontend deploy can rename CSS classes, restructure the DOM, change route paths, or switch authentication mechanisms. Puppeteer selectors written against today's markup break silently — `page.click('.preset-card')` finds no element, the script proceeds as if it clicked nothing, and you get no error.

**Why it happens:** React SPAs are deployed continuously. Neural DSP has no incentive to maintain a stable DOM API. Modern frontend tooling generates hashed class names by default.

**Prevention:**
- Use semantic selectors (`[data-testid]`, `aria-label`, visible text content) over class names. These change less frequently.
- Treat every Cortex Cloud operation as potentially broken after any Neural DSP release. Set up a weekly smoke test that navigates to the site and verifies key selectors still resolve.
- Use `waitForSelector` with a short timeout and treat failure as a "selector drift detected" warning, not a silent no-op.
- Consider abstracting all Cortex Cloud interactions behind a thin adapter layer. When selectors break, only the adapter needs updating.

**Detection:** `waitForSelector` times out for a selector that previously worked. The page loads but elements are missing.

**Phase:** Cortex Cloud integration (Phase 3). Design the adapter pattern before any Cortex Cloud feature ships.

---

### Pitfall 8: Cortex Cloud Session Token Expiry During Long Operations

**What goes wrong:** Cortex Cloud uses JWT-based authentication with both access and refresh tokens. If your Puppeteer session runs for hours (e.g., bulk preset operations) or is resumed from a stale cookie file, the access token expires mid-operation. The site may redirect to login silently, causing subsequent actions to operate on the login page rather than preset pages.

**Why it happens:** SPAs typically have access tokens expiring in 15–60 minutes. If the refresh token flow is interrupted or if the refresh token itself has expired (typically 7–30 days), the user is logged out.

**Prevention:**
- Persist cookies and localStorage to disk after each login and restore them on startup, but always verify authentication state before any operation (check for a known post-login element, not just the absence of a login form).
- Detect mid-session logout: after any navigation, check if the current URL is an auth/login route before proceeding.
- Implement a re-authentication flow: when session expiry is detected, re-login with stored credentials and retry the operation.
- Never store raw credentials in code. Use macOS Keychain via the `keychain` npm package.

**Detection:** Operation navigates to a login URL, or post-login element check fails after a previously successful session.

**Phase:** Cortex Cloud integration (Phase 3).

---

### Pitfall 9: Row/Column Zero-Indexing Mismatch

**What goes wrong:** The QC protocol uses zero-based row indexing (0–3) while the device screen displays rows as 1–4. A write to `row=0` affects what the user sees as "Row 1." The device accepts off-by-one writes without error — the edit succeeds on the wrong row and reads back correctly on that wrong row.

**Why it happens:** Protocol design decision. The device doesn't validate that the row you're writing to is the row you intended.

**Consequences:** AI-generated presets with explicit routing end up with blocks on the wrong row. The preset loads correctly by protobuf standards but sounds wrong or has routing errors.

**Prevention:** Establish a single canonical mapping at the boundary of your domain model. Never let raw protocol row numbers leak into AI prompt context — the prompt should say "Row 1" and your code should translate to `row=0`. Add a unit test: write to "Row 1" and verify the read-back is on `row=0`.

**Detection:** Preset block appears on the wrong row visually on the device.

**Phase:** Domain model layer (Phase 1/2).

---

### Pitfall 10: I/O Port Field Interactions — Silent Drop

**What goes wrong:** Setting multiple I/O port fields in a single USB message causes some fields to silently drop. Only one of your writes lands; the others are discarded without error.

**Why it happens:** Confirmed device behavior. The firmware processes I/O port messages as single-field updates.

**Prevention:** Send exactly one field per I/O port message. If the AI generates an I/O configuration with multiple field changes, your write layer must decompose it into individual messages.

**Detection:** Read-back shows only one of the written fields has changed.

**Phase:** Preset write layer (Phase 1).

---

### Pitfall 11: Tuner Engagement Side Effect

**What goes wrong:** Writing to tuner parameters via the protocol engages an invisible tuner state on the device. If the user's mute preference is set, all outputs go silent with no on-screen indication. No physical button press appears to have been pressed. The only escape is physical device interaction or calling `restore_audio()`.

**Why it happens:** The tuner engagement is a side effect of writing to its parameter space that is not surfaced in the response.

**Prevention:** Never write to tuner parameters unless you specifically intend to engage the tuner. Audit AI-generated presets for accidental tuner parameter writes before sending.

**Detection:** Device outputs go silent unexpectedly after a preset write.

**Phase:** Preset write layer (Phase 1/2).

---

### Pitfall 12: AI Tone Quality — Semantic Gap Between Description and Parameters

**What goes wrong:** "Warm vintage clean with slight breakup" is semantically meaningful to a guitarist but maps to a highly context-dependent combination of encoded parameter values. Without examples of what "breakup at 30% gain" sounds like on a specific amp model, the LLM assigns plausible-sounding values that are technically valid but sonically wrong. Common failures: excessive mids making the tone woolly, cabinet/microphone combinations that cancel important frequencies, effects chains with gain-staged problems (distortion before compression).

**Why it happens:** LLMs can describe tone verbally with precision but cannot simulate the acoustic result of a specific parameter value on a specific hardware model. The mapping from text to 0.0–1.0 encoded values is not in training data.

**Prevention:**
- Build a small set of known-good "anchor presets": verified human-approved presets for common tonal archetypes (clean, crunch, high-gain, etc.). Include their parameter values in the generation prompt as few-shot examples.
- Constrain the AI to selecting from known-good amp+cab pairings rather than generating arbitrary combinations.
- Design the system for iteration: generate a preset, let the user adjust on the device, capture the adjusted values back, and use those as improved examples.
- Never claim AI generation produces "production-ready" tones. Frame it as "a starting point."

**Detection:** Generated preset sounds technically functional (no missing blocks) but tonally unpleasant or generically off.

**Phase:** AI generation layer (Phase 2). The anchor preset library must exist before AI generation quality can be evaluated.

---

### Pitfall 13: Boot-to-Ready Window

**What goes wrong:** After the QC reboots (or is power-cycled), the device is USB-enumerable and node-hid can open it, but it is completely unresponsive to the control protocol for 9–17 seconds. Any operation attempted in this window returns no response and may leave the HID handle in a wedged state.

**Why it happens:** The firmware boots the USB subsystem before the control protocol stack is initialized.

**Prevention:** `connect()` must implement a retry loop with configurable patience (default 30 seconds). Distinguish "device enumerates but does not respond" from "device is not present." Use a Version probe as the liveness check.

**Detection:** `connect()` succeeds at the USB level but Version request times out for the first several seconds after power-on.

**Phase:** USB protocol layer (Phase 1).

---

## Minor Pitfalls

---

### Pitfall 14: Preset Tags Not Preserved on Save

**What goes wrong:** Factory preset tags (e.g., genre tags from Cortex Cloud) are dropped when a preset is saved via the protocol. The instrument category survives; tags do not. Any preset you read, modify, and write back loses its tags permanently.

**Prevention:** Warn the user before overwriting a tagged factory preset. Consider saving to a new slot by default rather than overwriting. This is a device limitation, not a bug — no workaround exists.

**Phase:** Preset write layer (Phase 1/2).

---

### Pitfall 15: Redundant Preset Recall Interrupts Audio

**What goes wrong:** Every `read_preset()` call (as opposed to `read_current_preset()`) triggers a preset recall on the device, interrupting audio for approximately one second. Calling `read_preset()` to verify a write in a live playing context will cut audio.

**Prevention:** Use `read_current_preset()` for reads when the preset is already loaded. Only use `read_preset()` when you need to load a different preset for inspection.

**Phase:** Any phase that reads presets (Phase 1+).

---

### Pitfall 16: Claude API Structured Output — JSON Mode vs Schema-Constrained

**What goes wrong:** Using `response_format: { type: "json_object" }` (JSON mode) guarantees syntactically valid JSON but does NOT guarantee the output matches your preset schema. Required fields may be hallucinated; enum values for model IDs may be invented.

**Prevention:** Use Claude's structured output with an explicit JSON schema (`output_format: { type: "json_schema", ... }`). The platform compiles your schema into a generation grammar, making it impossible to emit tokens that violate the schema structure. Additionally, validate enum string values against the catalog after generation — schema enforcement does not constrain which string values are chosen from a string field.

**Note:** Claude's JSON schema support is a subset of the full spec. Numeric `minimum`/`maximum` and string `minLength`/`maxLength` constraints are not supported and will return a 400 error.

**Phase:** AI generation layer (Phase 2).

---

### Pitfall 17: Puppeteer Hard Sleeps Masking Race Conditions

**What goes wrong:** `page.waitForTimeout(3000)` works in development (slow machine, slow network) but fails in production (fast machine, different network). Worse, it makes the CI pass while the actual selector race condition remains in the code.

**Prevention:** Use `waitForSelector`, `waitForFunction`, or `waitForNavigation` exclusively. No hard sleeps. The only valid use of a timeout is as a maximum bound on a `waitForSelector` call.

**Phase:** Cortex Cloud integration (Phase 3).

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|---|---|---|
| USB session open | Exclusive access conflict with Cortex Control | Detect at startup, surface human error |
| KeepAlive implementation | Timer on wrong thread context, missed heartbeat | Single event loop, alive() probe before each op |
| Preset write | Read-after-write stale values causing false failures | Never use immediate read-back as confirmation |
| Block catalog | Firmware update invalidates all block names | Version-gate catalog; refuse unknown CorOS |
| Capture placement | Parameter reset on placement | Write params at placement time, never before |
| AI prompt design | Hallucinated model IDs, out-of-range params | Enumerate valid IDs in prompt; validate pre-write |
| AI tone quality | Semantically correct but sonically wrong | Anchor preset library as few-shot examples |
| Cortex Cloud selectors | Frontend deploy breaks all selectors | Semantic selectors; weekly smoke test |
| Cortex Cloud auth | JWT expiry mid-operation | Detect post-login state before every action |
| I/O port writes | Multi-field message drops fields silently | One field per message in write layer |

---

## Sources

- [pyquadcortex changelog — confirmed breaking changes per firmware version](https://github.com/stokes-audio/pyquadcortex/blob/main/changelog.md)
- [pyquadcortex repository — documented limitations and session exclusivity requirements](https://github.com/stokes-audio/pyquadcortex)
- [pyquadcortex contributing.md — protocol versioning and testing requirements](https://github.com/stokes-audio/pyquadcortex/blob/main/contributing.md)
- [USB-HID handle wedge issue — qc-mcp Issue #51](https://github.com/lexalex123/qc-mcp/issues/51)
- [Fix HID lifecycle races with serialized async cleanup](https://github.com/jpkelly/node-red-contrib-usbhid-path/pull/2)
- [node-hid cannot re-enumerate devices in same Python process](https://github.com/trezor/cython-hidapi/issues/114)
- [crash on device unplug macOS — hidapi Issue #144](https://github.com/libusb/hidapi/issues/144)
- [Claude API structured outputs — schema-constrained vs JSON mode](https://docs.claude.com/en/docs/build-with-claude/structured-outputs)
- [Stop Using JSON Mode: Schema-Constrained LLM Outputs Guide](https://blog.thecodingant.in/your-ai-feature-is-lying-to-you-stop-using-json-mode-and-use-schema-constrained-outputs)
- [LLM guitar tone generation — Polychrome project post-mortem](https://vishsubramanian.me/lm-guitar-tone-generator-polychrome/)
- [CorOS 3.0.0 USB breakage on Windows](https://unity.neuraldsp.com/t/windows-usb-problem-after-updating-to-coros-3-0-0/14970)
- [CorOS 4.1 firmware-specific catalog additions — pyquadcortex PR #44](https://github.com/stokes-audio/pyquadcortex/pull/44)
- [Puppeteer session management and anti-patterns](https://www.browserless.io/blog/manage-sessions)
- [Building Robust Browser Automation: Essential Patterns and Best Practices](https://nadimtuhin.com/blog/browser-automation-best-practices)
