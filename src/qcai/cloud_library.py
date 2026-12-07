"""CloudLibrary: Local file I/O for ~/.qcai/cloud/ (D-01, D-02).

Flat directory layout: presets/*.pb for binaries, captures/*.json for
capture metadata sidecars. No manifest, no SQLite — one file per download.

Security:
  - save_preset() and save_capture_meta() sanitize filenames by replacing
    '/' and '\\' with '_' (T-04-07: path traversal prevention).
  - mkdir(parents=True, exist_ok=True) creates directories on first write
    without requiring the user to pre-create them.

Layer neutrality: stdlib only. No playwright, no httpx, no USB imports.
"""

import json
import pathlib

# ---------------------------------------------------------------------------
# Module constants (D-02: flat folder structure)
# ---------------------------------------------------------------------------

CLOUD_DIR = pathlib.Path.home() / ".qcai" / "cloud"
PRESETS_DIR = CLOUD_DIR / "presets"
CAPTURES_DIR = CLOUD_DIR / "captures"


class CloudLibrary:
    """Local file I/O for downloaded Cortex Cloud presets and captures.

    Provides flat directory storage under ~/.qcai/cloud/:
      - presets/*.pb   — raw protobuf binary for each downloaded preset
      - captures/*.json — capture metadata sidecar (name + 64-char hash)

    No manifest or database — files on disk are the state.

    Usage::

        lib = CloudLibrary()
        dest = lib.save_preset("Plexi Crunch", raw_bytes)
        # → ~/.qcai/cloud/presets/Plexi Crunch.pb

        dest = lib.save_capture_meta("My Capture", {"hash": "abc...", "name": "..."})
        # → ~/.qcai/cloud/captures/My Capture.json
    """

    def save_preset(self, name: str, data: bytes) -> pathlib.Path:
        """Write preset binary to ~/.qcai/cloud/presets/<name>.pb.

        Creates PRESETS_DIR if it does not exist (parents=True).
        Sanitizes the filename by replacing path separators with underscores
        to prevent path traversal (T-04-07).

        Args:
            name: Preset display name (used as filename without extension).
            data: Raw binary bytes to write.

        Returns:
            Absolute Path of the file written.
        """
        PRESETS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = name.replace("/", "_").replace("\\", "_")
        dest = PRESETS_DIR / f"{safe_name}.pb"
        dest.write_bytes(data)
        return dest

    def save_capture_meta(self, name: str, meta: dict) -> pathlib.Path:
        """Write capture metadata JSON to ~/.qcai/cloud/captures/<name>.json.

        Creates CAPTURES_DIR if it does not exist (parents=True).
        Sanitizes the filename by replacing path separators with underscores
        to prevent path traversal (T-04-07).

        Args:
            name: Capture display name (used as filename without extension).
            meta: Dictionary with at minimum keys "hash" (64-char hex) and "name".

        Returns:
            Absolute Path of the file written.
        """
        CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = name.replace("/", "_").replace("\\", "_")
        dest = CAPTURES_DIR / f"{safe_name}.json"
        dest.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return dest

    @staticmethod
    def list_presets() -> list[pathlib.Path]:
        """List all .pb files in PRESETS_DIR, sorted alphabetically.

        Returns:
            Sorted list of Path objects; empty list if PRESETS_DIR does not exist
            (never raises FileNotFoundError).
        """
        if not PRESETS_DIR.exists():
            return []
        return sorted(PRESETS_DIR.glob("*.pb"))

    @staticmethod
    def list_captures() -> list[pathlib.Path]:
        """List all .json files in CAPTURES_DIR, sorted alphabetically.

        Returns:
            Sorted list of Path objects; empty list if CAPTURES_DIR does not exist
            (never raises FileNotFoundError).
        """
        if not CAPTURES_DIR.exists():
            return []
        return sorted(CAPTURES_DIR.glob("*.json"))
