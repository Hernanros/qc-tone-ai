---
phase: 2
slug: knowledge-base
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-11-30
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/ -x -q --ignore=tests/hardware` |
| **Full suite command** | `uv run pytest tests/ -x -q` |
| **Estimated runtime** | ~5 seconds (offline) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/ -x -q --ignore=tests/hardware`
- **After every plan wave:** Run `uv run pytest tests/ -x -q --ignore=tests/hardware`
- **Before `/gsd:verify-work`:** Full suite (including hardware gate if device available) must be green
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-W0-01 | 02-01 | 0 | KB-01..06 | — | N/A | wave0 | `uv run pytest tests/test_catalog.py -x` | ❌ W0 | ⬜ pending |
| 02-W0-02 | 02-01 | 0 | KB-01 | — | N/A | wave0 | `uv run pytest tests/test_catalog_parser.py -x` | ❌ W0 | ⬜ pending |
| 02-W0-03 | 02-01 | 0 | KB-06 | — | N/A | wave0 | `uv run pytest tests/test_artists.py -x` | ❌ W0 | ⬜ pending |
| 02-KB-01 | 02-01 | 1 | KB-01 | T-02-01 | XML from device treated as untrusted bytes; malformed XML caught | unit | `uv run pytest tests/test_catalog_parser.py::test_clone_resolution -x` | ❌ W0 | ⬜ pending |
| 02-KB-01b | 02-01 | 1 | KB-01 | T-02-02 | Parameterized queries; no string formatting | unit | `uv run pytest tests/test_catalog_parser.py::test_symbolic_bounds_stored_as_null -x` | ❌ W0 | ⬜ pending |
| 02-KB-01c | 02-02 | 1 | KB-01 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_seed_idempotent -x` | ❌ W0 | ⬜ pending |
| 02-KB-01d | 02-02 | 1 | KB-01 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_lookup_by_category_amp -x` | ❌ W0 | ⬜ pending |
| 02-KB-02 | 02-03 | 2 | KB-02 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_archetype_cory_wong -x` | ❌ W0 | ⬜ pending |
| 02-KB-03 | 02-03 | 2 | KB-03 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_archetype_tim_henson -x` | ❌ W0 | ⬜ pending |
| 02-KB-04 | 02-03 | 2 | KB-04 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_archetype_plini -x` | ❌ W0 | ⬜ pending |
| 02-KB-05 | 02-03 | 2 | KB-05 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_archetype_john_mayer -x` | ❌ W0 | ⬜ pending |
| 02-KB-05b | 02-03 | 2 | KB-05 | — | N/A | unit | `uv run pytest tests/test_catalog.py::test_lookup_missing_hash_raises -x` | ❌ W0 | ⬜ pending |
| 02-KB-06 | 02-04 | 2 | KB-06 | — | N/A | unit | `uv run pytest tests/test_artists.py::test_artist_profile_coverage -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_catalog.py` — stubs for KB-01 through KB-05 (seed idempotency, lookup_by_category, Archetype presence, missing-hash error)
- [ ] `tests/test_catalog_parser.py` — stubs for XML parsing, clone resolution, symbolic bounds as NULL
- [ ] `tests/test_artists.py` — stub for KB-06 (15 profiles, 5 categories present)
- [ ] `tests/fixtures/model_repo_mini.xml` — 10-entry synthetic ModelRepo.xml with all block categories + 4 Archetype entries
- [ ] `src/qcai/errors.py` — `BlockNotFoundError`, `ArtistNotFoundError` (new typed errors)
- [ ] `tests/hardware/test_catalog_hw.py` — hardware-gated catalog seed test (`QCAI_HW_TEST=1`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Archetype wire-index order matches live device | KB-02–05 | Cannot be confirmed without live XML dump | During execution, dump live ModelRepo.xml and grep for Archetype blocks; confirm param_index order matches research doc assumptions |
| ModelRepo payload arrives during handshake settle | KB-01 | Timing-dependent; assumed from pyquadcortex PRs | Add debug logging to RX queue during 2s settle; confirm message type received |

---

## Threat Model

| Threat | STRIDE | Mitigation |
|--------|--------|------------|
| T-02-01: Malformed XML from device | Tampering | Wrap `ET.fromstring()` in `try/except ET.ParseError`; raise `CatalogParseError` |
| T-02-02: SQL injection via block name strings | Tampering | Parameterized queries only: `cursor.execute(sql, (val,))` — never f-string SQL |
| T-02-03: Oversized payload | Denial of Service | Warn and reject if payload > 2 MB before parsing (known-good = 556 KB) |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
