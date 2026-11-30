"""CLI entry point for the QC Tone AI tool.

Registered as the `qc` command via [project.scripts] in pyproject.toml.

Errors go to stderr; data output (qc read block summary) goes to stdout.

D-03: DeviceLostError is caught here — surfaces clean error message to stderr
      and exits non-zero. No auto-reconnect.
"""

import sys

import click

from qcai.codec import ProtobufCodec
from qcai.session import SessionManager
from qcai.transport import DeviceConflictError, DeviceNotFoundError, DeviceLostError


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

    Prints a one-line skeleton summary to stdout (Plan 02 skeleton output).
    Full human-readable block summary formatter is added in Plan 06.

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

    # Skeleton one-line output (Plan 02).
    # Full human-readable block summary formatter is added in Plan 06.
    total_blocks = sum(len(c.blocks) for c in graph.chains)
    click.echo(
        f'Preset: "{graph.name}" | {len(graph.chains)} chains | {total_blocks} blocks'
    )
