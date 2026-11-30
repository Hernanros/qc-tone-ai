"""CLI entry point for the QC Tone AI tool.

Registered as the `qc` command via [project.scripts] in pyproject.toml.
"""

import click
import sys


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

    Prints a human-readable block summary (signal chain, block names,
    key parameters) to stdout. No file is saved automatically.
    Use --out in a future version for file export.
    """
    click.echo("qc read: not yet implemented (Phase 1 plan 02+)", err=False)
    sys.exit(1)
