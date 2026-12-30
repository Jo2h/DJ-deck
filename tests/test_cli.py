from pathlib import Path

import pytest

from djdeck.cli import scan_folder


def test_scan_rejects_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Not a directory"):
        scan_folder(tmp_path / "does-not-exist")


def test_scan_empty_directory(tmp_path: Path) -> None:
    assert scan_folder(tmp_path) == []


def test_scan_ignores_non_audio_files(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("not music", encoding="utf-8")
    assert scan_folder(tmp_path) == []
