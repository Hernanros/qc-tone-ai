"""ToneDirector: LLM-powered prompt-to-ToneSpec converter.

Receives a natural-language tone description and an optional artist profile,
calls the Claude API with structured tool use, and returns a validated ToneSpec.

Security (T-03-01): ANTHROPIC_API_KEY must never be printed or logged.
The Anthropic SDK reads the key from the environment internally.
Security (T-03-06): tool_choice forces structured output — free-text LLM
content is ignored; only tool_use.input is consumed.

Wave 1 scope: full Anthropic tool_use implementation.
Wave 2 scope (plan 03-03): 3-retry loop with structured error feedback (T-03-08).
  - Hard retry cap at 3 (T-03-08: no infinite loop, no retry storm).
  - generate() raises GenerationError after 3 failures — no partial push (D-11).
  - generate() is restricted to returning a ToneSpec only (D-11).
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import anthropic

from qcai.tone_spec import ToneSpec, build_tone_spec_schema
from qcai.errors import GenerationError

if TYPE_CHECKING:
    from qcai.catalog import BlockCatalog
    from qcai.block_planner import BlockPlanner

# Sonnet gives dramatically better musical reasoning and amp selection than Haiku.
# The old HTTP-400 issue with forced tool_choice no longer applies to current Sonnet.
TONE_DIRECTOR_MODEL = "claude-sonnet-5-5"

# T-03-08: hard cap at 3 retries — no retry storm possible.
MAX_RETRIES = 3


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
        instructions = """\
You are an expert guitar tone designer for the Neural DSP Quad Cortex.
You MUST call the generate_tone_spec tool — do not write text, only call the tool.
Your job is to translate the player's description into a preset that ACTUALLY SOUNDS
like what they asked for.

## AMP SELECTION — THIS IS THE MOST IMPORTANT DECISION
Match the amp character to the requested tone. Guidelines:
- Clean / funk / jazz / blues: Brit Plexi, UK C30, US DLX, Rols Jazz, Cory Wong amps, John Mayer amps
- Classic rock / crunch / AC/DC / Marshall: Brit 2203, Brit 900, Freeman 100, Brit UBL, EV101
- High gain / metal / djent: Solo 100, D-Cell H4, Bogna Uber, Gojira amps (if available)
- Ambient / progressive / post-rock: Plini amps, Tim Henson amps, UK C30
- Boutique / studio: CA Duo, CA 1Star, US Prince, Dumbbell ODS
Pick the amp_hash from ### AMP below — the name tells you the character.

## CAB SELECTION
Match the cab to the amp family. Brit cabs for Brit amps, US cabs for Fender-style amps,
archetype cabs (Plini Cab, Cory Wong Cab) for archetype amps.
Stereo cabs (ST) for wider feel, Mono cabs (M) for tighter studio sound.

## EFFECTS — USE EXACT CATEGORY NAMES
position='pre' (before amp): drive | compressor | wah | eq
position='post' (after cab): reverb | delay | modulation | pitch
REQUIRED: drive (pre) + reverb (post) + delay (post) minimum.

Params use normalized 0.0–1.0 values. SET MEANINGFUL PARAMS based on the description:
- Drive: gain=0.3 (edge of breakup) to 0.8 (heavy), tone=0.5, level=0.5
- Reverb: mix=0.2 (subtle) to 0.7 (lush ambient), time/decay=0.3–0.7
- Delay: mix=0.25–0.4, time=0.4 (quarter note), feedback=0.3–0.5
- Compressor: threshold=0.5, ratio=0.4, attack=0.3 (funk/clean) or 0.1 (sustain)

## VOLUME BALANCE — CRITICAL
Scenes switch effects in/out. When drive bypasses, signal gets quieter.
Set drive level param (index 2 or 3, value 0.5–0.6) so bypassed scenes
aren't dramatically louder/quieter than driven ones.

## SCENES — 8 NAMED SCENES (A–H)
Name them for the musical moment, not technical description:
- Clean tones: 'Verse Clean', 'Dry Body', 'Fingerpick', 'Country Clean'
- Driven tones: 'Crunch Slide', 'Mid Gain', 'Full Drive', 'Bridge Push'
- Textured: 'Shimmer Pad', 'Ambient Wash', 'Full Wet', 'Outro Fade'

