"""Real WAV and AIFF metadata fixtures, generated from 0.1s of PCM silence."""

import struct
import wave
from pathlib import Path

import pytest
from mutagen.aiff import AIFF
from mutagen.id3 import TALB, TBPM, TCON, TIT2, TKEY, TPE1
from mutagen.wave import WAVE

from djdeck.cli import inspect_file


def _chunk(name: bytes, payload: bytes) -> bytes:
    return name + struct.pack(">I", len(payload)) + payload + b"\0" * (len(payload) % 2)


def _fixture(path: Path):
    silence = b"\0" * 1600
    if path.suffix == ".wav":
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 8000, 800, "NONE", "not compressed"))
            wav.writeframes(silence)
        return WAVE(path)
    sample_rate = bytes.fromhex("400bfa00000000000000")  # IEEE 80-bit 8000 Hz
    common = struct.pack(">hIh", 1, 800, 16) + sample_rate
    data = b"AIFF" + _chunk(b"COMM", common) + _chunk(b"SSND", b"\0" * 8 + silence)
    path.write_bytes(_chunk(b"FORM", data))
    return AIFF(path)


@pytest.mark.parametrize("extension", [".wav", ".aiff"])
@pytest.mark.parametrize("tagged", [True, False])
def test_real_metadata_container(tmp_path, extension, tagged):
    path = tmp_path / ("silence" + extension)
    audio = _fixture(path)
    if tagged:
        audio.add_tags()
        for frame, value in [
            (TIT2, "Fixture title"), (TPE1, "Fixture artist"),
            (TALB, "Fixture album"), (TCON, "Test genre"),
            (TBPM, "123"), (TKEY, "Am"),
        ]:
            audio.tags.add(frame(encoding=3, text=[value]))
        audio.save()
    original = path.read_bytes()
    row = inspect_file(path, tmp_path)

    assert row["path"] == path.name
    assert row["duration_seconds"] == "0.10"
    assert row["file_size_bytes"] == str(len(original))
    if tagged:
        assert [row[k] for k in ("title", "artist", "album", "genre", "bpm", "key")] == [
            "Fixture title", "Fixture artist", "Fixture album", "Test genre", "123", "Am",
        ]
        assert row["status"] == "ok"
        assert row["missing_fields"] == ""
    else:
        assert all(row[k] == "" for k in ("title", "artist", "album", "genre", "bpm", "key"))
        assert row["status"] == "needs_review"
        assert row["missing_fields"] == "title,artist"
    assert path.read_bytes() == original
