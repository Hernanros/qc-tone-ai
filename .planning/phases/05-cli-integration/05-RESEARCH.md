# Phase 5: CLI & Integration - Research

**Researched:** 2026-12-08
**Domain:** Click CLI, SIGINT teardown, Rich progress, codebase integration audit
**Confidence:** HIGH

---

## Summary

Phase 5 wires together a CLI that is 95% already implemented from prior phases. All five
`qc` commands (`build`, `read`, `search`, `push`, `download`) exist in `src/qcai/cli.py`.
The core work is two bugs and one missing feature:

**Bug 1 (critical, blocks all writes):** `session.write_preset()` calls
`self.read_live_grid()` at line 606 of `session.py`, but that method is not defined
anywhere in `session.py` or `transport.py`. Every `qc build` and `qc push` call will
raise `AttributeError` on first execution. Fix: add `read_live_grid()` as an alias for
`read_current_preset()` in `SessionManager`.

**Bug 2 (CLI-05, missing feature):** No `KeyboardInterrupt` handling exists in any CLI
command. The `build`, `read`, and `push` commands open a USB session via
`session.connect()` but only have a `finally: session.close()` around the _write_ phase.
If Ctrl+C fires during `session.connect()` (which takes ~7 seconds including the 2s settle
and 5s ModelRepo capture), the USB handle is left open and the device is wedged. Fix:
restructure all three USB commands so the entire `connect → work` lifecycle is wrapped in
a single outer `try/finally: session.close()`.

**Missing feature (success criterion):** `qc build` must show "visible progress output"
per success criterion 1. The Anthropic API call in `ToneDirector.generate()` can take
10–30 seconds with no visual feedback. `rich` is already in `pyproject.toml` but unused
anywhere. Fix: add `rich.progress.Progress` around the LLM generation and device write
steps in the `build` command.

**Primary recommendation:** Fix `read_live_grid` first (it blocks testing), then
restructure the three USB commands for SIGINT safety, then add Rich progress. All three
changes are in `cli.py` and `session.py` only.

---

<phase_requirements>
## Phase Requirements

| ID     | Description                                              | Research Support |
|--------|----------------------------------------------------------|------------------|
| CLI-01 | `qc build "<description>"` generates and pushes preset  | Existing command; blocked by read_live_grid bug; needs rich progress |
| CLI-02 | `qc search "<query>"` displays Cloud results             | Fully implemented in Phase 4 (04-02); no changes needed |
| CLI-03 | `qc push <preset-file>` pushes local preset to device    | Fully implemented in Phase 4 (04-04); needs SIGINT wrap |
| CLI-04 | `qc read` dumps current device preset to stdout          | Fully implemented in Phase 1 (01-06); needs SIGINT wrap |
| CLI-05 | SIGINT (Ctrl+C) releases USB session cleanly             | Zero SIGINT handling exists; requires restructure of build/read/push |
</phase_requirements>

---

## Project Constraints (from CLAUDE.md)

- **USB session exclusivity:** Only one controller at a time. Always detect "device already
  open" on startup. Never use `nonExclusive: true`.
- **KeepAlive heartbeat:** 200ms, same event loop as HID writes. Probe with `alive()` (150ms
  timeout) before every substantive write.
- **Layer separation:** Protocol → Knowledge → AI → Interface. Downward data flow only.
- **LLM block ID constraint:** Never let LLM write block IDs as free-form strings.
  Validate every generated `PresetGraph` against catalog before USB write.
- **ProtobufCodec is pure:** No I/O, no defaults, no business logic.
- **Data to stdout, errors to stderr** (CLAUDE.md contract upheld throughout cli.py).
- **Stack:** Python 3.12 + uv, ctypes IOKit, click>=8.0, rich>=13.0, anthropic>=1.0,
  playwright>=1.40.

---

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| SIGINT / teardown | CLI layer | Transport layer | Signal handler lives at CLI; transport.close() is the primitive |
| Rich progress output | CLI layer | — | Presentation concern; never crosses into session/codec |
| `read_live_grid` alias | Protocol layer (session.py) | — | Session method; called by write_preset; not a CLI concern |
| End-to-end wiring | CLI layer | All prior layers | cli.py is the only integration point |

