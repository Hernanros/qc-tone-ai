"""Smoke tests for the qcai package skeleton.

These tests confirm the package is importable and the proto bindings are
generated correctly. Actual protocol tests are added in later plans (02-06).
"""


def test_qcai_importable() -> None:
    """qcai package imports without errors."""
    import qcai  # noqa: F401


def test_proto_bindings_importable() -> None:
    """Proto generated bindings import and core message types are instantiable."""
    from qcai.proto import Preset_pb2, ProductionAutomation_pb2

    bp = Preset_pb2.BinaryPreset()
    assert bp is not None

    vm = ProductionAutomation_pb2.VersionMessage()
    assert vm is not None


def test_cli_entrypoint_importable() -> None:
    """CLI module imports without error; main() is a click command group."""
    from qcai.cli import main
    import click

    assert isinstance(main, click.Group)
