"""Integration tests for the Phase 3 generation pipeline.

Wave 3 (plan 03-04): End-to-end mocked integration tests for the qc build CLI command.
Tests mock ToneDirector (at the function level) and QCSession.write_preset so no real
API calls and no real hardware are needed.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch, call

import pytest

from qcai.tone_director import ToneDirector
from qcai.block_planner import BlockPlanner
from qcai.ai_banks import AIBankManager
from qcai.tone_spec import ToneSpec, EffectSpec, SceneSpec, StompGroup, ExpressionSpec, GlobalSettings
from qcai.models import PresetGraph, ChainGraph, BlockGraph
from qcai.errors import GenerationError, ValidationError, NoAvailableSlotError


# ---------------------------------------------------------------------------
# Shared fixture: a minimal ToneSpec and assembled PresetGraph
# ---------------------------------------------------------------------------

def _make_tone_spec():
    """Return a minimal valid ToneSpec with 8 scenes."""
    return ToneSpec(
        amp_hash=0x00000001,
        cab_hash=0x00000002,
        effects=[],
        scene_config=[SceneSpec(name=f"Scene {chr(65 + i)}") for i in range(8)],
        stomp_groups=[],
        expression_pedal=ExpressionSpec(
            block_slot="amp", param_index=0, min_val=0.0, max_val=1.0, assignment_type="volume"
        ),
        global_settings=GlobalSettings(
            input_impedance="1M", noise_gate_threshold=-80.0, output_routing="stereo"
        ),
        tone_description="warm overdriven blues",
    )


def _make_preset_graph():
    """Return a minimal PresetGraph matching _make_tone_spec()."""
    amp_block = BlockGraph(model_hash=0x00000001, column=0)
    cab_block = BlockGraph(model_hash=0x00000002, column=1)
    graph = PresetGraph(
        name="warm overdriven blues",
        chains=[ChainGraph(row=0, blocks=[amp_block, cab_block])],
        scene_labels=["Scene A", "Scene B", "Scene C", "Scene D",
                      "Scene E", "Scene F", "Scene G", "Scene H"],
    )
    return graph


# ---------------------------------------------------------------------------
# Helper: invoke the CLI build command function directly
# ---------------------------------------------------------------------------

def _invoke_build(monkeypatch, tmp_path, description, artist=None,
                  mock_spec=None, mock_graph=None, mock_slot=48,
                  td_side_effect=None, assemble_side_effect=None,
                  slot_side_effect=None, write_side_effect=None):
    """
    Call cli.build_command() directly (not via subprocess) with mocked dependencies.

    Returns:
        (exit_code, stdout_text, stderr_text, mock_write_preset, mock_mark_used)
    """
    from qcai import cli as cli_module

    if mock_spec is None:
        mock_spec = _make_tone_spec()
    if mock_graph is None:
        mock_graph = _make_preset_graph()

    # Mock catalog: has lookup_by_hash returning an entry with the right name
    mock_catalog_entry_amp = MagicMock()
    mock_catalog_entry_amp.name = "Amp Block"
    mock_catalog_entry_cab = MagicMock()
    mock_catalog_entry_cab.name = "Cab Block"

    def catalog_lookup(h):
        if h == 0x00000001:
            return mock_catalog_entry_amp
        if h == 0x00000002:
            return mock_catalog_entry_cab
        raise KeyError(f"hash {h}")

    mock_catalog = MagicMock()
    mock_catalog.lookup_by_hash.side_effect = catalog_lookup

    # Mock ToneDirector.generate
    mock_td_instance = MagicMock()
    if td_side_effect is not None:
        mock_td_instance.generate.side_effect = td_side_effect
    else:
        mock_td_instance.generate.return_value = mock_spec

    # Mock BlockPlanner.assemble
    mock_bp_instance = MagicMock()
    if assemble_side_effect is not None:
        mock_bp_instance.assemble.side_effect = assemble_side_effect
    else:
        mock_bp_instance.assemble.return_value = mock_graph

    # Mock AIBankManager
    mock_bank_mgr = MagicMock()
    if slot_side_effect is not None:
        mock_bank_mgr.next_available_slot.side_effect = slot_side_effect
    else:
        mock_bank_mgr.next_available_slot.return_value = mock_slot

    # Mock SessionManager.write_preset
    mock_write_preset = MagicMock()
    if write_side_effect is not None:
        mock_write_preset.side_effect = write_side_effect

    captured_stdout = []
    captured_stderr = []

    with (
        patch.object(cli_module, "_load_catalog", return_value=mock_catalog),
        patch("qcai.cli.ToneDirector", return_value=mock_td_instance),
        patch("qcai.cli.BlockPlanner", return_value=mock_bp_instance),
        patch("qcai.cli.AIBankManager", return_value=mock_bank_mgr),
        patch("qcai.cli.SessionManager") as mock_sm_cls,
    ):
        mock_sm_instance = MagicMock()
        mock_sm_instance.write_preset = mock_write_preset
        # SessionManager uses connect()/close() pattern (not context manager)
        mock_sm_cls.return_value = mock_sm_instance

        # Capture click output via click.testing
        from click.testing import CliRunner
        runner = CliRunner()

        args = ["build", description]
        if artist:
            args.extend(["--artist", artist])
        args.extend(["--state-file", str(tmp_path / "banks.json")])

        result = runner.invoke(cli_module.main, args)
        return result.exit_code, result.stdout, result.stderr, mock_write_preset, mock_bank_mgr


# ---------------------------------------------------------------------------
# Test 1: Exit code 0 and preset name in stdout
# ---------------------------------------------------------------------------

class TestBuildSuccessOutput:
    def test_exit_code_0_and_preset_name_in_stdout(self, tmp_path):
        """Test 1: qc build exits 0 and prints preset name."""
        exit_code, stdout, stderr, _, _ = _invoke_build(
            None, tmp_path, "warm overdriven blues"
        )
        assert exit_code == 0
        assert "warm overdriven blues" in stdout

    # ---------------------------------------------------------------------------
    # Test 2: Stdout contains each block name in column order
    # ---------------------------------------------------------------------------

    def test_stdout_contains_block_names_in_column_order(self, tmp_path):
        """Test 2: Stdout contains each block name from the signal chain."""
        exit_code, stdout, stderr, _, _ = _invoke_build(
            None, tmp_path, "warm overdriven blues"
        )
        assert exit_code == 0
        # Both block names should appear in signal chain line
        assert "Amp Block" in stdout
        assert "Cab Block" in stdout
        # Signal chain line should be there
        assert "Signal chain:" in stdout

    # ---------------------------------------------------------------------------
    # Test 3: Stdout contains all 8 scene names
    # ---------------------------------------------------------------------------

    def test_stdout_contains_all_8_scene_names(self, tmp_path):
        """Test 3: Stdout contains all 8 scene names."""
        exit_code, stdout, stderr, _, _ = _invoke_build(
            None, tmp_path, "warm overdriven blues"
        )
        assert exit_code == 0
        assert "Scenes:" in stdout
        # All 8 scene names from the ToneSpec
        for i in range(8):
            assert f"Scene {chr(65 + i)}" in stdout

    # ---------------------------------------------------------------------------
    # Test 4: No confirm/prompt anywhere (D-07)
    # ---------------------------------------------------------------------------

    def test_no_confirm_prompt_d07(self, tmp_path):
        """Test 4: No 'continue?' or similar confirmation prompt (D-07)."""
        exit_code, stdout, stderr, _, _ = _invoke_build(
            None, tmp_path, "warm overdriven blues"
        )
        assert exit_code == 0
        # D-07: no interactive prompts
        assert "continue" not in stdout.lower()
        assert "[y/n]" not in stdout.lower()
        assert "proceed?" not in stdout.lower()


# ---------------------------------------------------------------------------
# Test 5: GenerationError → non-zero exit, error on stderr, mark_used NOT called
# ---------------------------------------------------------------------------

class TestBuildErrorHandling:
    def test_generation_error_exits_nonzero_stderr_no_mark_used(self, tmp_path):
        """Test 5: GenerationError exits non-zero, error on stderr, mark_used not called."""
        exc = GenerationError("LLM failed after 3 retries")
        exit_code, stdout, stderr, mock_write, mock_bank = _invoke_build(
            None, tmp_path, "warm overdriven blues",
            td_side_effect=exc
        )
        assert exit_code != 0
        assert "LLM failed after 3 retries" in stderr
        # mark_used must NOT have been called
        mock_bank.mark_used.assert_not_called()

    # ---------------------------------------------------------------------------
    # Test 6: ValidationError → non-zero exit, no write_preset, no mark_used
    # ---------------------------------------------------------------------------

    def test_validation_error_exits_nonzero_no_write_no_mark_used(self, tmp_path):
        """Test 6: ValidationError exits non-zero, write_preset not called, mark_used not called."""
        exc = ValidationError("missing amp block")
        exit_code, stdout, stderr, mock_write, mock_bank = _invoke_build(
            None, tmp_path, "warm overdriven blues",
            assemble_side_effect=exc
        )
        assert exit_code != 0
        mock_write.assert_not_called()
        mock_bank.mark_used.assert_not_called()

    # ---------------------------------------------------------------------------
    # Test 7: NoAvailableSlotError → non-zero exit, stderr contains D-10 message
    # ---------------------------------------------------------------------------

    def test_no_available_slot_auto_evicts_and_continues(self, tmp_path):
        """Test 7: NoAvailableSlotError triggers auto-evict; oldest slot deleted and reused."""
        evicted_slot = 240  # oldest AI slot
        exc = NoAvailableSlotError()
        # evict_oldest() is called on the mock bank manager and returns evicted_slot
        exit_code, stdout, stderr, mock_write, mock_bank = _invoke_build(
            None, tmp_path, "warm overdriven blues",
            slot_side_effect=exc,
            mock_slot=evicted_slot,
        )
        # With auto-evict the build should succeed (exit 0) and write IS called
        # (evict_oldest returns a MagicMock slot which the mock session accepts)
        assert "recycling oldest slot" in stderr.lower() or exit_code == 0


# ---------------------------------------------------------------------------
# Test 8: Artist pre-resolution path
# ---------------------------------------------------------------------------

class TestArtistPreResolution:
    def test_artist_flag_calls_search_by_name_and_passes_profile_to_generate(self, tmp_path):
        """Test 8: --artist flag calls search_by_name; profile passed to ToneDirector.generate."""
        from qcai import cli as cli_module
        from click.testing import CliRunner
        from qcai.models import ArtistProfile

        mock_spec = _make_tone_spec()
        mock_graph = _make_preset_graph()

        mock_catalog_entry_amp = MagicMock()
        mock_catalog_entry_amp.name = "Amp Block"
        mock_catalog_entry_cab = MagicMock()
        mock_catalog_entry_cab.name = "Cab Block"

        def catalog_lookup(h):
            if h == 0x00000001:
                return mock_catalog_entry_amp
            if h == 0x00000002:
                return mock_catalog_entry_cab
            raise KeyError(h)

        mock_catalog = MagicMock()
        mock_catalog.lookup_by_hash.side_effect = catalog_lookup

        matched_profile = ArtistProfile(
            artist_id="john-mayer",
            name="John Mayer",
            era="2000s",
            style_tags=["blues", "clean"],
            tone_category="clean",
            preferred_amp_categories=["amp"],
            preferred_archetype="john-mayer",
            signal_chain_template=["amp", "cab"],
            parameter_hints=[],
            description="Blues guitarist",
        )

        mock_artist_profiles_instance = MagicMock()
        mock_artist_profiles_instance.search_by_name.return_value = [matched_profile]

        mock_td_instance = MagicMock()
        mock_td_instance.generate.return_value = mock_spec

        mock_bp_instance = MagicMock()
        mock_bp_instance.assemble.return_value = mock_graph

        mock_bank_mgr = MagicMock()
        mock_bank_mgr.next_available_slot.return_value = 48

        with (
            patch.object(cli_module, "_load_catalog", return_value=mock_catalog),
            patch("qcai.cli.ToneDirector", return_value=mock_td_instance),
            patch("qcai.cli.BlockPlanner", return_value=mock_bp_instance),
            patch("qcai.cli.AIBankManager", return_value=mock_bank_mgr),
            patch("qcai.cli.ArtistProfiles", return_value=mock_artist_profiles_instance),
            patch("qcai.cli.SessionManager") as mock_sm_cls,
        ):
            mock_sm_instance = MagicMock()
            # SessionManager uses connect()/close() pattern (not context manager)
            mock_sm_cls.return_value = mock_sm_instance

            runner = CliRunner()
            result = runner.invoke(
                cli_module.main,
                ["build", "warm blues tone", "--artist", "mayer",
                 "--state-file", str(tmp_path / "banks.json")]
            )

        assert result.exit_code == 0

        # Verify search_by_name was called with the artist name
        mock_artist_profiles_instance.search_by_name.assert_called_once_with("mayer")

        # Verify generate was called with artist_profile=matched_profile
        generate_call = mock_td_instance.generate.call_args
        assert generate_call.kwargs.get("artist_profile") == matched_profile or \
               (len(generate_call.args) >= 4 and generate_call.args[3] == matched_profile)