---

## Codebase State Audit (What Exists vs. What Is Missing)

### What exists (do not rewrite)

| Component | File | Status | Notes |
|-----------|------|--------|-------|
| `qc build` command | cli.py:162 | Implemented | Has generation, planning, slot allocation, USB write |
| `qc read` command | cli.py:294 | Implemented | Has connect, read_current_preset, format, close |
| `qc search` command | cli.py:352 | Implemented | CloudBrowser context manager; no USB |
| `qc push` command | cli.py:419 | Implemented | decode-before-connect; has finally: session.close() |
| `qc download` command | cli.py:508 | Implemented | CloudBrowser context manager; no USB |
| `SessionManager.close()` | session.py:634 | Idempotent | Safe to call before connect() — `_device_ref` starts None |
| `HIDTransport.close()` | transport.py:625 | Idempotent | Guarded: `if self._device_ref is not None:` |
| `CloudBrowser.__exit__` | cloud_browser.py | Handles exceptions | Python `with` calls `__exit__` on KeyboardInterrupt |
| Test infrastructure | tests/ | pytest>=8, CliRunner | 23 test files; hardware/ subdirectory with skip guards |

### What is missing (Phase 5 must add)

| Item | Location | Severity | Symptom if missing |
|------|----------|----------|--------------------|
| `read_live_grid()` method | session.py | CRITICAL | `AttributeError` on `qc build` / `qc push` |
| SIGINT wrap in `build` command | cli.py | HIGH | USB wedge on Ctrl+C during connect/write |
| SIGINT wrap in `read` command | cli.py | HIGH | USB wedge on Ctrl+C during connect/read |
| SIGINT wrap in `push` command | cli.py | MEDIUM | Only connect phase is unprotected; write phase has finally |
| Rich progress in `build` | cli.py | MEDIUM | 10–30s silent wait; success criterion not met |
| Test: SIGINT behavior | tests/ | MEDIUM | CLI-05 has no automated verification |

---

## Standard Stack

No new packages in Phase 5. All packages are already installed.

### Core (already in pyproject.toml)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| click | >=8.0 | CLI framework | Already used throughout cli.py |
| rich | >=13.0 | Progress display | In pyproject.toml; not yet used in source |
| anthropic | >=0.117.0 | LLM calls | Used by ToneDirector |
| playwright | >=1.40 | Cloud automation | Used by CloudBrowser |

### Python stdlib (no install)

| Module | Purpose |
|--------|---------|
| `signal` | SIGINT handling if needed as fallback |
| `contextlib.contextmanager` | For `managed_session()` helper if extracted |

### Version verification

```bash
cd /Users/hernanrosenblum/Documents/qc-tone-ai && uv run python -c "import rich; print(rich.__version__)"
```

[ASSUMED] — rich is declared in pyproject.toml >=13.0 and must be resolvable via uv.
Exact installed version not checked during research (system Python 3.9 is not the project
venv; run via `uv run` to get the correct environment).

---

## Package Legitimacy Audit

No new packages are installed in Phase 5. All packages were vetted in prior phases.

| Package | Registry | Disposition |
|---------|----------|-------------|
| click | PyPI | Approved (Phase 1) |
| rich | PyPI | Approved (Phase 1) |
| anthropic | PyPI | Approved (Phase 3) |
| playwright | PyPI | Approved (Phase 4) |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

---

## Architecture Patterns

### System Architecture Diagram

