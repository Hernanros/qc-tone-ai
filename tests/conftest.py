"""Shared pytest fixtures for the QC Tone AI test suite.

Fixtures here are available to all test modules. Hardware-dependent fixtures
are in tests/hardware/conftest.py and require a connected Quad Cortex device.
"""

import pytest


@pytest.fixture(scope="module")
def fake_binary_preset():
    """Realistic BinaryPreset fixture with known values for codec testing.

    Builds a Preset_pb2.BinaryPreset with:
    - name="Test Preset"
    - 2 chains, each with 3 models, each model with 2 params
    - Chain.row intentionally absent on first chain (tests absent-field handling)
    - Model.column intentionally absent on first model of each chain
    - Param.index intentionally absent on first param of each model
    - scene_labels = ["A","B","C","D","E","F","G","H"]
    - tempo = 120
    - volume = 0.8
    - layout_code_1 = [1, 2, 3]
    - layout_code_2 = [4, 5, 6]
    """
    from qcai.proto import Preset_pb2  # noqa: PLC0415

    bp = Preset_pb2.BinaryPreset()
    bp.name = "Test Preset"
    bp.tempo = 120
    bp.volume = 0.8
    bp.scene_labels.extend(["A", "B", "C", "D", "E", "F", "G", "H"])
    bp.layout_code_1.extend([1, 2, 3])
    bp.layout_code_2.extend([4, 5, 6])

    for chain_idx in range(2):
        chain = bp.chains.add()
        # Intentionally do NOT set chain.row on chain_idx 0 to test absent-field handling.
        # Set row on chain_idx 1 to test explicit row is preserved.
        if chain_idx == 1:
            chain.row = 1
        chain.in_portid = chain_idx
        chain.out_portid = chain_idx

        for model_idx in range(3):
            model = chain.models.add()
            model.hash = 0x1000 + chain_idx * 10 + model_idx
            # Intentionally do NOT set column on first model to test absent-field handling.
            # Set column on subsequent models.
            if model_idx > 0:
                model.column = model_idx

            for param_idx in range(2):
                param = model.params.add()
                # Intentionally do NOT set index on first param to test absent-field handling.
                # Set index on subsequent params.
                if param_idx > 0:
                    param.index = param_idx
                param.scene_mode = True
                # Add a float param_value for each param
                pv = param.param_values.add()
                pv.float_value = 0.1 * (param_idx + 1)

    return bp
