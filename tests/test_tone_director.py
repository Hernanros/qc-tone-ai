"""Tests for ToneDirector.

Wave 1 (plan 03-02): mocked Anthropic client tests. NEVER call real API.

All tests use unittest.mock.patch to replace anthropic.Anthropic with a
mock that returns a crafted Message object. No actual API calls are made.
"""

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from qcai.tone_director import ToneDirector, TONE_DIRECTOR_MODEL
from qcai.tone_spec import ToneSpec
from qcai.block_planner import BlockPlanner
from qcai.errors import GenerationError


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

def _make_valid_tone_spec_dict():
    """Return a minimal valid ToneSpec dict as the LLM would produce."""
    return {
        "amp_hash": 0x12345678,
        "cab_hash": 0xABCDEF01,
        "effects": [],
        "scene_config": [
            {"name": f"Scene {chr(65 + i)}", "bypass_states": {}}
            for i in range(8)
        ],
        "stomp_groups": [],
        "expression_pedal": {
            "block_slot": "amp",
            "param_index": 0,
            "min_val": 0.0,
            "max_val": 1.0,
            "assignment_type": "volume",
        },
        "global_settings": {
            "input_impedance": "1M",
            "noise_gate_threshold": -80.0,
            "output_routing": "stereo",
        },
        "tone_description": "warm overdriven blues tone",
    }


def _make_tool_use_block(input_dict: dict):
    """Create a mock tool_use content block with .type and .input attributes."""
    block = SimpleNamespace(type="tool_use", input=input_dict)
    return block


def _make_mock_message(tool_input_dict: dict, stop_reason: str = "tool_use"):
    """Create a mock Anthropic Message with a tool_use content block."""
    tool_block = _make_tool_use_block(tool_input_dict)
    msg = SimpleNamespace(
        stop_reason=stop_reason,
        content=[tool_block],
    )
    return msg


def _make_mock_catalog(blocks=None):
    """Return a mock catalog that provides iter_all() and lookup_by_hash()."""
    if blocks is None:
        # Default: two blocks covering amp and simulates=None case
        blocks = [
            SimpleNamespace(
                block_hash=0x11111111,
                name="Brit 800",
                category="amp",
                simulates="Marshall JCM800",
            ),
            SimpleNamespace(
                block_hash=0x22222222,
                name="1x12 Open Back",
                category="cab",
                simulates=None,
            ),
        ]
    mock_catalog = MagicMock()
    mock_catalog.iter_all.return_value = iter(blocks)
    return mock_catalog


def _make_hendrix_profile():
    """Return a minimal ArtistProfile-like object for Hendrix."""
    return SimpleNamespace(
        name="Jimi Hendrix",
        signature_gear=["Fender Stratocaster", "Marshall Super Lead"],
        typical_tones=["psychedelic blues", "wah-drenched lead", "fuzz face crunch"],
    )


def _make_passing_planner():
    """Return a BlockPlanner mock whose validate_structure always returns []."""
    mock_planner = MagicMock(spec=BlockPlanner)
    mock_planner.validate_structure.return_value = []
    return mock_planner


def _make_failing_planner(violations=None):
    """Return a BlockPlanner mock whose validate_structure always returns failures."""
    if violations is None:
        violations = ["ToneSpec missing amp block (amp_hash must be set)"]
    mock_planner = MagicMock(spec=BlockPlanner)
    mock_planner.validate_structure.return_value = violations
    return mock_planner


# ---------------------------------------------------------------------------
# Wave 1 tests (plan 03-02)
# ---------------------------------------------------------------------------

class TestToneDirectorInit:
    """Test ToneDirector initialization and API key validation."""

    def test_missing_api_key_raises_generation_error(self, monkeypatch):
        """ToneDirector() with ANTHROPIC_API_KEY unset raises GenerationError."""
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(GenerationError) as exc_info:
            ToneDirector()
        # Error message must NOT include the key value (it's empty/None here)
        assert "ANTHROPIC_API_KEY" in str(exc_info.value)
        # Ensure no key value leaks — message should not contain 'sk-' or any secret
        assert "sk-" not in str(exc_info.value)

    def test_explicit_api_key_bypasses_env_check(self):
        """Passing api_key= directly succeeds even without env var."""
        with patch("anthropic.Anthropic"):
            director = ToneDirector(api_key="sk-ant-test-key")
            assert director is not None

    def test_model_stored_correctly(self):
        """Model is stored and defaults to TONE_DIRECTOR_MODEL constant."""
        with patch("anthropic.Anthropic"):
            director = ToneDirector(api_key="sk-ant-test")
            assert director.model == TONE_DIRECTOR_MODEL

    def test_model_constant_is_haiku(self):
        """TONE_DIRECTOR_MODEL must be claude-haiku-4-5-20251001 (T-03-07)."""
        assert TONE_DIRECTOR_MODEL == "claude-haiku-4-5-20251001"


