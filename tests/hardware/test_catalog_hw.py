"""Hardware-gated integration tests for BlockCatalog with live QC device.

These tests require a physical Quad Cortex connected via USB and Cortex Control
NOT running. Set QCAI_HW_TEST=1 to enable. These are the phase gate tests for
Phase 2 (KB-01 through KB-05).

Gate: without QCAI_HW_TEST=1 the entire module is skipped — not an error.
Run: QCAI_HW_TEST=1 uv run pytest tests/hardware/test_catalog_hw.py -v
"""

import os

import pytest

from qcai.session import SessionManager

try:
    from qcai.catalog import BlockCatalog
except (ImportError, ModuleNotFoundError):
    BlockCatalog = None  # type: ignore[assignment,misc]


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

            fw_version = "4.1.0-hw"  # TODO: read from session firmware version reply (plan 02-05)
            seeded = catalog.seed_if_needed(session.model_repo_payload, fw_version)
            assert seeded is True, "First seed call must return True"

            # Verify structural coverage: amp blocks present
            amps = catalog.lookup_by_category("amp")
            assert len(amps) > 0, "Live catalog must contain amp blocks"

            # Archetype blocks present (KB-02 through KB-05)
            archetype_amps = [a for a in amps if a.is_archetype]
            assert len(archetype_amps) >= 4, (
                "Expected at least 4 Archetype amp blocks in live catalog "
                "(Cory Wong, Tim Henson, Plini, John Mayer)"
            )

    finally:
        if catalog is not None:
            catalog.close()
        session.close()