```
User / Terminal
       │  Ctrl+C (SIGINT / KeyboardInterrupt)
       ▼
qc CLI (click group)
  ├── qc build ──► ToneDirector.generate() ──► Anthropic API
  │                       │
  │                       ▼
  │               BlockPlanner.assemble() ──► BlockCatalog (SQLite)
  │                       │
  │                       ▼
  │               SessionManager.connect()
  │                       │
  │   ┌───────────────────┘
  │   │  finally: session.close()      ← Phase 5 adds outer try/finally
  │   ▼
  │   SessionManager.write_preset() ──► HIDTransport (ctypes IOKit)
  │
  ├── qc read ──► SessionManager.connect()
  │               └── finally: session.close()   ← Phase 5 adds outer try/finally
  │               SessionManager.read_current_preset()
  │               ProtobufCodec.decode()
  │               _format_preset()
  │
  ├── qc push ──► ProtobufCodec.decode_bytes()   (before USB opens)
  │               SessionManager.connect()
  │               └── finally: session.close()   ← Phase 5 extends to cover connect
  │               SessionManager.write_preset()
  │
  ├── qc search ──► with CloudBrowser() as browser:
  │                   browser.search()   ← __exit__ handles Ctrl+C already
  │
  └── qc download ──► with CloudBrowser() as browser:
                        browser.download()  ← __exit__ handles Ctrl+C already
```

### Pattern 1: SIGINT-Safe Session Lifecycle

**What:** Wrap the entire `connect → work` block in a single outer `try/finally`.

**When to use:** Every CLI command that calls `session.connect()`.

**Key insight:** `session.close()` is already idempotent — `HIDTransport._device_ref`
starts as `None`, and `close()` is guarded with `if self._device_ref is not None:`. Calling
`session.close()` before `connect()` completes partially is safe. [VERIFIED: source code
transport.py:625-637 and session.py:634-654]

```python
# Source: derived from existing cli.py structure + transport.py close() safety
session = SessionManager()
try:
    try:
        session.connect()
    except DeviceConflictError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceNotFoundError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceLostError:
        click.echo("Device disconnected — reconnect your QC and retry.", err=True)
        sys.exit(1)

    # ... actual work ...

except KeyboardInterrupt:
    click.echo("\nInterrupted — releasing USB session.", err=True)
    sys.exit(130)  # 128 + SIGINT(2) = 130 is Unix convention
finally:
    session.close()
```

**Why sys.exit(130):** Exit code 130 is the Unix convention for "terminated by SIGINT"
(128 + signal number 2). Many shell scripts check for this. [ASSUMED — training knowledge;
standard Unix convention]

### Pattern 2: `read_live_grid` Alias

**What:** `SessionManager.write_preset()` calls `self.read_live_grid()` to check if the
target slot is occupied (line 606, session.py). This method does NOT exist. It needs to be
added as an alias for `read_current_preset()`.

**Key distinction:** `read_current_preset()` uses `RecallPreset{READ}` which per the
existing docstring "does NOT interrupt audio or discard unsaved edits." This is exactly
what `read_live_grid()` should do — read the grid without side effects to check the
preset name. [VERIFIED: session.py:479-508]

```python
# Source: session.py read_current_preset() docstring and RecallPreset usage
def read_live_grid(self):
    """Read the current grid content without side effects.

    Alias for read_current_preset(). Used by write_preset() to check
    whether the target slot is occupied before writing.

    Returns:
        Preset_pb2.BinaryPreset instance containing the current preset.
    """
    return self.read_current_preset()
```

### Pattern 3: Rich Progress for `qc build`

**What:** Wrap the two slow steps in `qc build` with `rich.progress.Progress`.

**Slow steps:**
1. `tone_director.generate()` — Anthropic API call (10–30s typical)
2. `session.write_preset()` — block-by-block USB writes (varies with preset size)

**When to use:** Only in `qc build`. Other commands complete in <2s.

```python
# Source: [ASSUMED — training knowledge of rich.progress API]
from rich.progress import Progress, SpinnerColumn, TextColumn

with Progress(
    SpinnerColumn(),
    TextColumn("[progress.description]{task.description}"),
    transient=True,  # clears the spinner after completion
) as progress:
    task = progress.add_task("Generating preset...", total=None)
    spec = tone_director.generate(description, catalog, planner, artist_profile=artist_profile)
    progress.update(task, description="Assembling blocks...")
    graph = planner.assemble(spec)
    progress.update(task, description="Writing to device...")
    # ... USB write steps ...
```

