"""CLI entry point for the QC Tone AI tool.

Registered as the `qc` command via [project.scripts] in pyproject.toml.

Errors go to stderr; data output (qc read block summary) goes to stdout.

D-03: DeviceLostError is caught here — surfaces clean error message to stderr
      and exits non-zero. No auto-reconnect.
D-05: _format_preset() is a pure function — no transport, no I/O, no session.
      Takes a PresetGraph, returns a human-readable string.
D-07: qc build pushes immediately — no interactive gate.
D-08: qc build prints preset name, slot, signal chain, and all 8 scene names.
"""

import json
import os
import pathlib
import sys

import click
from rich.progress import Progress, SpinnerColumn, TextColumn

# Load .env from project root if present (dev convenience — never required in prod)
_ENV_FILE = pathlib.Path(__file__).parent.parent.parent / ".env"
if _ENV_FILE.exists():
    for _line in _ENV_FILE.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            if _k.strip():
                os.environ.setdefault(_k.strip(), _v.strip())

from qcai.cloud_library import CloudLibrary
from qcai.ai_banks import AIBankManager
from qcai.artists import ArtistProfiles
from qcai.block_planner import BlockPlanner
from qcai.catalog import BlockCatalog
from qcai.cloud_browser import CloudBrowser
from qcai.codec import ProtobufCodec
from qcai.errors import GenerationError, ValidationError, NoAvailableSlotError, SlotOccupiedError, CloudError, SelectorDriftError
from qcai.models import PresetGraph
from qcai.session import SessionManager
from qcai.tone_director import ToneDirector
from qcai.transport import DeviceConflictError, DeviceNotFoundError, DeviceLostError