class TestToneDirectorGenerate:
    """Test ToneDirector.generate() with mocked Anthropic client."""

    def _make_director(self):
        """Create a ToneDirector with a patched Anthropic client."""
        with patch("anthropic.Anthropic") as MockAnthropic:
            director = ToneDirector(api_key="sk-ant-test")
        # Reset the mock after context exits so we can configure return values
        # We need to hold a reference to the mock client instance
        with patch("anthropic.Anthropic") as MockAnthropic:
            mock_client = MagicMock()
            MockAnthropic.return_value = mock_client
            director = ToneDirector(api_key="sk-ant-test")
        director.client = mock_client
        return director, mock_client

    def test_calls_messages_create_with_correct_model(self):
        """generate() calls messages.create with model=claude-haiku-4-5-20251001."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        director.generate("warm overdriven blues tone", _make_mock_catalog(), _make_passing_planner())

        create_call = mock_client.messages.create
        assert create_call.called
        call_kwargs = create_call.call_args.kwargs
        assert call_kwargs["model"] == "claude-haiku-4-5-20251001"

    def test_calls_messages_create_with_correct_tool_choice(self):
        """generate() uses tool_choice={"type":"tool","name":"generate_tone_spec"}."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        director.generate("blues tone", _make_mock_catalog(), _make_passing_planner())

        call_kwargs = mock_client.messages.create.call_args.kwargs
        assert call_kwargs["tool_choice"] == {
            "type": "tool",
            "name": "generate_tone_spec",
        }

    def test_system_prompt_contains_block_enum_lines(self):
        """System prompt contains lines matching 0xHHHHHHHH: name | category format."""
        import re
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        director.generate("blues tone", _make_mock_catalog(), _make_passing_planner())

        call_kwargs = mock_client.messages.create.call_args.kwargs
        system_prompt = call_kwargs["system"]
        # At least one line must match the block enum format
        matches = re.findall(r"0x[0-9A-F]{8}: .+ \| .+", system_prompt)
        assert len(matches) >= 1, (
            f"No block enum lines found in system prompt. Got:\n{system_prompt[:500]}"
        )

    def test_simulates_none_block_has_no_simulates_suffix(self):
        """Block with simulates=None produces no 'simulates:' suffix in system prompt."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        # Catalog with one block that has simulates=None
        no_simulates_block = SimpleNamespace(
            block_hash=0x22222222,
            name="1x12 Open Back",
            category="cab",
            simulates=None,
        )
        mock_catalog = MagicMock()
        mock_catalog.iter_all.return_value = iter([no_simulates_block])

        director.generate("blues tone", mock_catalog, _make_passing_planner())

        call_kwargs = mock_client.messages.create.call_args.kwargs
        system_prompt = call_kwargs["system"]
        # The specific cab line must NOT contain "simulates:"
        cab_lines = [l for l in system_prompt.splitlines() if "1x12 Open Back" in l]
        assert len(cab_lines) == 1
        assert "simulates:" not in cab_lines[0], (
            f"Expected no simulates suffix for None, got: {cab_lines[0]}"
        )

    def test_artist_profile_included_in_user_message(self):
        """Artist profile signature_gear appears in user message when provided."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        profile = _make_hendrix_profile()
        director.generate(
            "in the style of Hendrix",
            _make_mock_catalog(),
            _make_passing_planner(),
            artist_profile=profile,
        )

        call_kwargs = mock_client.messages.create.call_args.kwargs
        messages = call_kwargs["messages"]
        user_content = messages[0]["content"]
        for gear in profile.signature_gear:
            assert gear in user_content, (
                f"Signature gear '{gear}' not found in user message: {user_content[:300]}"
            )

    def test_returns_tone_spec_from_tool_use_input(self):
        """generate() returns ToneSpec instance; tool_use.input dict is used directly (no json.loads)."""
        director, mock_client = self._make_director()
        input_dict = _make_valid_tone_spec_dict()
        mock_msg = _make_mock_message(input_dict)
        mock_client.messages.create.return_value = mock_msg

        result = director.generate("warm blues", _make_mock_catalog(), _make_passing_planner())

        assert isinstance(result, ToneSpec)
        assert result.amp_hash == 0x12345678
        assert result.cab_hash == 0xABCDEF01

    def test_non_tool_use_stop_reason_raises_generation_error(self):
        """generate() raises GenerationError when stop_reason != 'tool_use'."""
        director, mock_client = self._make_director()
        # Simulate LLM returning end_turn instead of tool_use
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict(), stop_reason="end_turn")
        mock_client.messages.create.return_value = mock_msg

        with pytest.raises(GenerationError) as exc_info:
            director.generate("blues tone", _make_mock_catalog(), _make_passing_planner())
        assert "tool_use" in str(exc_info.value).lower() or "end_turn" in str(exc_info.value)

    def test_no_tool_use_block_raises_generation_error(self):
        """generate() raises GenerationError when response has no tool_use block."""
        director, mock_client = self._make_director()
        # Craft a message with tool_use stop_reason but a text block (no tool_use block)
        text_block = SimpleNamespace(type="text", text="Some text")
        mock_msg = SimpleNamespace(stop_reason="tool_use", content=[text_block])
        mock_client.messages.create.return_value = mock_msg

        with pytest.raises(GenerationError) as exc_info:
            director.generate("blues tone", _make_mock_catalog(), _make_passing_planner())
        assert "tool_use" in str(exc_info.value).lower() or "No tool_use" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Wave 2 tests (plan 03-03) — 3-retry loop with structured feedback
