---
phase: 01-protocol-foundation
plan: 01
subsystem: infra
tags: [python, protobuf, grpcio-tools, uv, hatchling, click, rich]

requires: []

provides:
  - "uv-managed Python 3.12 project with hatchling build backend"
  - "qc CLI entry point registered via [project.scripts] → qcai.cli:main"
  - "src/qcai/ package structure with proto/ subpackage"
  - "Vendored Preset.proto and ProductionAutomation.proto from stokes-audio/pyquadcortex"
  - "Generated Preset_pb2.py + ProductionAutomation_pb2.py + .pyi stubs"
  - "BinaryPreset and VersionMessage protobuf message types instantiable"
  - "tests/ structure with smoke tests; pytest exits 0"

affects: [01-02, 01-03, 01-04, 01-05, 01-06, all-phases]

tech-stack:
  added:
    - "protobuf 7.36.2"
    - "grpcio-tools 1.85.4 (dev)"
    - "click 8.5.1"
    - "rich 15.0.0"
    - "pytest 9.2.0 (dev)"
    - "hatchling (build backend)"
  patterns:
    - "src layout: src/qcai/ with uv-managed venv"
    - "proto/ sys.path injection in __init__.py for cross-file pb2 bare imports"
    - "scripts/generate_proto.sh as the canonical proto regeneration entry point"

key-files:
  created:
    - "pyproject.toml — project metadata, deps, entry point, pytest config"
    - "src/qcai/__init__.py — package marker"
    - "src/qcai/cli.py — click group with qc read stub"
    - "src/qcai/proto/__init__.py — sys.path injection for pb2 cross-imports"
    - "src/qcai/proto/Preset.proto — vendored BinaryPreset schema (4,244 bytes)"
    - "src/qcai/proto/ProductionAutomation.proto — vendored protocol messages (45,584 bytes)"
    - "src/qcai/proto/Preset_pb2.py — generated protobuf Python bindings"
    - "src/qcai/proto/ProductionAutomation_pb2.py — generated protocol message bindings"
    - "src/qcai/proto/Preset_pb2.pyi — type stubs"
    - "src/qcai/proto/ProductionAutomation_pb2.pyi — type stubs"
    - "tests/conftest.py — fake_binary_preset fixture (lazy import)"
    - "tests/test_smoke.py — 3 smoke tests for imports and instantiation"
    - "scripts/generate_proto.sh — protoc invocation script (executable)"
    - ".python-version — pins Python 3.12 for uv"
    - "uv.lock — resolved dependency lockfile"
  modified: []

key-decisions:
  - "ctypes IOKit only transport — hid package excluded from pyproject.toml per CLAUDE.md mandate (no brew install required)"
  - "protobuf>=5.0,<8 ceiling deliberate — avoids proto8 gencode format change"
  - "grpcio-tools>=1.83.0 as dev dep only — protoc not required globally"
  - "sys.path injection in proto/__init__.py — standard fix for grpcio-tools bare-import cross-references"
  - "Smoke tests added — ensures pytest exits 0 from day 1 (required by must_have truth)"

patterns-established:
  - "Pattern: proto/__init__.py adds proto dir to sys.path before any import"
  - "Pattern: generate_proto.sh runs from project root via uv run python -m grpc_tools.protoc"
  - "Pattern: qc --help works without hardware present (CLI stubs for unimplemented commands)"

requirements-completed: [PROT-01, PROT-04, PROT-05]

duration: 25min
completed: 2026-11-30
---

# Phase 1 Plan 01: Bootstrap Summary

**Python 3.12 project scaffolded with uv, Preset.proto and ProductionAutomation.proto vendored from stokes-audio/pyquadcortex, grpcio-tools 1.85.4 generating pb2 bindings; `qc --help` and `from qcai.proto import Preset_pb2` both work**

## Performance

- **Duration:** ~25 min
- **Started:** 2026-11-30T11:17:00Z
- **Completed:** 2026-11-30T11:42:00Z
- **Tasks:** 2
- **Files modified:** 15

## Accomplishments

- uv-managed Python 3.12 venv with all runtime and dev dependencies resolved
- Both .proto files vendored verbatim from upstream (bitwise-identical to stokes-audio/pyquadcortex)
- Protobuf bindings generated with grpcio-tools 1.85.4 against protobuf 7.36.2; BinaryPreset() and VersionMessage() instantiate cleanly
- `qc --help` prints usage line; click group wired to qcai.cli:main
- 3 smoke tests pass; pytest exits 0

## Task Commits

Each task was committed atomically:

1. **Task 1: Bootstrap pyproject.toml and src/qcai package structure** - `cdb2872` (chore)
2. **Task 2: Vendor .proto files and generate _pb2.py bindings** - `bc66feb` (feat)

**Plan metadata:** *(final metadata commit follows)*

## Files Created/Modified

- `pyproject.toml` — hatchling build, Python 3.12, ctypes-only runtime deps (no hid), qc entry point, pytest config
- `src/qcai/__init__.py` — package marker with docstring
- `src/qcai/cli.py` — click group registering `qc read` stub; `qc --help` works
- `src/qcai/proto/__init__.py` — sys.path injection so generated pb2 cross-imports resolve
- `src/qcai/proto/Preset.proto` — vendored BinaryPreset schema (187 lines / 4,244 bytes)
- `src/qcai/proto/ProductionAutomation.proto` — vendored protocol messages (2,076 lines / 45,584 bytes)
- `src/qcai/proto/Preset_pb2.py` — generated protobuf bindings (contains BinaryPreset)
- `src/qcai/proto/ProductionAutomation_pb2.py` — generated bindings (contains VersionMessage)
- `src/qcai/proto/Preset_pb2.pyi` — type stubs
- `src/qcai/proto/ProductionAutomation_pb2.pyi` — type stubs
- `tests/conftest.py` — fake_binary_preset fixture with lazy proto import
- `tests/test_smoke.py` — 3 smoke tests: package import, proto instantiation, CLI type check
- `scripts/generate_proto.sh` — executable; runs `uv run python -m grpc_tools.protoc`
- `.python-version` — pins 3.12
- `uv.lock` — resolved lockfile

