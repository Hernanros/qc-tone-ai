"""ToneDirector: LLM-powered prompt-to-ToneSpec converter.

Receives a natural-language tone description and an optional artist profile,
calls the Claude API with structured tool use, and returns a validated ToneSpec.

Security (T-03-01): ANTHROPIC_API_KEY must never be printed or logged.
The Anthropic SDK reads the key from the environment internally.
Security (T-03-06): tool_choice forces structured output — free-text LLM
content is ignored; only tool_use.input is consumed.

Wave 1 scope: full Anthropic tool_use implementation.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import anthropic

from qcai.tone_spec import ToneSpec, build_tone_spec_schema
from qcai.errors import GenerationError

if TYPE_CHECKING:
    from qcai.catalog import BlockCatalog

# T-03-07: pinned to haiku — sonnet and opus return HTTP 400 for forced tool_choice.
TONE_DIRECTOR_MODEL = "claude-haiku-4-5-20251001"


class ToneDirector:
    """Converts natural-language tone prompts into ToneSpec objects via Claude API.

    Usage:
        director = ToneDirector()  # reads ANTHROPIC_API_KEY from env
        spec = director.generate("Plini ambient clean with lush reverb", catalog)

    Security:
        - ANTHROPIC_API_KEY is never logged or printed (T-03-01).
        - tool_choice forces structured output; LLM free-text is discarded (T-03-06).
        - Model pinned to claude-haiku-4-5-20251001 (T-03-07).
    """

    def __init__(self, api_key: str | None = None, model: str = TONE_DIRECTOR_MODEL):
        """Initialize ToneDirector.

        Args:
            api_key: Anthropic API key. If None, reads ANTHROPIC_API_KEY from env.
                     Never logged or printed (T-03-01).
            model: Claude model ID. Must support forced tool_choice.

        Raises:
            GenerationError: If ANTHROPIC_API_KEY is not set and api_key is None.
        """
        resolved_key = api_key if api_key is not None else os.environ.get("ANTHROPIC_API_KEY")
        if not resolved_key:
            raise GenerationError("ANTHROPIC_API_KEY is not set")
        self.model = model
        # Pass the resolved key to the client — do NOT log or repr the key (T-03-01).
        self.client = anthropic.Anthropic(api_key=resolved_key)

    def _build_system_prompt(self, catalog: "BlockCatalog") -> str:
        """Build the system prompt with inline block catalog enum.

        All 633+ blocks are injected as text lines — NOT as JSON Schema enum
        (which would cause token explosion). The model must pick hashes from
        this list only.

        Format: 0x{hash:08X}: {name} | {category}
                0x{hash:08X}: {name} | {category} | simulates: {real_gear}

        Args:
            catalog: BlockCatalog instance with iter_all() support.

        Returns:
            System prompt string with instructions and block catalog appended.
        """
        instructions = (
            "You are a tone designer for the Quad Cortex. "
            "Call the generate_tone_spec tool with a complete ToneSpec. "
            "Use ONLY block hashes from the catalog below. "
            "Scene config MUST contain exactly 8 scenes."
        )
        lines = [instructions, "", "## Block Catalog"]
        for block in catalog.iter_all():
            if block.simulates is None:
                lines.append(f"0x{block.block_hash:08X}: {block.name} | {block.category}")
            else:
                lines.append(
                    f"0x{block.block_hash:08X}: {block.name} | {block.category} | simulates: {block.simulates}"
                )
        return "\n".join(lines)

    def _build_user_message(self, prompt: str, artist_profile) -> str:
        """Build user message, optionally enriched with artist profile context.

        Artist pre-resolution happens in the caller (e.g. CLI). ToneDirector
        only injects whatever ArtistProfile object it receives.

        Args:
            prompt: Natural-language tone description.
            artist_profile: Optional ArtistProfile dataclass instance, or None.

        Returns:
            User message string.
        """
        if artist_profile is None:
            return prompt
        return (
            f"{prompt}\n\n"
            f"Artist reference: {artist_profile.name}\n"
            f"Signature gear: {', '.join(artist_profile.signature_gear)}\n"
            f"Typical tones: {', '.join(artist_profile.typical_tones)}"
        )

    def generate(self, prompt: str, catalog: "BlockCatalog", artist_profile=None) -> ToneSpec:
        """Generate a ToneSpec from a natural-language prompt via Anthropic tool_use.

        Makes a single API call with tool_choice forcing the generate_tone_spec tool.
        No retry logic (Wave 2 adds the retry loop in plan 03-03).

        Args:
            prompt: Natural-language tone description.
            catalog: BlockCatalog providing the full block enum for the system prompt.
            artist_profile: Optional ArtistProfile to bias generation (pre-resolved by caller).

        Returns:
            ToneSpec constructed from tool_use.input (already a dict — never decoded twice).

        Raises:
            GenerationError: stop_reason is not "tool_use" or no tool_use block found.

        Security (T-03-06): tool_choice={"type":"tool","name":"generate_tone_spec"}
            forces structured output. Free-text LLM content is never consumed.
        """
        system = self._build_system_prompt(catalog)
        user_msg = self._build_user_message(prompt, artist_profile)
        tool_def = {
            "name": "generate_tone_spec",
            "description": "Emit a complete ToneSpec for a Quad Cortex preset.",
            "input_schema": build_tone_spec_schema(),
        }
        response = self.client.messages.create(
            model=self.model,
            max_tokens=8192,
            system=system,
            messages=[{"role": "user", "content": user_msg}],
            tools=[tool_def],
            tool_choice={"type": "tool", "name": "generate_tone_spec"},
        )
        if response.stop_reason != "tool_use":
            raise GenerationError(
                f"Expected tool_use stop_reason, got {response.stop_reason}"
            )
        tool_block = next(
            (b for b in response.content if b.type == "tool_use"), None
        )
        if tool_block is None:
            raise GenerationError("No tool_use block in response")
        # tool_block.input is already a dict (SDK decodes it) — consume directly
        tool_input = tool_block.input
        return ToneSpec.from_dict(tool_input)
