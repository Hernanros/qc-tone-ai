"""Typed exceptions for the QC Tone AI knowledge base layer.

All exceptions carry the looked-up identifier as an attribute so callers
can format their own error messages without string parsing.
"""


class BlockNotFoundError(KeyError):
    """Raised when a block_hash has no entry in the catalog."""

    def __init__(self, block_hash: int):
        super().__init__(f"Block hash 0x{block_hash:08X} not in catalog")
        self.block_hash = block_hash


class ArtistNotFoundError(KeyError):
    """Raised when an artist_id or partial name matches no catalog entry."""


class CatalogVersionError(RuntimeError):
    """Raised when the catalog schema version is incompatible."""


class CatalogParseError(ValueError):
    """Raised when ModelRepo.xml cannot be parsed (malformed XML or bad payload)."""


# ---------------------------------------------------------------------------
# Phase 3 — AI Generation error types
# ---------------------------------------------------------------------------


class QCToneAIError(Exception):
    """Root exception for QC Tone AI.

    All project-specific exceptions inherit from this class so callers can
    catch all project errors with a single except clause.
    """


class GenerationError(QCToneAIError):
    """LLM returned invalid output after the 3-retry loop.

    Raised by ToneDirector when all retry attempts are exhausted and the
    LLM has not produced a structurally valid ToneSpec.
    """

    def __init__(self, message: str, last_attempt_errors: list = None):
        super().__init__(message)
        self.last_attempt_errors = last_attempt_errors or []


class ValidationError(QCToneAIError):
    """Structural validation failed.

    Raised by BlockPlanner when the ToneSpec violates structural rules
    (e.g. no amp block, no cab block, duplicate categories).
    """

    def __init__(self, message: str, violations: list = None):
        super().__init__(message)
        self.violations = violations or []


class SlotOccupiedError(QCToneAIError):
    """The target slot already contains a preset — refuse to overwrite.

    qc push only writes to empty slots. The user must choose an unoccupied
    slot or clear the existing preset on the device first.
    """


class NoAvailableSlotError(QCToneAIError):
    """Banks G and H are full — no slot available to save a generated preset.

    Per D-10: message text is fixed so CLI can display it verbatim.
    """

    _DEFAULT_MSG = (
        "Banks G and H are full. Move a preset in Cortex Control to free a slot."
    )

    def __init__(self, message: str = None):
        super().__init__(message if message is not None else self._DEFAULT_MSG)


# ---------------------------------------------------------------------------
# Phase 4 — Cortex Cloud error types
# ---------------------------------------------------------------------------


class CloudError(QCToneAIError):
    """Playwright or HTTP failure during Cortex Cloud automation.

    Wraps exceptions from playwright.sync_api and httpx into the project
    error hierarchy so CLI can catch with a single `except QCToneAIError`.
    """


class SelectorDriftError(CloudError):
    """A Playwright selector timed out — Neural DSP redeployed the frontend.

    Raised by CloudBrowser whenever wait_for_selector() fails (D-11).
    Signals that cloud_browser.py selectors need manual verification
    against the live site (see PITFALLS.md Pitfall 2 and Pitfall 7).
    """