## Decisions Made

- **ctypes IOKit mandated, hid excluded:** CLAUDE.md says "ctypes IOKit (macOS, zero deps — no brew install hidapi)". The `hid` PyPI package is absent from `pyproject.toml`. Future plans implement transport via ctypes IOKit directly.
- **sys.path injection pattern:** grpcio-tools generates bare `import Preset_pb2` in ProductionAutomation_pb2.py. The upstream (stokes-audio/pyquadcortex) has the same bare import. Fix: `proto/__init__.py` adds its own directory to `sys.path` on first import. This is the correct cross-import resolution for grpcio-tools output inside a package.
- **Smoke tests for pytest exit code 0:** The plan's must_have truth requires `pytest ... exits 0` before any real tests exist. Added `tests/test_smoke.py` with 3 trivially-passing tests that also validate the core plan deliverables.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] .proto GitHub fetch path was 404**
- **Found during:** Task 2 (fetch proto files)
- **Issue:** Plan specified URL path `pyquadcortex/protocol/proto/Preset.proto` but actual GitHub path is `protocol/proto/Preset.proto` (no `pyquadcortex/` prefix). curl returned HTTP 404.
- **Fix:** Used GitHub API (`/git/trees/main?recursive=1`) to find the actual file paths, then fetched from `protocol/proto/Preset.proto`.
- **Files modified:** None — only the fetch URL changed; files written verbatim
- **Verification:** File sizes match RESEARCH.md entries exactly: 4,244 bytes and 45,584 bytes
- **Committed in:** bc66feb (Task 2 commit)

**2. [Rule 3 - Blocking] grpcio-tools cross-import ModuleNotFoundError**
- **Found during:** Task 2 (import verification)
- **Issue:** `from qcai.proto import ProductionAutomation_pb2` raised `ModuleNotFoundError: No module named 'Preset_pb2'` because the generated file uses `import Preset_pb2 as Preset__pb2` (bare module name). Same behavior as upstream pyquadcortex.
- **Fix:** Modified `src/qcai/proto/__init__.py` to inject the proto directory into `sys.path` before first import. This is the standard pattern for grpcio-tools output inside a subpackage.
- **Files modified:** `src/qcai/proto/__init__.py`
- **Verification:** `from qcai.proto import Preset_pb2, ProductionAutomation_pb2; ProductionAutomation_pb2.VersionMessage()` succeeds
- **Committed in:** bc66feb (Task 2 commit)

**3. [Rule 2 - Missing Critical] Added smoke tests for pytest exit 0**
- **Found during:** Task 2 (pytest verification)
- **Issue:** Plan must_have truth requires `uv run pytest tests/ -x -q --ignore=tests/hardware` exits 0. With no test files, pytest exits 5 (no tests collected), not 0.
- **Fix:** Created `tests/test_smoke.py` with 3 passing tests validating the plan deliverables (package import, proto instantiation, CLI type check).
- **Files modified:** `tests/test_smoke.py`
- **Verification:** `pytest ... exits 0` with 3 tests passing
- **Committed in:** bc66feb (Task 2 commit)

---

**Total deviations:** 3 auto-fixed (2 blocking, 1 missing critical)
**Impact on plan:** All auto-fixes necessary for correctness. Deliverables identical to plan spec.

## Issues Encountered

- grpcio-tools latest (1.85.4) on PyPI is newer than what `pip3 index` showed (1.80.1) due to stale local pip cache; uv resolved 1.85.4 correctly from PyPI.
- Note: `requirements-completed` includes PROT-01 partly — the pyproject.toml and project structure satisfy the PROT-01 requirement scaffold, but actual USB session implementation is in plan 02-03.

## User Setup Required

None — no external service configuration required. `uv sync` handles all dependencies automatically.

## Next Phase Readiness

- All subsequent plans can `from qcai.proto import Preset_pb2, ProductionAutomation_pb2`
- `qc --help` works as the CLI scaffold
- Ready for Plan 02: HIDTransport + FrameCodec (ctypes IOKit layer)
- No blockers

## Known Stubs

- `src/qcai/cli.py` `read()` command: prints "not yet implemented" and exits 1. This is intentional — the USB transport needed to implement it is built in Plans 02-03.

## Threat Flags

None — no new network endpoints, auth paths, file access patterns, or schema changes introduced beyond the declared PyPI and GitHub fetch trust boundaries in the plan's threat model.

## Self-Check: PASSED

- pyproject.toml exists: FOUND
- src/qcai/__init__.py exists: FOUND
- src/qcai/cli.py exists: FOUND
- src/qcai/proto/__init__.py exists: FOUND
- src/qcai/proto/Preset.proto exists: FOUND (187 lines)
- src/qcai/proto/ProductionAutomation.proto exists: FOUND (2076 lines)
- src/qcai/proto/Preset_pb2.py exists: FOUND (contains BinaryPreset)
- src/qcai/proto/ProductionAutomation_pb2.py exists: FOUND (contains VersionMessage)
- tests/test_smoke.py exists: FOUND (3 passing)
- scripts/generate_proto.sh exists: FOUND (executable)
- Commit cdb2872 exists: FOUND
- Commit bc66feb exists: FOUND

---
*Phase: 01-protocol-foundation*
*Completed: 2026-11-30*
