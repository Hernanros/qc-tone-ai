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