**Note on `transient=True`:** Clears progress bar on completion — the final `click.echo()`
output is not buried under a stale spinner. [ASSUMED — training knowledge]

**Note on nesting with try/finally:** The `with Progress(...)` context manager must be
INSIDE the `try/finally session.close()` block so SIGINT during generation also cleans
up the USB session (which may not be open yet during generation, but the finally is safe).

### Anti-Patterns to Avoid

- **Split try/finally:** Current `build` and `read` have the session lifecycle split across
  two separate try blocks. The connect phase has only `except` clauses, not `finally`.
  Any exception type not in the `except` list (including `KeyboardInterrupt`, `TimeoutError`
  from the handshake, `Exception` from IOKit) leaves the USB session open.

- **Double-close:** With the outer `try/finally: session.close()`, do not also call
  `session.close()` inside `except` branches — it will be called in `finally` regardless.
  Remove redundant close calls from individual except clauses when restructuring.

- **`sys.exit()` inside `finally`:** Do not call `sys.exit()` from inside a `finally`
  block. Use a flag or raise instead. `sys.exit()` raises `SystemExit` which suppresses
  the original exception context.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Progress spinner | Custom spinner loop | `rich.progress.Progress` | Thread-safe, respects signals, handles terminal width |
| SIGINT handler | `signal.signal(SIGINT, handler)` + global state | `KeyboardInterrupt` exception in try/finally | Click commands run in main thread; KeyboardInterrupt is raised naturally; no globals needed |
| Idempotent close | Custom "already closed" flag | Transport's existing `if self._device_ref is not None:` guard | Already implemented; don't add new state |

**Key insight:** `signal.signal(signal.SIGINT, ...)` is NOT needed. Python raises
`KeyboardInterrupt` on SIGINT in the main thread automatically. Click does not suppress
this. The existing `try/finally` pattern is sufficient. [VERIFIED: Python language spec;
signal module docs — KeyboardInterrupt is raised in the main thread on SIGINT]

---

## Common Pitfalls

### Pitfall 1: USB Handle Wedge on Partial Connect (CLI-05 core bug)

**What goes wrong:** Ctrl+C during `session.connect()` raises `KeyboardInterrupt`. The
current code has no `finally: session.close()` around `connect()`. The `HIDTransport`
has an open `_device_ref` and a running `_rx_thread`. Subsequent `qc` invocations fail
with `DeviceConflictError` ("Quit Cortex Control first") even though Cortex Control is
not running — the previous process left the exclusive HID handle open. [VERIFIED: PITFALLS.md
Pitfall 1 and Pitfall 2; transport.py:307-410 open() logic]

**Why it happens:** Only the _write phase_ of `build` and `push` has `finally:
session.close()`. The _connect phase_ only has `except` clauses for specific exception
types. `KeyboardInterrupt` is not in those except clauses.

**How to avoid:** Outer `try/finally: session.close()` wrapping both connect and write.

**Warning signs:** Subsequent `qc` runs fail with "Quit Cortex Control first" with no
Cortex Control running.

### Pitfall 2: `read_live_grid` AttributeError Silently Breaks Push Flow

**What goes wrong:** `session.write_preset()` calls `self.read_live_grid()` to check slot
occupancy (session.py line 606). This method is not defined. The `AttributeError` propagates
to the CLI as an unhandled exception, which Click prints to stderr and exits non-zero —
but the error message says `'SessionManager' object has no attribute 'read_live_grid'`,
not a user-friendly message.

**Why it happens:** The method was referenced but not implemented — presumably planned as
part of Phase 5 wiring.

**How to avoid:** Add `read_live_grid()` as an alias to `session.py` before any other
Phase 5 work. It is a one-method addition.

**Warning signs:** `qc build` and `qc push` exit with `AttributeError` on first run.

### Pitfall 3: Rich Progress + sys.exit() = Missing Final Output

