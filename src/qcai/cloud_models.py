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
    Fields marked ASSUMED must be verified against live API in Wave 0.
    """

    id: str                            # Cortex Cloud item ID (for qc download <id>)
    name: str
    author: str
    rating: float                      # e.g. 4.7 — [ASSUMED field name]
    item_type: str                     # "preset" | "capture"
    description: str = ""             # [ASSUMED — may be absent from search API]
    block_count: Optional[int] = None  # [ASSUMED — may require detail page call]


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
