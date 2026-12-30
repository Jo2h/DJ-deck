from pathlib import Path

from djdeck import cli


def test_scan_rejects_missing_directory(tmp_path: Path) -> None:
    try:
        cli.scan_folder(tmp_path / "missing")
    except ValueError as exc:
        assert "Not a directory" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_scan_empty_directory(tmp_path: Path) -> None:
    assert cli.scan_folder(tmp_path) == []


def test_scan_ignores_non_audio_files(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("not music", encoding="utf-8")
    assert cli.scan_folder(tmp_path) == []


def test_scan_finds_supported_files_and_is_deterministic(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "b.mp3").write_bytes(b"audio-b")
    (tmp_path / "A.FLAC").write_bytes(b"audio-a")
    (tmp_path / "ignore.txt").write_text("x", encoding="utf-8")

    def fake_inspect(path: Path, root: Path) -> dict[str, str]:
        return {"path": path.relative_to(root).as_posix()}

    monkeypatch.setattr(cli, "inspect_file", fake_inspect)
    rows = cli.scan_folder(tmp_path)
    assert [row["path"] for row in rows] == ["A.FLAC", "b.mp3"]


def test_inspect_file_marks_unreadable(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "broken.mp3"
    audio_file.write_bytes(b"not really audio")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    row = cli.inspect_file(audio_file, tmp_path)
    assert row["status"] == "unreadable"
    assert row["path"] == "broken.mp3"


def test_duplicate_detection_groups_identical_files(tmp_path: Path) -> None:
    first = tmp_path / "first.mp3"
    second = tmp_path / "second.mp3"
    first.write_bytes(b"same bytes")
    second.write_bytes(b"same bytes")
    rows = [{"path": "first.mp3"}, {"path": "second.mp3"}]
    assert cli.find_duplicates(tmp_path, rows) == [["first.mp3", "second.mp3"]]


def test_csv_export_has_header_and_utf8_bom(tmp_path: Path) -> None:
    destination = tmp_path / "reports" / "library.csv"
    cli.write_csv([], destination)
    content = destination.read_bytes()
    assert content.startswith(b"\xef\xbb\xbf")
    assert b"path,title,artist" in content


def test_json_export_is_utf8(tmp_path: Path) -> None:
    destination = tmp_path / "library.json"
    cli.write_json([{"title": "שלום"}], destination)
    assert "שלום" in destination.read_text(encoding="utf-8")


def test_m3u_export(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"x")
    playlist = tmp_path / "set.m3u8"
    rows = [{"path": "track.mp3", "artist": "Artist", "title": "Track", "duration_seconds": "123.8"}]
    cli.write_m3u(rows, playlist, music)
    text = playlist.read_text(encoding="utf-8")
    assert text.startswith("#EXTM3U\n")
    assert "#EXTINF:123,Artist - Track" in text
    assert "music/track.mp3" in text
