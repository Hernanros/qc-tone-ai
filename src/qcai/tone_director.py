"""ToneDirector: LLM-powered prompt-to-ToneSpec converter.

Receives a natural-language tone description and an optional artist profile,
calls the Claude API with structured tool use, and returns a validated ToneSpec.

Security (T-03-01): ANTHROPIC_API_KEY must never be printed or logged.
The Anthropic SDK reads the key from the environment internally.

Wave 0 scope: stub only — full implementation in Wave 1 (plan 03-02).
"""

from qcai.tone_spec import ToneSpec, build_tone_spec_schema  # noqa: F401
from qcai.errors import GenerationError  # noqa: F401


class ToneDirector:
    """Converts natural-language tone prompts into ToneSpec objects via Claude API.

    Usage (Wave 1+):
        director = ToneDirector(api_key="sk-ant-...")
        spec = director.generate("Plini ambient clean with lush reverb", catalog)

    Wave 0 behavior: __init__ stores model name but does NOT instantiate the
    Anthropic client. Wave 1 (plan 03-02) adds API key validation and client init.
    """

    def __init__(self, api_key: str = None, model: str = "claude-haiku-4-5-20251001"):
        """Initialize ToneDirector.

        Args:
            api_key: Anthropic API key. If None, Wave 1 implementation reads
                     from ANTHROPIC_API_KEY env var via SDK. Never log or print.
            model: Claude model ID to use for generation.
        """
        self._model = model
        # api_key stored for Wave 1 — not logged, not printed (T-03-01)
        self._api_key = api_key
        # Note: anthropic.Anthropic() client is NOT instantiated here.
        # Wave 1 (plan 03-02) adds client initialization with key validation.

    def generate(self, prompt: str, block_catalog, artist_profile=None) -> ToneSpec:
        """Generate a ToneSpec from a natural-language prompt.

        Args:
            prompt: Natural-language tone description.
            block_catalog: BlockCatalog instance for valid block hash lookup.
            artist_profile: Optional ArtistProfile to bias generation.

        Returns:
            ToneSpec with validated block hashes and scene configuration.

        Raises:
            GenerationError: LLM returned invalid output after retries.

        Note:
            Implemented in Wave 1 (plan 03-02).
        """
        raise NotImplementedError("Implemented in Wave 1 (plan 03-02)")