# ---------------------------------------------------------------------------
# Default paths
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = pathlib.Path.home() / ".qcai" / "knowledge.db"
_DEFAULT_STATE_FILE = pathlib.Path.home() / ".qcai" / "banks.json"
_LAST_SEARCH_FILE = pathlib.Path.home() / ".qcai" / "last_search.json"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_catalog(db_path: pathlib.Path | None = None) -> BlockCatalog:
    """Load and open the BlockCatalog from the default database path.

    Args:
        db_path: Optional explicit path override. Uses _DEFAULT_DB_PATH if None.

    Returns:
        An opened BlockCatalog instance.
    """
    path = db_path if db_path is not None else _DEFAULT_DB_PATH
    catalog = BlockCatalog(path)
    catalog.open()
    return catalog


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

    # Bypass map — show which blocks are off per scene
    bypass_rows = graph.bypass_state.rows
    if bypass_rows:
        lines.append("")
        lines.append("Bypass per scene (block columns that are OFF):")
        for scene_idx in range(8):
            scene_letter = chr(65 + scene_idx)
            label = graph.scene_labels[scene_idx] if scene_idx < len(graph.scene_labels) else "?"
            off_cols = []
            for row_key, cols in sorted(bypass_rows.items()):
                for col_key, bools in sorted(cols.items()):
                    if scene_idx < len(bools) and bools[scene_idx]:
                        off_cols.append(f"col{col_key}")
            status = "OFF: " + ", ".join(off_cols) if off_cols else "all on"
            lines.append(f"  {scene_letter} ({label}): {status}")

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
@click.argument("description")
@click.option("--artist", default=None, help="Artist name to match (partial, case-insensitive).")
@click.option(
    "--state-file",
    "state_file",
    default=str(_DEFAULT_STATE_FILE),
    show_default=True,
    help="Path to AI banks JSON state file.",
)
@click.option(
    "--slot",
    "slot_override",
    default=None,
    type=click.IntRange(1, 255),
    help="Force a specific device slot (1-255). Must be untracked by the state file.",
)
def build(description: str, artist: str | None, state_file: str, slot_override: int | None) -> None:
    """Generate and push a preset from a natural-language DESCRIPTION.

    Runs the full generation pipeline — immediate push, no interactive gate (D-07):
      1. Optionally resolves an --artist profile from the local catalog.
      2. Calls ToneDirector.generate() with up to 3 retries (T-03-08).
      3. Calls BlockPlanner.assemble() to hash-validate and build the PresetGraph.
      4. Allocates the next free slot in Banks G or H via AIBankManager.
      5. Writes the preset to the connected Quad Cortex immediately.
      6. Marks the slot as used in the state file.

    Prints a D-08 block summary to stdout on success:
      - Preset name
      - Slot number and bank (G or H)
      - Signal chain (block names, left to right by column)
      - All 8 scene names

    Errors from any step are printed to stderr; exit code is non-zero.
    Banks state is never modified if any step before mark_used fails (T-03-13).

    Cortex Control must be quit before connecting (USB session exclusivity).
    """
    # --- Step 1: Load catalog ---
    catalog = _load_catalog()

    # --- Step 2: Resolve artist profile (--artist flag) ---
    artist_profile = None
    if artist:
        # ArtistProfiles needs a db path; use the same knowledge.db
        profiles = ArtistProfiles(_DEFAULT_DB_PATH)
        profiles.open()
        try:
            matches = profiles.search_by_name(artist)
            if matches:
                artist_profile = matches[0]
        finally:
            profiles.close()

    # --- Steps 3-9: Generation pipeline ---
    planner = BlockPlanner(catalog)
    bank_mgr = AIBankManager(state_file)
    tone_director = ToneDirector()

    # Outer SIGINT-safe lifecycle: session may not be opened yet during generation.
    # The outer finally is idempotent — only releases the handle if session was created.
    # catalog is always closed in finally regardless of success/error/SIGINT (WR-01).
    session = None
    try:
        # Step 5: Generate + assemble inside a transient spinner (D progress criterion).
        # Errors are captured and re-raised AFTER the spinner exits (Pitfall 3 —
        # never call sys.exit() while the Progress spinner is live).
        gen_error = None
        val_error = None
        spec = None
        graph = None

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            transient=True,
        ) as progress:
            task = progress.add_task("Generating preset...", total=None)
            try:
                spec = tone_director.generate(
                    description, catalog, planner, artist_profile=artist_profile
                )
            except GenerationError as exc:
                gen_error = exc

            progress.update(task, description="Assembling blocks...")
            if gen_error is None:
                try:
                    graph = planner.assemble(spec)
                except ValidationError as exc:
                    val_error = exc

        # Handle generation/validation errors after spinner has closed (Pitfall 3)
        if gen_error is not None:
            click.echo(str(gen_error), err=True)
            if gen_error.last_attempt_errors:
                click.echo("Per-attempt errors:", err=True)
                for i, err in enumerate(gen_error.last_attempt_errors, 1):
                    click.echo(f"  [{i}] {err}", err=True)
            sys.exit(1)
        if val_error is not None:
            click.echo(str(val_error), err=True)
            sys.exit(1)

        # Step 7: Resolve target slot
        if slot_override is not None:
            if bank_mgr.is_used(slot_override):
                click.echo(
                    f"Slot {slot_override} is already tracked in the state file. "
                    f"Use a different slot or clear the state file.",
                    err=True,
                )
                sys.exit(1)
            slot = slot_override
        else:
            try:
                slot = bank_mgr.next_available_slot()
            except NoAvailableSlotError:
                # State file thinks all 16 slots are used, but the device may have
                # free slots (user deleted presets via Cortex Control). Reset
                # local tracking and start over from Bank 31A. The SlotOccupiedError
                # guard in write_preset protects against overwriting real presets.
                click.echo("Slot tracking reset — restarting from Bank 31A.", err=True)
                bank_mgr.reset_state()
                slot = bank_mgr.next_available_slot()

        # Step 8: Connect USB session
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
            click.echo("Device disconnected — reconnect your QC and retry.", err=True)
            sys.exit(1)
        except TimeoutError as exc:
            click.echo(f"Device timeout during connect: {exc}", err=True)
            sys.exit(1)

        # Step 9: Write preset to device. If the slot is physically occupied on
        # the device (preset exists despite our state saying it's free), advance
        # to the next tracked-free slot and retry — up to 16 attempts.
        for _attempt in range(16):
            try:
                session.write_preset(graph, slot=slot)
                break
            except SlotOccupiedError:
                bank_mgr.mark_used(slot, "<occupied>")
                try:
                    slot = bank_mgr.next_available_slot()
                except NoAvailableSlotError:
                    click.echo(
                        "All 16 AI preset slots are occupied on the device. "
                        "Delete an AI preset in Cortex Control to free a slot.",
                        err=True,
                    )
                    sys.exit(1)
            except (DeviceLostError, ValueError, TimeoutError) as exc:
                click.echo(str(exc), err=True)
                sys.exit(1)

    except KeyboardInterrupt:
        click.echo("\nInterrupted — releasing USB session.", err=True)
        sys.exit(130)
    finally:
        # Only close the USB session here — keep catalog open for the display
        # and readback that run after this try/finally block.
        if session is not None:
            session.close()

    # Mark slot used ONLY after write_preset succeeds (T-03-13).
    # Runs after the outer try/finally — not reached on any error or Ctrl+C path.
    bank_mgr.mark_used(slot, graph.name)

    # --- D-08: Print block summary to stdout ---
    # Line 1: Preset name
    click.echo(f"Preset: {graph.name}")

    # Line 2: Slot in user-facing bank notation: Bank N, Preset A-H
    bank_num = (slot // 8) + 1
    preset_letter = chr(65 + slot % 8)
    click.echo(f"Slot: {slot} (Bank {bank_num}{preset_letter})")

    # Line 3: Signal chain — block names from catalog, sorted by column
    all_blocks = []
    for chain in graph.chains:
        all_blocks.extend(chain.blocks)
    all_blocks_sorted = sorted(all_blocks, key=lambda b: b.column)
    block_names = []
    for block in all_blocks_sorted:
        try:
            entry = catalog.lookup_by_hash(block.model_hash)
            block_names.append(entry.name)
        except Exception:
            block_names.append(f"0x{block.model_hash:08X}")
    click.echo(f"Signal chain: {', '.join(block_names)}")

    # Line 4: Scene names + per-scene bypass summary
    scene_names = [scene.name for scene in spec.scene_config]
    click.echo(f"Scenes: {', '.join(scene_names)}")

    # Line 5: What each scene does (bypass state summary)
    bypass_rows = graph.bypass_state.rows
    if bypass_rows:
        click.echo("")
        click.echo("Scene bypass map (what changes per scene):")
        # Collect block names by column
        col_names: dict[int, str] = {}
        for chain in graph.chains:
            for block in chain.blocks:
                try:
                    entry = catalog.lookup_by_hash(block.model_hash)
                    col_names[block.column] = entry.name
                except Exception:
                    col_names[block.column] = f"col{block.column}"
        # For each scene (0-7), list which blocks are bypassed (off)
        for scene_idx in range(8):
            scene_letter = chr(65 + scene_idx)
            scene_name = scene_names[scene_idx] if scene_idx < len(scene_names) else "?"
            off_blocks = []
            for row_key, cols in sorted(bypass_rows.items()):
                for col_key, bools in sorted(cols.items()):
                    if scene_idx < len(bools) and bools[scene_idx]:
                        off_blocks.append(col_names.get(col_key, f"col{col_key}"))
            status = f"OFF: {', '.join(off_blocks)}" if off_blocks else "all blocks on"
            click.echo(f"  {scene_letter} ({scene_name}): {status}")
        click.echo("")
        click.echo("On your QC: press SCENES (bottom-right footswitch row) to enter Scene Mode,")
        click.echo("then stomp A–H to switch scenes.")

    # Line 6: Read back from device and confirm bypass survived the write.
    # write_preset() navigates to the slot and leaves it active, so
    # read_current_preset() on a fresh session reads exactly what we pushed.
    click.echo("")
    click.echo("Verifying bypass on device…")
    verify_session = None
    try:
        verify_session = SessionManager()
        verify_session.connect()
        raw_back = verify_session.read_current_preset()
        from qcai.codec import ProtobufCodec
        graph_back = ProtobufCodec.decode(raw_back)
        back_rows = graph_back.bypass_state.rows
        if back_rows:
            n_blocks = sum(len(c) for c in back_rows.values())
            click.echo(f"  ✓ Bypass confirmed on device ({n_blocks} blocks)")
            click.echo(f"  Scene labels: {graph_back.scene_labels}")
            click.echo(f"  Scene colors: {graph_back.scene_colors}")
        else:
            click.echo("  ✗ No bypass state on device — QC stripped scene data.")
            click.echo("    Try: qc read   (to inspect what the QC actually stored)")
    except Exception as exc:
        click.echo(f"  Readback skipped: {exc}")
    finally:
        if verify_session is not None:
            verify_session.close()
        catalog.close()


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
    # Outer SIGINT-safe lifecycle: outer try/except KeyboardInterrupt/finally ensures
    # the USB handle is released exactly once on success, error, timeout, or Ctrl+C (T-05-06).
    try:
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
        except TimeoutError as exc:
            click.echo(f"Device timeout during connect: {exc}", err=True)
            sys.exit(1)
        except Exception as exc:
            click.echo(f"Unexpected error during connect: {exc}", err=True)
            sys.exit(1)

        # Post-connect block — no inner finally; outer finally handles cleanup (D-03)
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

    except KeyboardInterrupt:
        click.echo("\nInterrupted — releasing USB session.", err=True)
        sys.exit(130)
    finally:
        # Outer finally always releases the USB handle (T-05-06, T-05-07).
        session.close()

    # Decode the binary preset into a PresetGraph (D-05 — session already closed)
    try:
        graph = ProtobufCodec.decode(binary_preset)
    except Exception as exc:
        click.echo(f"Codec decode error: {exc}", err=True)
        sys.exit(1)

    # D-05: Full human-readable block summary (Plan 06).
    # Data goes to stdout per CLAUDE.md.
    click.echo(_format_preset(graph))


@main.command()
@click.argument("query")
def search(query: str) -> None:
    """Search Cortex Cloud for presets and captures by QUERY.

    Displays 5 results by default: name, author, stars, type, and description
    per item. Each result is numbered for use with `qc download <index>` (D-07).

    First run opens a visible browser for Cortex Cloud login. Subsequent runs
    reuse the saved session (~/.qcai/cloud_session.json).
    """
    try:
        with CloudBrowser() as browser:
            results = browser.search(query, limit=5)
    except SelectorDriftError as exc:
        click.echo(str(exc), err=True)
        click.echo(
            "Run with --help to report this; cloud_browser.py may need a selector update.",
            err=True,
        )
        sys.exit(1)
    except CloudError as exc:
        click.echo(f"Cloud error: {exc}", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        # T-05-09: CloudBrowser.__exit__ closes the browser via the with-statement;
        # exit 130 (SIGINT convention) after a friendly message.
        click.echo("\nInterrupted.", err=True)
        sys.exit(130)
    except Exception as exc:
        click.echo(f"Unexpected error: {exc}", err=True)
        sys.exit(1)

    if not results:
        click.echo("No results found.")
        sys.exit(0)

    # Data goes to stdout (CLAUDE.md contract — no err=True)
    for i, result in enumerate(results):
        click.echo(f"[{i + 1}] {result.name}  —  {result.author}  |  {result.item_type}")
        if result.description:
            click.echo(f"     Stars: {result.stars}  |  {result.description}")
        else:
            click.echo(f"     Stars: {result.stars}")

    # Persist search results atomically for `qc download <index>` (D-06)
    serialized_results = [
        {
            "index": i + 1,
            "id": r.id,
            "name": r.name,
            "author": r.author,
            "item_type": r.item_type,
            "stars": r.stars,
            "description": r.description,
        }
        for i, r in enumerate(results)
    ]
    payload = {"query": query, "results": serialized_results}
    # Atomic write via tmp + os.replace (mirrors ai_banks.py _save_state pattern)
    _LAST_SEARCH_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = _LAST_SEARCH_FILE.with_suffix(".tmp")
    try:
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(str(tmp_path), str(_LAST_SEARCH_FILE))
    except Exception:
        tmp_path.unlink(missing_ok=True)


@main.command()
@click.argument("file_path", type=click.Path(exists=False, dir_okay=False, path_type=pathlib.Path))
@click.option(
    "--slot",
    "slot",
    required=True,
    type=click.IntRange(1, 255),
    help="Device slot to write to (1-255). No default — always specify explicitly.",
)
def push(file_path: pathlib.Path, slot: int) -> None:
    """Push a .pb preset FILE_PATH to the connected Quad Cortex at --slot N.

    --slot is required — there is no default. Slots 0-255 map to Banks A-H
    (8 presets per bank). Banks G and H (slots 160-255) are reserved for
    AI-generated presets by convention; choose a slot that is free on your device.

    Two-command flow (D-01):
      1. qc download <index>    — saves binary to ~/.qcai/cloud/presets/<name>.pb
      2. qc push <path> --slot N — sends the .pb file to the connected QC device

    For .json capture files: captures require WiFi sync via the QC Downloads folder
    (Research Critical Finding 2, Pitfall 5). Use Cortex Control instead.

    Protobuf bytes are decoded BEFORE the USB session is opened — a malformed file
    never reaches the device (T-04-12). The USB session is always closed, even on
    write failure (T-04-13 — outer finally handles cleanup).

    Cortex Control must be quit before connecting (USB session exclusivity).
    """
    # Step 1: Verify file exists (custom message — click.Path(exists=False) skips auto-check)
    if not file_path.exists():
        click.echo(f"File not found: {file_path}", err=True)
        sys.exit(1)

    # Step 2: Reject .json capture files (T-04-14 — no codec/session touched)
    if file_path.suffix == ".json":
        click.echo(
            "Captures must be synced to the device via WiFi first — open the Downloads "
            "folder on your Quad Cortex. The .json sidecar file cannot be pushed over USB.",
            err=True,
        )
        sys.exit(1)

    # Step 3: Read bytes from disk
    raw = file_path.read_bytes()

    # Step 4: Decode BEFORE connecting (T-04-12 — bad bytes never touch USB)
    try:
        graph = ProtobufCodec.decode_bytes(raw)
    except Exception as exc:
        click.echo(f"Could not decode preset file {file_path.name}: {exc}", err=True)
        sys.exit(1)

    # Step 5-6: Connect + write in a single outer SIGINT-safe lifecycle (T-05-06).
    # The outer finally releases the USB handle exactly once in all code paths.
    session = SessionManager()
    try:
        try:
            session.connect()
        except DeviceConflictError as exc:
            click.echo(str(exc), err=True)
            sys.exit(1)
        except DeviceNotFoundError as exc:
            click.echo(str(exc), err=True)
            sys.exit(1)
        except DeviceLostError:
            click.echo("Device disconnected — reconnect your QC and retry.", err=True)
            sys.exit(1)
        except TimeoutError as exc:
            click.echo(f"Device timeout during connect: {exc}", err=True)
            sys.exit(1)
        except Exception as exc:
            click.echo(f"Unexpected error during connect: {exc}", err=True)
            sys.exit(1)

        # Step 6: Write preset — no inner finally; outer finally handles cleanup (T-04-13)
        try:
            session.write_preset(graph, slot=slot)
        except SlotOccupiedError as exc:
            click.echo(str(exc), err=True)
            sys.exit(1)
        except DeviceLostError:
            click.echo("Device disconnected during write — reconnect your QC and retry.", err=True)
            sys.exit(1)
        except Exception as exc:
            click.echo(f"Write failed: {exc}", err=True)
            sys.exit(1)

    except KeyboardInterrupt:
        click.echo("\nInterrupted — releasing USB session.", err=True)
        sys.exit(130)
    finally:
        # Outer finally always releases the USB handle (T-05-06, T-04-13).
        session.close()

    # Step 7: Success confirmation (only reached after write_preset succeeds)
    bank_num = (slot // 8) + 1
    preset_letter = chr(65 + slot % 8)
    click.echo(f"Pushed: {file_path.name} → slot {slot} (Bank {bank_num}{preset_letter})")


@main.command()
@click.argument("index", type=int)
def download(index: int) -> None:
    """Queue a Cortex Cloud preset or capture for sync by INDEX from the last search.

    INDEX is the result number displayed by `qc search` (1-based).

    For presets: clicks Download on the detail page, queuing the preset in your
    Cortex Cloud account. Connect your QC to WiFi — it will sync automatically.
    No local file is saved (Cortex Cloud has no binary download URL).

    For captures: saves metadata JSON to ~/.qcai/cloud/captures/<name>.json
    (captures also require WiFi sync to device; see Research Critical Finding 2).

    Two-command flow:
      1. qc search "query"      — browse results numbered 1..N
      2. qc download <index>    — queue the chosen result for WiFi sync
    """
    # Step 1: Load last search
    if not _LAST_SEARCH_FILE.exists():
        click.echo(
            'No recent search. Run `qc search "<query>"` first.', err=True
        )
        sys.exit(1)

    try:
        import json as _json
        last = _json.loads(_LAST_SEARCH_FILE.read_text(encoding="utf-8"))
        stored_results = last.get("results", [])
    except Exception as exc:
        click.echo(f"Could not read last search file: {exc}", err=True)
        sys.exit(1)

    # Step 2: Find matching result by index
    match = next((r for r in stored_results if r["index"] == index), None)
    if match is None:
        click.echo(
            f"Index {index} not in last search (showed {len(stored_results)} results).",
            err=True,
        )
        sys.exit(1)

    # Step 3: Reconstruct CloudSearchResult from stored fields
    from qcai.cloud_models import CloudSearchResult
    stored_result = CloudSearchResult(
        id=match["id"],
        name=match["name"],
        author=match["author"],
        item_type=match["item_type"],
        stars=match.get("stars", 0),
        description=match.get("description", ""),
    )

    # Step 4: Download via CloudBrowser
    try:
        with CloudBrowser() as browser:
            payload, item_type = browser.download(stored_result)
    except SelectorDriftError as exc:
        click.echo(str(exc), err=True)
        click.echo(
            "cloud_browser.py may need a selector update (D-11).", err=True
        )
        sys.exit(1)
    except CloudError as exc:
        click.echo(f"Cloud error: {exc}", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        # T-05-09: CloudBrowser.__exit__ closes the browser via the with-statement;
        # exit 130 (SIGINT convention) after a friendly message.
        click.echo("\nInterrupted.", err=True)
        sys.exit(130)
    except Exception as exc:
        click.echo(f"Unexpected error during download: {exc}", err=True)
        sys.exit(1)

    # Step 5: Save or confirm WiFi queue
    if item_type == "preset_queued":
        # Cloud presets have no binary download URL — the Download button queues
        # them in the cloud account; the QC device syncs via WiFi automatically.
        click.echo(f"Queued: '{stored_result.name}' added to your Cortex Cloud downloads.")
        click.echo("Connect your QC to WiFi — it will appear in the Downloads bank on the device.")
        return

    library = CloudLibrary()
    dest = library.save_capture_meta(stored_result.name, payload)

    # Step 6: D-08 — confirm save path
    click.echo(f"Saved: {dest}")
    # Captures: WiFi sync required (Research Critical Finding 2, Pitfall 5)
    click.echo(
        f"Capture saved — sync to device via WiFi (open Downloads on QC). "
        f"Hash: {payload.get('hash', 'unknown')}"
    )
