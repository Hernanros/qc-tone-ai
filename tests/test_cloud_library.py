"""Tests for CloudLibrary.

CloudLibrary handles local file I/O for ~/.qcai/cloud/ (D-01, D-02).
Flat directory structure: presets/*.pb, captures/*.json.
No manifest, no SQLite — one file per download.
"""
from __future__ import annotations

import json
import pathlib
from unittest.mock import patch

import pytest

from qcai.cloud_library import CloudLibrary, PRESETS_DIR, CAPTURES_DIR


class TestCloudLibrarySave:
    """Tests for CloudLibrary save operations (Task 1 behaviors)."""

    def test_save_preset_creates_flat_structure(self, tmp_path):
        """save_preset() returns a Path with .pb suffix in PRESETS_DIR; file exists; content equals input bytes."""
        fake_data = b"\x50\x42fakepb"
        with patch("qcai.cloud_library.PRESETS_DIR", tmp_path / "presets"):
            lib = CloudLibrary()
            dest = lib.save_preset("Plexi Crunch", fake_data)

        assert dest.exists(), "Destination file must be created"
        assert dest.suffix == ".pb", f"Expected .pb suffix, got {dest.suffix!r}"
        assert dest.parent == tmp_path / "presets", (
            f"Expected parent to be PRESETS_DIR, got {dest.parent}"
        )
        assert dest.read_bytes() == fake_data, "File content must equal input bytes"

    def test_save_preset_sanitizes_path_traversal(self, tmp_path):
        """save_preset('../etc/passwd', ...) stores file in PRESETS_DIR with slashes replaced."""
        with patch("qcai.cloud_library.PRESETS_DIR", tmp_path / "presets"):
            lib = CloudLibrary()
            dest = lib.save_preset("../etc/passwd", b"x")

        # File must be inside PRESETS_DIR (not escaped to /etc)
        assert dest.parent == tmp_path / "presets", (
            f"Path traversal: file escaped PRESETS_DIR to {dest.parent}"
        )
        # Filename: slashes replaced with underscores
        assert dest.name == ".._etc_passwd.pb", (
            f"Expected '.._etc_passwd.pb', got {dest.name!r}"
        )

    def test_save_capture_meta_writes_json(self, tmp_path):
        """save_capture_meta() writes JSON with both keys; file is valid JSON."""
        capture_hash = "a" * 64
        meta = {"hash": capture_hash, "name": "My Capture"}

        with patch("qcai.cloud_library.CAPTURES_DIR", tmp_path / "captures"):
            lib = CloudLibrary()
            dest = lib.save_capture_meta("My Capture", meta)

        assert dest.exists(), "Capture metadata file must be created"
        assert dest.suffix == ".json", f"Expected .json suffix, got {dest.suffix!r}"

        loaded = json.loads(dest.read_text(encoding="utf-8"))
        assert loaded["hash"] == capture_hash, "hash key must be in JSON"
        assert loaded["name"] == "My Capture", "name key must be in JSON"

    def test_list_presets_empty_when_dir_absent(self, tmp_path):
        """list_presets() returns [] when PRESETS_DIR does not exist (no FileNotFoundError)."""
        absent_dir = tmp_path / "no_presets_here"
        # Confirm the directory does not exist
        assert not absent_dir.exists()

        with patch("qcai.cloud_library.PRESETS_DIR", absent_dir):
            result = CloudLibrary.list_presets()

        assert result == [], f"Expected [], got {result!r}"

    def test_list_presets_sorted(self, tmp_path):
        """list_presets() returns .pb files sorted alphabetically."""
        presets_dir = tmp_path / "presets"
        presets_dir.mkdir(parents=True)
        # Create files in reverse order to test sorting
        (presets_dir / "zzz.pb").write_bytes(b"z")
        (presets_dir / "aaa.pb").write_bytes(b"a")
        (presets_dir / "mmm.pb").write_bytes(b"m")

        with patch("qcai.cloud_library.PRESETS_DIR", presets_dir):
            result = CloudLibrary.list_presets()

        names = [p.name for p in result]
        assert names == ["aaa.pb", "mmm.pb", "zzz.pb"], (
            f"Expected sorted list, got {names!r}"
        )

    def test_save_preset_mkdir_on_first_write(self, tmp_path):
        """When PRESETS_DIR does not exist, save_preset() creates it (parents=True)."""
        new_dir = tmp_path / "deep" / "presets"
        assert not new_dir.exists(), "Pre-condition: directory must not exist"

        with patch("qcai.cloud_library.PRESETS_DIR", new_dir):
            lib = CloudLibrary()
            dest = lib.save_preset("Test", b"bytes")

        assert new_dir.exists(), "PRESETS_DIR must be created by save_preset()"
        assert dest.exists(), "Destination file must exist after save"
