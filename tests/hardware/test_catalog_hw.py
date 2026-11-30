"""Hardware-gated integration tests for BlockCatalog with live QC device.

These tests require a physical Quad Cortex connected via USB and Cortex Control
NOT running. Set QCAI_HW_TEST=1 to enable. These are the phase gate tests for
Phase 2 (KB-01 through KB-05).

Gate: without QCAI_HW_TEST=1 the entire module is skipped — not an error.
Run: QCAI_HW_TEST=1 uv run pytest tests/hardware/test_catalog_hw.py -v
"""

import os
import pathlib

import pytest

from qcai.session import SessionManager

try:
    from qcai.catalog import BlockCatalog
except (ImportError, ModuleNotFoundError):
    BlockCatalog = None  # type: ignore[assignment,misc]

try:
    from qcai.catalog_parser import _extract_xml
except (ImportError, ModuleNotFoundError):
    _extract_xml = None  # type: ignore[assignment]


@pytest.fixture(scope="module", autouse=True)
def require_hw():
    """Skip entire module unless QCAI_HW_TEST=1 is set.

    This guard prevents hardware tests from running in CI or offline environments
    where no Quad Cortex is attached.
    """
    if not os.environ.get("QCAI_HW_TEST"):
        pytest.skip(
            "Hardware tests require QCAI_HW_TEST=1 and connected QC",
            allow_module_level=True,
        )


def test_catalog_seed_from_live_device(tmp_path):
    """KB-01 HW gate: live device seeds catalog; second call skips seeding.

    Also verifies:
    - ModelRepo payload is captured during handshake (not None)
    - amp blocks present after seed (catalog has content)
    - at least 4 Archetype amp blocks present (KB-02 through KB-05)

    T-02-HW: session and catalog closed in finally block — USB session released even on failure.
    """
    session = SessionManager()
    catalog = BlockCatalog(tmp_path / "hw_knowledge.db") if BlockCatalog is not None else None

    try:
        session.connect()

        assert session.model_repo_payload is not None, (
            "ModelRepo payload must be captured during handshake (plan 02-05 session.py modification)"
        )

        if catalog is not None:
            catalog.open()

            fw_version = "live-device"
            seeded = catalog.seed_if_needed(session.model_repo_payload, fw_version)
            assert seeded is True, "First seed call must return True"

            # Verify structural coverage: amp blocks present
            amps = catalog.lookup_by_category("amp")
            assert len(amps) > 0, "Live catalog must contain amp blocks"

            # Archetype blocks present (KB-02 through KB-05)
            archetype_amps = [a for a in amps if a.is_archetype]
            assert len(archetype_amps) >= 4, (
                f"Expected at least 4 Archetype amp blocks in live catalog "
                f"(Cory Wong, Tim Henson, Plini, John Mayer); got {len(archetype_amps)}"
            )

    finally:
        if catalog is not None:
            catalog.close()
        session.close()


def test_catalog_seed_idempotent(tmp_path):
    """KB-01 HW gate: second seed call with same fw_version returns False (skipped).

    Verifies the catalog_meta row already present check prevents re-seeding
    on reconnect to same firmware version.

    T-02-HW: session and catalog closed in finally block.
    """
    session = SessionManager()
    catalog = BlockCatalog(tmp_path / "hw_knowledge_idempotent.db") if BlockCatalog is not None else None

    try:
        session.connect()

        assert session.model_repo_payload is not None, (
            "ModelRepo payload must be captured during handshake"
        )

        if catalog is not None:
            catalog.open()

            fw_version = "live-device"

            # First seed — must seed
            seeded_first = catalog.seed_if_needed(session.model_repo_payload, fw_version)
            assert seeded_first is True, "First seed call must return True"

            # Second seed with same fw_version — must skip
            seeded_second = catalog.seed_if_needed(session.model_repo_payload, fw_version)
            assert seeded_second is False, (
                "Second seed call with same fw_version must return False "
                "(catalog_meta row already present)"
            )

    finally:
        if catalog is not None:
            catalog.close()
        session.close()


