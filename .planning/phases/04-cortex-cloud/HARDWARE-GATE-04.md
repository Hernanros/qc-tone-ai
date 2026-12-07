# Hardware Gate 04 — End-to-End Cloud-to-Device Verification

**Purpose:** Confirm the full three-command flow `qc search → qc download → qc push`
lands a preset on the physical Quad Cortex device.

**Prerequisite:** Quad Cortex connected over USB; Cortex Control is NOT running.

---

## Step 0 — Pre-flight checks

1. Confirm USB exclusivity:
   ```
   pgrep -i "cortex control" || echo "Cortex Control not running (OK)"
   ```
2. Confirm QC is visible via USB:
   ```
   uv run qc read
   ```
   Expected: preset block summary printed to stdout (not a DeviceNotFoundError).

---

## Step 1 — qc search "plexi"

Run:
```
uv run qc search "plexi"
```

Record:
- Did 5 results print? [ ]
- Does each line show name, author, stars, item_type, description? [ ]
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
- Did stdout print `Saved: <path>` and `Push with: qc push <path>`? [ ]
- Does the file exist and is it > 0 bytes? Run: `ls -la ~/.qcai/cloud/presets/*.pb` [ ]

## qc download output

*(Paste stdout + ls output here)*

---

## Step 3 — qc push <path>

Run the exact `qc push <path>` command from the `Push with:` hint above.

Record:
- Did stdout print `Pushed: <filename>`? [ ]
- On the Quad Cortex display: navigate to slot 0 — is the preset name visible? [ ]
- Is the signal chain non-empty (at least one block shown)? [ ]

## qc push observation

*(Paste stdout here, plus describe what the device UI shows)*

---

## Step 4 — Capture rejection (if capture was in results)

If any result from step 1 was a `neural_capture`, download it and try pushing:
```
uv run qc download <capture-index>
uv run qc push ~/.qcai/cloud/captures/<name>.json
```

Expected: exit 1 + "Captures must be synced to the device via WiFi" message.

## qc push capture rejection output

*(Paste output here, or "N/A — no capture in search results")*

---

## Step 5 — Negative test: missing file

Run:
```
uv run qc push /tmp/nonexistent_qcai_test.pb
echo "Exit code: $?"
```

Expected: exit 1 + "File not found" in stderr.

## Negative test: missing file output

*(Paste output here)*

---

## Step 6 — Negative test: malformed bytes

Run:
```
printf "notapb" > /tmp/bad_qcai_test.pb
uv run qc push /tmp/bad_qcai_test.pb
echo "Exit code: $?"
```

Expected: exit 1 + CloudError/decode message in stderr.

## Negative test: malformed bytes output

*(Paste output here)*

---

## Step 7 — Post-push device health check

After step 6, verify the USB session is not wedged:
```
uv run qc read
echo "Exit code: $?"
```

Expected: `qc read` succeeds within 10 seconds and prints a preset summary.

## Post-push device health output

*(Paste output here)*

---

## Verdict

**[ ] PASS — Phase 4 complete**  
or  
**[ ] FAIL — <describe what failed and in which step>**

*(Replace one of the above with your actual result after completing all steps)*