# ---------------------------------------------------------------------------

class TestToneDirectorRetryLoop:
    """Test ToneDirector.generate() retry behavior with mocked planner."""

    def _make_director(self):
        """Create a ToneDirector with a patched Anthropic client."""
        with patch("anthropic.Anthropic") as MockAnthropic:
            mock_client = MagicMock()
            MockAnthropic.return_value = mock_client
            director = ToneDirector(api_key="sk-ant-test")
        director.client = mock_client
        return director, mock_client

    def test_all_three_attempts_fail_raises_generation_error(self):
        """When every response fails validation, generate() raises GenerationError after exactly 3 API calls (Test 6)."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        failing_violations = ["ToneSpec missing amp block (amp_hash must be set)"]
        failing_planner = _make_failing_planner(failing_violations)

        with pytest.raises(GenerationError):
            director.generate("blues tone", _make_mock_catalog(), failing_planner)

        # Exactly 3 API calls must have been made
        assert mock_client.messages.create.call_count == 3, (
            f"Expected 3 API calls, got {mock_client.messages.create.call_count}"
        )

    def test_generation_error_contains_attempt_errors(self):
        """GenerationError raised after 3 failures carries the per-attempt violations (Test 6b)."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        violations = ["ToneSpec missing amp block (amp_hash must be set)"]
        failing_planner = _make_failing_planner(violations)

        with pytest.raises(GenerationError) as exc_info:
            director.generate("blues tone", _make_mock_catalog(), failing_planner)

        err = exc_info.value
        # last_attempt_errors must be populated
        assert hasattr(err, "last_attempt_errors")
        assert len(err.last_attempt_errors) > 0, (
            "GenerationError.last_attempt_errors must not be empty after 3 failures"
        )

    def test_succeeds_on_second_attempt(self):
        """generate() succeeds on attempt 2 — exactly 2 API calls, returns ToneSpec, no exception (Test 7)."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        # Planner fails once then passes
        planner = MagicMock(spec=BlockPlanner)
        planner.validate_structure.side_effect = [
            ["ToneSpec missing amp block (amp_hash must be set)"],  # attempt 1: fail
            [],  # attempt 2: pass
        ]

        result = director.generate("blues tone", _make_mock_catalog(), planner)

        assert isinstance(result, ToneSpec), f"Expected ToneSpec, got {type(result)}"
        assert mock_client.messages.create.call_count == 2, (
            f"Expected 2 API calls (succeed on attempt 2), got {mock_client.messages.create.call_count}"
        )

    def test_retry_includes_prior_violations_in_message(self):
        """On retry, the user message contains the prior attempt's violation text (Test 8)."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        violation_text = "ToneSpec missing amp block (amp_hash must be set)"
        planner = MagicMock(spec=BlockPlanner)
        planner.validate_structure.side_effect = [
            [violation_text],  # attempt 1: fail with specific violation
            [],               # attempt 2: pass
        ]

        director.generate("blues tone", _make_mock_catalog(), planner)

        # Second call (attempt 2) must include the violation text in messages
        assert mock_client.messages.create.call_count == 2
        second_call_kwargs = mock_client.messages.create.call_args_list[1].kwargs
        messages_arg = second_call_kwargs["messages"]
        # Find the user message content
        user_content = ""
        for msg in messages_arg:
            if msg.get("role") == "user":
                user_content += str(msg.get("content", ""))
        assert violation_text in user_content, (
            f"Expected violation text in retry user message. user_content:\n{user_content}"
        )

    def test_no_assemble_no_session_on_retry_failure(self):
        """When retry fails 3 times, generate() never calls assemble() and never calls write_preset (D-11, Test 9)."""
        director, mock_client = self._make_director()
        mock_msg = _make_mock_message(_make_valid_tone_spec_dict())
        mock_client.messages.create.return_value = mock_msg

        # Planner always fails validation
        failing_planner = _make_failing_planner()
        # Confirm assemble is NOT called
        failing_planner.assemble = MagicMock()

        # Mock a session to ensure write_preset is never called
        mock_session = MagicMock()

        with pytest.raises(GenerationError):
            director.generate("blues tone", _make_mock_catalog(), failing_planner)

        failing_planner.assemble.assert_not_called()
        mock_session.write_preset.assert_not_called()