**What goes wrong:** Calling `sys.exit(1)` inside a `with Progress(...)` block before the
context manager exits normally causes the progress display to be left in a partial state
on the terminal. The error message printed before `sys.exit()` may be overwritten by the
spinner cleanup.

**How to avoid:** Keep error handling (`sys.exit()` calls) OUTSIDE the `with Progress()`
block. Structure: generate and assemble inside Progress, then USB connect and write inside
a separate section.

**Warning signs:** Error messages from `GenerationError` or `ValidationError` are garbled
or missing from terminal output.

### Pitfall 4: `TimeoutError` from Handshake Is Not Caught

**What goes wrong:** `session.connect()` calls `self._recv_message(expected_type=_MSG_VERSION,
timeout=15.0)`. If the device is booting (Pitfall 13 in PITFALLS.md), this raises
`TimeoutError`. The current CLI `build` and `read` commands only catch `DeviceConflictError`,
`DeviceNotFoundError`, and `DeviceLostError`. `TimeoutError` falls through to an unhandled
exception.

**How to avoid:** Add `except TimeoutError` handling (or catch `Exception as exc` as a
fallback) in the connect phase of all three USB commands. [VERIFIED: session.py:167-176
shows TimeoutError is caught there but allowed to propagate]

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest>=8 |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/ -x -q --ignore=tests/hardware` |
| Full suite command | `uv run pytest tests/ -q --ignore=tests/hardware` |
| Hardware suite | `QC_HW=1 uv run pytest tests/hardware/ -v` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CLI-01 | `qc build` end-to-end (mocked) | unit | `uv run pytest tests/test_cli_build.py -x` | No — Wave 0 |
| CLI-02 | `qc search` displays results | unit | `uv run pytest tests/test_cloud_browser.py -x` | Yes (partial) |
| CLI-03 | `qc push <file>` push flow | unit | `uv run pytest tests/test_cloud_push.py -x` | Yes |
| CLI-04 | `qc read` dump preset | unit | `uv run pytest tests/test_smoke.py -x` | Yes (partial) |
| CLI-05 | Ctrl+C releases USB | unit | `uv run pytest tests/test_cli_sigint.py -x` | No — Wave 0 |

### Wave 0 Gaps

- [ ] `tests/test_cli_build.py` — end-to-end `qc build` with mocked Anthropic + mocked USB + mocked catalog
- [ ] `tests/test_cli_sigint.py` — SIGINT handling: simulates KeyboardInterrupt during connect and write phases; verifies session.close() is called

### Sampling Rate

- **Per task commit:** `uv run pytest tests/ -x -q --ignore=tests/hardware`
- **Per wave merge:** `uv run pytest tests/ -q --ignore=tests/hardware`
- **Phase gate:** Full suite green + hardware gate (`QC_HW=1 uv run pytest tests/hardware/`)

### SIGINT Test Pattern

Click's `CliRunner` does not send real SIGINT. To test SIGINT behavior, use `unittest.mock`
to inject `KeyboardInterrupt` into `SessionManager.connect()` and verify that
`session.close()` is still called: [ASSUMED — training knowledge of CliRunner and mock]

```python
def test_sigint_during_connect_calls_close():
    runner = CliRunner()
    with patch("qcai.cli.SessionManager") as mock_cls:
        mock_session = MagicMock()
        mock_cls.return_value = mock_session
        mock_session.connect.side_effect = KeyboardInterrupt()
        result = runner.invoke(main, ["read"])
    # close() must be called even when connect() raises KeyboardInterrupt
    mock_session.close.assert_called_once()
    assert result.exit_code != 0
