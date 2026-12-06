"""Cloud data models for Cortex Cloud search and download.

CloudSearchResult is the data contract between CloudBrowser and the CLI.
CloudPreset carries metadata for a downloaded preset.

Layer neutrality: stdlib imports only. No browser automation, no HTTP client,
no protobuf, no USB or device imports. Safe to import from any layer.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CloudSearchResult:
    """One Cortex Cloud search result item.

    Returned by CloudBrowser.search(); displayed by `qc search`.
    Field mapping from live API (verified Wave 0 DevTools):
      productId → id, authorUsername → author, stars/downloads preserved as-is.
    No rating field exists in the API; stars (int) is the closest equivalent.
    """

    id: str           # maps from API field: productId
    name: str
    author: str       # maps from API field: authorUsername
    item_type: str    # "preset" | "capture"
    stars: int = 0    # API field: stars (like count — not a 5-star rating)
    downloads: int = 0
    description: str = ""
    block_count: Optional[int] = None  # absent from search results; requires detail call


@dataclass
class CloudPreset:
    """Metadata for a downloaded Cortex Cloud preset or capture.

    Stored alongside the binary on disk as a sidecar if needed.
    """

    id: str
    name: str
    author: str
    item_type: str                      # "preset" | "capture"
    local_path: str = ""               # Absolute path after download
    capture_hash: Optional[str] = None  # 64-char hash for captures (Critical Finding 2)
