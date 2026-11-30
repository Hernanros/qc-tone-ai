"""Shared pytest fixtures for the QC Tone AI test suite.

Fixtures here are available to all test modules. Hardware-dependent fixtures
are in tests/hardware/conftest.py and require a connected Quad Cortex device.
"""

import pytest


@pytest.fixture
def fake_binary_preset():
    """Placeholder fixture for a BinaryPreset protobuf object.

    Returns a freshly instantiated BinaryPreset with default field values.
    Will be populated with a realistic fixture in Plan 06 (codec tests).

    Lazy import guards conftest from failing if proto generation has not yet run.
    """
    from qcai.proto import Preset_pb2  # noqa: PLC0415

    return Preset_pb2.BinaryPreset()
