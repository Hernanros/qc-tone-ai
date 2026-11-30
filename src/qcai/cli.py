"""CLI entry point for the QC Tone AI tool.

Registered as the `qc` command via [project.scripts] in pyproject.toml.

Errors go to stderr; data output (qc read block summary) goes to stdout.

D-03: DeviceLostError is caught here — surfaces clean error message to stderr
      and exits non-zero. No auto-reconnect.
D-05: _format_preset() is a pure function — no transport, no I/O, no session.
      Takes a PresetGraph, returns a human-readable string.
"""

import sys

import click

from qcai.codec import ProtobufCodec
from qcai.models import PresetGraph
from qcai.session import SessionManager
from qcai.transport import DeviceConflictError, DeviceNotFoundError, DeviceLostError


def _format_preset(graph: PresetGraph) -> str:
    """Format a PresetGraph as a human-readable block summary string (D-05).

    Pure function — no transport, no I/O, no session knowledge.
    Row numbers in output are 1-based (wire 0 → display 1).
    Block hashes shown as 0x{hash:08X}. Phase 1: no block name lookup (Phase 2).

    Args:
        graph: PresetGraph to format.

    Returns:
        Multi-line string with preset header, chain/block table, scenes, stomps.
    """
    lines = []

    # Line 1: Preset header
    lines.append(f'Preset: "{graph.name}"')

    # Line 2: Metadata — default scene label
    if graph.scene_labels and len(graph.scene_labels) > graph.default_scene:
        scene_label = graph.scene_labels[graph.default_scene] or str(graph.default_scene)
    else:
        scene_label = str(graph.default_scene)
    lines.append(
        f"Tempo: {graph.tempo} BPM | Vol: {graph.volume:.2f} | Default Scene: {scene_label}"
    )

    # Line 3: Horizontal rule
    lines.append("─" * 50)

    # Per-chain block table
    for chain in graph.chains:
        lines.append(
            f"Row {chain.row + 1} [IN: {chain.in_portid} → OUT: {chain.out_portid}]"
        )
        for block in chain.blocks:
            lines.append(
                f"  Col {block.column + 1}  block:0x{block.model_hash:08X}  [params: {len(block.params)}]"
            )

    # Blank line before scenes footer
    lines.append("")

    # Scenes footer — 8 scenes A-H
    scene_parts = []
    for i in range(8):
        label = ""
        if graph.scene_labels and i < len(graph.scene_labels):
            label = graph.scene_labels[i]
        scene_parts.append(f"{chr(65 + i)}:{label if label else '—'}")
    lines.append("Scenes: " + "  ".join(scene_parts))

    # Stomps line — only if assignments present
    if graph.stomp_assignments:
        stomp_parts = []
        for sa in graph.stomp_assignments:
            stomp_parts.append(f"{chr(65 + sa.stomp_index)}→row{sa.row}:col{sa.column}")
        lines.append("Stomps: " + " ".join(stomp_parts))

    return "\n".join(lines)


@click.group()
@click.version_option(version="0.1.0", prog_name="qc")
def main() -> None:
    """QC Tone AI — AI-powered tone builder for the Neural DSP Quad Cortex.

    Connect to your Quad Cortex over USB and build presets from natural
    language descriptions. Cortex Control must be quit before connecting.
    """


@main.command()
def read() -> None:
    """Read and display the current preset from the connected Quad Cortex.

    Prints a full human-readable block summary to stdout (D-05):
    preset header, per-chain block table (slot order, block hash, param count),
    scenes footer, and stomps if assigned.

    Errors are printed to stderr and the process exits non-zero.
    D-03: DeviceLostError prints clean message and exits non-zero.
    """
    session = SessionManager()

    try:
        session.connect()
    except DeviceConflictError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceNotFoundError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except DeviceLostError:
        # D-03: device disconnected during handshake
        click.echo("Device disconnected — reconnect your QC and retry.", err=True)
        sys.exit(1)
    except Exception as exc:
        click.echo(f"Unexpected error during connect: {exc}", err=True)
        sys.exit(1)

    # Post-connect block: always close the session, even if read fails (D-03)
    try:
        binary_preset = session.read_current_preset()
    except DeviceLostError:
        # D-03: device disconnected during preset read
        click.echo("Device disconnected — reconnect your QC and retry.", err=True)
        sys.exit(1)
    except TimeoutError as exc:
        click.echo(f"Device timeout: {exc}", err=True)
        sys.exit(1)
    except Exception as exc:
        click.echo(f"Unexpected error reading preset: {exc}", err=True)
        sys.exit(1)
    finally:
        # Always close the session — prevents leaving the USB session open (D-03)
        session.close()

    # Decode the binary preset into a PresetGraph
    try:
        graph = ProtobufCodec.decode(binary_preset)
    except Exception as exc:
        click.echo(f"Codec decode error: {exc}", err=True)
        sys.exit(1)

    # D-05: Full human-readable block summary (Plan 06).
    # Data goes to stdout per CLAUDE.md.
    click.echo(_format_preset(graph))
