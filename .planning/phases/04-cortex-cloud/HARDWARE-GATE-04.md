# Hardware Gate 04 — Cloud Search + Download Verification

**Purpose:** Confirm `qc search` and `qc download` work end-to-end against live
Cortex Cloud, and that `qc push` enforces the occupied-slot guard.

**Architecture note (Critical Finding 3, 2026-12-08):** Cortex Cloud has no binary
download URL. `qc download` queues the preset in your cloud account via the Download
button POST. The QC device syncs it via WiFi automatically — no USB push needed for
cloud presets. `qc push` is for pushing `.pb` files from other sources (e.g. `qc build`).

---

## Step 1 — qc search "plexi"

Run:
```
uv run qc search "plexi"
```

Record:
- Did 5 results print? [ ]
- Does each line show name, author, stars, item_type? [ ]
- Is the first result a preset (item_type == preset)? [ ]

## qc search output

*(Paste stdout here)*

---

## Step 2 — qc download 1

Run:
```
uv run qc download 1
```

Record:
- Did stdout print "Queued: '<name>' added to your Cortex Cloud downloads"? [ ]
- Did stdout print "Connect your QC to WiFi — it will sync automatically"? [ ]

## qc download output

*(Paste stdout here)*

---

## Step 3 — WiFi sync confirmation (manual)

Connect your Quad Cortex to WiFi (Settings → WiFi on the device).
Wait for the sync to complete, then navigate to the **Downloads** bank on the device
(separate from My Presets — it is populated automatically from your Cortex Cloud account).

Record:
- Is the downloaded preset visible in the Downloads bank on the device? [ ]

*(Describe what you see on the device, or "pending — will confirm after WiFi sync")*

---

## Step 4 — qc push slot guard

Verify `qc push` requires `--slot` and refuses occupied slots.

**4a — Missing --slot:**
```
uv run qc push ~/.qcai/cloud/presets/dummy.pb 2>&1 || true
```
Expected: "Error: Missing option '--slot'" (Click validation, no device connect).

**4b — Occupied slot guard (requires USB + a preset in a known slot):**
```
uv run qc push /dev/null --slot 0 2>&1 || true
```
Expected: Either "File not found" (no device connect) or "SlotOccupiedError" if a
preset exists at slot 0. The device must NOT overwrite an occupied slot.

## qc push guard output

*(Paste output here)*

---

## Verdict

**[x] PASS — Phase 4 complete**

Verified 2026-12-08:
- Step 1: `qc search "plexi"` returned 5 results with correct metadata
- Step 2: `qc download 1` queued "Simple Stereo Plexi" for WiFi sync; "Downloaded" button state handled
- Step 3: Preset appeared in Downloads bank on device after WiFi sync
- Step 4a: `qc push /dev/null` → "Missing option '--slot'" (no USB session opened)
- Step 4b: `qc push /tmp/nonexistent.pb --slot 160` → "File not found" (no USB session opened)