```

---

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | File path validated before USB open (existing: T-04-12 decode-before-connect) |
| V6 Cryptography | no | — |

### Known Threat Patterns for CLI/Signal Handling

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Orphaned USB handle on signal | DoS (device unavailable) | try/finally session.close() — existing transport idempotency |
| Orphaned Playwright browser on signal | Resource leak | Python `with` block handles via __exit__ already |
| Path traversal in `qc push <path>` | Tampering | click.Path(exists=False) + file.read_bytes() — existing |

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `time.sleep()` for KeepAlive | `threading.Event.wait(0.200)` | Phase 1 | Interruptible; stop_event.set() wakes immediately |
| Bare `except Exception` swallowing | Typed exception hierarchy | Phase 1-4 | CLI can present user-friendly messages |
| Phase 4 split session lifecycle | Phase 5 unified try/finally | Phase 5 | SIGINT-safe teardown |

---

## Open Questions

1. **`read_live_grid` semantics: alias or distinct method?**
   - What we know: `write_preset()` calls it to check if slot is occupied (looks at `current.name`)
   - What's clear: `read_current_preset()` returns `BinaryPreset` and reads without side effects — this is exactly what's needed
   - Recommendation: alias (`return self.read_current_preset()`) — no behavior difference needed

2. **Should `qc build` Rich progress span the USB write phase?**
   - What we know: `write_preset()` sends one `GridMessage` per block with `time.sleep(0.1)` between each. For a typical 6-block preset this is ~600ms of sleeping.
   - Recommendation: Yes, include USB write in progress. Use `progress.update(task, description="Writing block N/M...")` if block count is known from the PresetGraph.

3. **Should `TimeoutError` from handshake be caught in all USB commands?**
   - What we know: `session.connect()` can raise `TimeoutError` if device is booting (PITFALLS.md Pitfall 13). Current CLI does not catch it.
   - Recommendation: Yes, add `except TimeoutError as exc: click.echo(str(exc), err=True)` in all three USB commands.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Project management | Yes | 0.12.0 | — |
| Python 3.12 (uv env) | Project runtime | Assumed yes | uv-managed | — |
| pytest | Test runner | Yes (pyproject.toml) | >=8 | — |
| rich | Progress display | Yes (pyproject.toml) | >=13.0 | — |
| Quad Cortex (USB) | Hardware gate | Manual check | — | Skip with `QC_HW=1` guard |

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `rich` >=13.0 is installed in the uv venv | Standard Stack | pip install error at import time — fix: `uv add rich` already in pyproject.toml |
| A2 | `sys.exit(130)` is the right exit code for SIGINT | Architecture Patterns | Minor: shells will still treat non-zero as error; cosmetic only |
| A3 | `rich.progress.Progress` with `transient=True` clears on completion | Architecture Patterns | If false, stale spinner remains; cosmetic only |
| A4 | `tone_director.generate()` takes 10–30s | Summary | If faster, rich progress is still harmless |

---

## Sources

### Primary (HIGH confidence)
- `src/qcai/session.py` (read in full) — `close()` idempotency, `read_live_grid` missing, `write_preset` structure
- `src/qcai/transport.py` (read in full) — `close()` guard (`if self._device_ref is not None:`), `open()` lifecycle
- `src/qcai/cli.py` (read in full) — all five commands, error handling structure, existing try/finally coverage
- `src/qcai/errors.py` (read in full) — exception hierarchy
- `pyproject.toml` (read in full) — declared deps, entry point, test config
- `.planning/REQUIREMENTS.md` — requirement IDs and check states
- `.planning/STATE.md` — decisions log, completed plans, project state
- `.planning/research/PITFALLS.md` — domain pitfalls 1, 2, 13 directly applicable
- `tests/test_cloud_push.py` (read in full) — established CliRunner + mock.patch pattern

### Secondary (MEDIUM confidence)
- Python language spec: `KeyboardInterrupt` raised by SIGINT in main thread [ASSUMED from training]
- Unix exit code 130 for SIGINT termination [ASSUMED from training]

---

## Metadata

**Confidence breakdown:**
- Bug identification (read_live_grid, SIGINT): HIGH — verified by reading source code
- Fix approach (try/finally, alias): HIGH — verified by reading close() safety in source
- Rich progress API: MEDIUM (ASSUMED — rich is not yet used in codebase; API is training knowledge)
- Test patterns: HIGH — verified from existing test_cloud_push.py CliRunner patterns

**Research date:** 2026-12-08
**Valid until:** 2026-12-38 (30 days — stable libraries, no moving targets)