## PRESET NAME
1–3 words max 20 chars. Character, not description.
Good: 'Plini Clean', 'SRV Crunch', 'Shimmer Lead', 'Brit Bite'
Bad: 'AI Preset', 'Rich Warm Tone', 'Guitar Sound'"""
        # Group catalog — show amp/cab with hashes, effects sections as reference only
        from collections import defaultdict
        by_category: dict = defaultdict(list)
        for block in catalog.iter_all():
            by_category[block.category].append(block)

        priority = ["amp", "cab"]
        ordered_cats = priority + [c for c in by_category if c not in priority]

        lines = [instructions, ""]
        for cat in ordered_cats:
            if cat not in by_category:
                continue
            lines.append(f"### {cat.upper()}")
            for block in by_category[cat]:
                if cat in priority:
                    # AMP and CAB: show hashes for LLM to pick
                    if block.simulates:
                        lines.append(
                            f"0x{block.block_hash:08X}: {block.name} | simulates: {block.simulates}"
                        )
                    else:
                        lines.append(f"0x{block.block_hash:08X}: {block.name}")
                else:
                    # Effects: show names only — LLM uses category, not hash
                    lines.append(f"  {block.name}")
            lines.append("")
        return "\n".join(lines)

    _EFFECTS_DEMAND = (
        "\n\nREQUIRED: effects[] must have at least 3 entries using EXACT catalog category names. "
        "Copy these verbatim: "
        "{\"category\":\"drive\",\"position\":\"pre\",\"params\":[]}, "
        "{\"category\":\"reverb\",\"position\":\"post\",\"params\":[]}, "
        "{\"category\":\"delay\",\"position\":\"post\",\"params\":[]}. "
        "Do not add block_hash. Do not use 'overdrive', 'chorus', 'distortion' — use 'drive' and 'modulation'."
    )

    def _build_user_message(self, prompt: str, artist_profile) -> str:
        """Build user message, optionally enriched with artist profile context.

        Artist pre-resolution happens in the caller (e.g. CLI). ToneDirector
        only injects whatever ArtistProfile object it receives.

        Args:
            prompt: Natural-language tone description.
            artist_profile: Optional ArtistProfile dataclass instance, or None.

        Returns:
            User message string with mandatory effects demand appended.
        """
        if artist_profile is None:
            return prompt + self._EFFECTS_DEMAND
        return (
            f"{prompt}\n\n"
            f"Artist reference: {artist_profile.name}\n"
            f"Signature gear: {', '.join(artist_profile.signature_gear)}\n"
            f"Typical tones: {', '.join(artist_profile.typical_tones)}"
            + self._EFFECTS_DEMAND
        )

    def _single_attempt(
        self,
        prompt: str,
        catalog: "BlockCatalog",
        artist_profile,
        prior_violations: list[str] | None,
    ) -> ToneSpec:
        """Execute one API call and return a ToneSpec.

        If prior_violations is not None (i.e. this is a retry), structured
        feedback is appended to the user message so the model can correct
        itself (T-03-08 structured feedback).

        Args:
            prompt: Natural-language tone description.
            catalog: BlockCatalog providing the full block enum for the system prompt.
            artist_profile: Optional ArtistProfile to bias generation.
            prior_violations: Violations from the previous attempt, or None for
                              the first attempt.

        Returns:
            ToneSpec constructed from tool_use.input.

        Raises:
            GenerationError: stop_reason is not "tool_use" or no tool_use block found.
        """
        system = self._build_system_prompt(catalog)
        user_msg = self._build_user_message(prompt, artist_profile)

        # Structured feedback on retry: tell the model what went wrong (T-03-08)
        if prior_violations is not None:
            effects_missing = any("effect" in v.lower() for v in prior_violations)
            extra = (
                " Fix effects: use category names only (no block_hash). "
                "Add {\"category\": \"drive\", \"position\": \"pre\", \"params\": []}, "
                "{\"category\": \"reverb\", \"position\": \"post\", \"params\": []}, "
                "{\"category\": \"delay\", \"position\": \"post\", \"params\": []}."
                if effects_missing else ""
            )
            feedback = (
                "\n\n## Previous Attempt Validation Errors\n"
                "The previous output failed structural validation:\n- "
                + "\n- ".join(prior_violations)
                + "\n\nRegenerate the ToneSpec correcting these issues." + extra
            )
            user_msg = user_msg + feedback

        tool_def = {
            "name": "generate_tone_spec",
            "description": "Emit a complete ToneSpec for a Quad Cortex preset.",
            "input_schema": build_tone_spec_schema(),
            "strict": True,
        }
        response = self.client.messages.create(
            model=self.model,
            max_tokens=8192,
            system=system,
            messages=[{"role": "user", "content": user_msg}],
            tools=[tool_def],
            tool_choice={"type": "auto"},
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

    def generate(
        self,
        prompt: str,
        catalog: "BlockCatalog",
        planner: "BlockPlanner",
        artist_profile=None,
    ) -> ToneSpec:
        """Generate a structurally validated ToneSpec via Anthropic tool_use.

        Retries up to MAX_RETRIES (3) times on structural validation failure.
        Structured feedback from prior violations is injected into the user
        message on each retry so the model can self-correct.

        CRITICAL — D-11 (no partial push): This method NEVER calls
        any codec, transport, or cloud-layer methods. It only returns a
        validated ToneSpec or raises GenerationError. The CLI wires
        the preset-to-device path (plan 03-04).

        Args:
            prompt: Natural-language tone description.
            catalog: BlockCatalog providing the full block enum for the system prompt.
            planner: BlockPlanner instance used to run validate_structure() on
                     each generated ToneSpec.
            artist_profile: Optional ArtistProfile to bias generation.

        Returns:
            ToneSpec that passed validate_structure() (empty violations list).

        Raises:
            GenerationError: All MAX_RETRIES attempts produced structurally
                             invalid ToneSpecs. .last_attempt_errors contains
                             every collected violation string.

        Security (T-03-06): tool_choice forces structured output.
        Security (T-03-08): Hard cap at MAX_RETRIES=3 — no retry storm.
        """
        all_attempt_errors: list[list[str]] = []

        for _attempt in range(MAX_RETRIES):
            prior = all_attempt_errors[-1] if all_attempt_errors else None
            try:
                spec = self._single_attempt(prompt, catalog, artist_profile, prior)
            except (TypeError, KeyError, ValueError) as exc:
                # LLM returned malformed structure (e.g. effects as strings not objects).
                # Treat as a validation failure so the retry loop can self-correct.
                all_attempt_errors.append([f"Parse error: {exc}"])
                continue
            violations = planner.validate_structure(spec, catalog=catalog)
            if not violations:
                return spec  # success — first valid ToneSpec wins
            all_attempt_errors.append(violations)

        # All retries exhausted — flatten all violation strings and raise
        flat_errors = [v for attempt_errs in all_attempt_errors for v in attempt_errs]
        raise GenerationError(
            f"Generation failed after {MAX_RETRIES} attempts",
            last_attempt_errors=flat_errors,
        )