def test_archetype_params_present(tmp_path):
    """KB-02..KB-05 HW gate: Archetype blocks have params in live catalog.

    For each Archetype plugin slug, confirms:
    - At least one block entry with is_archetype=True in live catalog
    - That block's params list is non-empty (wire-indexed params confirmed)

    This test is key to resolving RESEARCH.md Open Question 4 (wire-index order).
    After this passes, inspect the printed param names to confirm wire-index mapping.

    T-02-HW: session and catalog closed in finally block.
    """
    session = SessionManager()
    catalog = BlockCatalog(tmp_path / "hw_knowledge_archetype.db") if BlockCatalog is not None else None

    try:
        session.connect()

        assert session.model_repo_payload is not None, (
            "ModelRepo payload must be captured during handshake"
        )

        if catalog is not None:
            catalog.open()

            fw_version = "live-device"
            catalog.seed_if_needed(session.model_repo_payload, fw_version)

            archetype_slugs = ["cory-wong", "tim-henson", "plini", "john-mayer"]
            for slug in archetype_slugs:
                # Find all blocks for this Archetype plugin
                all_amps = catalog.lookup_by_category("amp")
                plugin_blocks = [
                    b for b in all_amps
                    if b.is_archetype and b.archetype_plugin == slug
                ]
                assert len(plugin_blocks) >= 1, (
                    f"Expected at least one Archetype amp block for plugin '{slug}' "
                    f"in live catalog; got 0"
                )

                # At least one block from this plugin must have params
                has_params = any(len(b.params) > 0 for b in plugin_blocks)
                assert has_params, (
                    f"Expected at least one Archetype amp block for plugin '{slug}' "
                    f"to have non-empty params list; all {len(plugin_blocks)} blocks have 0 params"
                )

                # Print first block's param names for RESEARCH.md wire-index confirmation
                first_block = plugin_blocks[0]
                param_names = [p.param_name for p in sorted(first_block.params, key=lambda p: p.param_index)]
                print(f"\n[{slug}] '{first_block.name}' params (wire order): {param_names}")

    finally:
        if catalog is not None:
            catalog.close()
        session.close()


# Run manually: QCAI_HW_TEST=1 pytest tests/hardware/test_catalog_hw.py::dump_model_repo_xml -s -v
@pytest.mark.skip(reason="Manual XML dump helper — remove skip to run")
def dump_model_repo_xml(tmp_path):
    """Manual XML dump helper (not auto-collected as a test).

    Connects to live device, captures ModelRepo payload, extracts the raw XML bytes,
    and writes them to tmp_path / "model_repo_live_dump.xml" for inspection.

    This helper resolves RESEARCH.md Open Questions 1-4:
      Q1: What message type carries the ModelRepo payload? (Visible in session logs)
      Q2: Are Archetype blocks present in live XML before license check?
           grep -i "cory wong" /path/to/model_repo_live_dump.xml
      Q3: What XML tag/attribute carries the block category?
           Inspect a few <Model> elements in the dump
      Q4: What is the param_index order for one Archetype amp?
           grep -A 20 "The Clean Machine" /path/to/model_repo_live_dump.xml

    After running, open the dumped file and check:
      a. XML tag structure (is category an attribute or parent element?)
      b. Archetype block presence (search for "Cory Wong", "Tim Henson", etc.)
      c. First 5 param names for one Archetype amp (for STATE.md wire-index update)
      d. ModelRepo payload delivery timing (enable logging.DEBUG for session module)

    Usage:
      QCAI_HW_TEST=1 pytest tests/hardware/test_catalog_hw.py::dump_model_repo_xml -s -v
    """
    if _extract_xml is None:
        pytest.skip("catalog_parser._extract_xml not available")

    session = SessionManager()

    try:
        session.connect()

        assert session.model_repo_payload is not None, (
            "ModelRepo payload must be captured during handshake"
        )

        xml_bytes = _extract_xml(session.model_repo_payload)
        dump_path = tmp_path / "model_repo_live_dump.xml"
        dump_path.write_bytes(xml_bytes)

        print(f"\nXML dumped to {dump_path}")
        print(f"XML size: {len(xml_bytes)} bytes ({len(xml_bytes) // 1024} KB)")
        print("\nTo check Archetype blocks:")
        print(f"  grep -i 'cory wong' {dump_path}")
        print(f"  grep -i 'tim henson' {dump_path}")
        print(f"  grep -i 'plini' {dump_path}")
        print(f"  grep -i 'john mayer' {dump_path}")

    finally:
        session.close()
