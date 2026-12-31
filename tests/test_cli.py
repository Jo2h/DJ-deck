import json
import os
from pathlib import Path

import pytest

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


def test_scan_skips_symlinks(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-track.mp3"
    outside.write_bytes(b"external")
    link = tmp_path / "linked.mp3"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        return
    assert cli.scan_folder(tmp_path) == []


def test_inspect_file_marks_unreadable(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "broken.mp3"
    audio_file.write_bytes(b"not really audio")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    row = cli.inspect_file(audio_file, tmp_path)
    assert row["status"] == "unreadable"
    assert row["path"] == "broken.mp3"


def test_first_tag_ignores_empty_values() -> None:
    assert cli._first({"title": ["  "], "TIT2": ["Fallback"]}, "title", "TIT2") == "Fallback"
    assert cli._first({}, "title") == ""


def test_duplicate_detection_groups_identical_files(tmp_path: Path) -> None:
    first = tmp_path / "first.mp3"
    second = tmp_path / "second.mp3"
    first.write_bytes(b"same bytes")
    second.write_bytes(b"same bytes")
    rows = [{"path": "first.mp3"}, {"path": "second.mp3"}]
    assert cli.find_duplicates(tmp_path, rows) == [["first.mp3", "second.mp3"]]


def test_duplicate_detection_ignores_path_traversal(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.mp3"
    outside.write_bytes(b"private")
    rows = [{"path": "../outside.mp3"}, {"path": "../outside-copy.mp3"}]
    assert cli.find_duplicates(tmp_path, rows) == []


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


def test_m3u_export_sanitizes_newlines_and_invalid_duration(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"x")
    playlist = tmp_path / "set.m3u8"
    rows = [{"path": "track.mp3", "artist": "Artist\n#EXTINF:999,Evil", "title": "Track",
             "duration_seconds": "not-a-number"}]
    cli.write_m3u(rows, playlist, music)
    text = playlist.read_text(encoding="utf-8")
    assert "Artist #EXTINF:999,Evil - Track" in text
    assert text.splitlines() == [
        "#EXTM3U",
        "#EXTINF:-1,Artist #EXTINF:999,Evil - Track",
        "music/track.mp3",
    ]
    assert "#EXTINF:-1," in text


def test_m3u_round_trip(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "café.mp3").write_bytes(b"first")
    (music / "live.flac").write_bytes(b"second")
    playlist = tmp_path / "sets" / "set.m3u8"
    first = {"path": "café.mp3", "artist": "DJ", "title": "Mix, 1", "duration_seconds": "42.8"}
    cli.write_m3u([first, {"path": "live.flac"}, first], playlist, music)

    expected = {
        "path": "café.mp3", "status": "ok", "duration_seconds": "42", "label": "DJ - Mix, 1",
    }
    assert cli.read_m3u(playlist, music) == [
        expected,
        {"path": "live.flac", "status": "ok", "duration_seconds": "-1", "label": "live"},
        expected,
    ]


def test_m3u_round_trip_filename_starting_with_hash(tmp_path: Path) -> None:
    (tmp_path / "#1.mp3").write_bytes(b"track")
    playlist = tmp_path / "set.m3u"
    cli.write_m3u([{"path": "#1.mp3"}], playlist, tmp_path)
    assert cli.read_m3u(playlist, tmp_path)[0]["path"] == "#1.mp3"


def test_import_m3u_utf8_comments_and_missing_track(tmp_path: Path, capsys) -> None:
    music = tmp_path / "music"
    music.mkdir()
    track = music / "雪.FLAC"
    track.write_bytes(b"untouched")
    playlist = tmp_path / "set.M3U"
    playlist.write_text(
        "#EXTM3U\n\n#EXTINF:1.5,雪, live\n# comment\nmusic/雪.FLAC\nmusic/lost.mp3\n",
        encoding="utf-8-sig",
    )
    result = cli.main(["import-m3u", str(playlist), "--music-root", str(music)])
    assert result == 1
    assert json.loads(capsys.readouterr().out) == [
        {"path": "雪.FLAC", "status": "ok", "duration_seconds": "1.5", "label": "雪, live"},
        {"path": "lost.mp3", "status": "missing", "duration_seconds": "", "label": ""},
    ]
    assert track.read_bytes() == b"untouched"


def test_import_m3u_only_opens_playlist(tmp_path: Path, monkeypatch, capsys) -> None:
    track = tmp_path / "track.mp3"
    track.write_bytes(b"music")
    playlist = tmp_path / "set.m3u8"
    playlist.write_text(track.resolve().as_posix(), encoding="utf-8")
    original_open = Path.open

    def guarded_open(path, mode="r", **kwargs):
        assert path == playlist and mode == "r"
        return original_open(path, mode, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    assert cli.main(["import-m3u", str(playlist), "--music-root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)[0]["path"] == "track.mp3"


@pytest.mark.parametrize("entry", [
    "#EXTINF:abc,Title", "#EXTINF:12", "#EXTINF:-1,Orphan",
    "#EXTINF:2,First\n#EXTINF:3,Second\ntrack.mp3", "bad\x00name.mp3",
    "https://example.invalid/song.mp3", "//server/share/song.mp3", "notes.txt",
])
def test_import_m3u_rejects_malformed_entry_without_partial_output(
    tmp_path: Path, capsys, entry: str,
) -> None:
    playlist = tmp_path / "set.m3u"
    playlist.write_text(f"track.mp3\n{entry}\n", encoding="utf-8")
    assert cli.main(["import-m3u", str(playlist), "--music-root", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Line 2:" in captured.err


def test_import_m3u_rejects_invalid_utf8_and_missing_root(tmp_path: Path, capsys) -> None:
    playlist = tmp_path / "set.m3u8"
    args = ["import-m3u", str(playlist), "--music-root"]
    assert cli.main([*args, str(tmp_path)]) == 2
    assert "Expected an M3U" in capsys.readouterr().err
    playlist.write_bytes(b"\xff.mp3\n")
    assert cli.main([*args, str(tmp_path)]) == 2
    assert "utf-8" in capsys.readouterr().err
    assert cli.main([*args, str(tmp_path / "missing")]) == 2
    assert "Not a directory" in capsys.readouterr().err


@pytest.mark.skipif(os.name != "nt", reason="Windows device names")
def test_import_m3u_rejects_windows_devices(tmp_path: Path) -> None:
    playlist = tmp_path / "set.m3u"
    playlist.write_text("NUL.mp3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="reserved Windows filename"):
        cli.read_m3u(playlist, tmp_path)


def test_import_m3u_rejects_directory_named_like_audio(tmp_path: Path) -> None:
    (tmp_path / "folder.mp3").mkdir()
    playlist = tmp_path / "set.m3u"
    playlist.write_text("folder.mp3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="regular audio file"):
        cli.read_m3u(playlist, tmp_path)


def test_import_m3u_rejects_outside_paths_before_lookup(tmp_path: Path, monkeypatch) -> None:
    music = tmp_path / "music"
    music.mkdir()
    playlist = music / "set.m3u"
    outside = tmp_path / "music-copy" / "outside.mp3"
    original_stat = Path.stat

    def guarded_stat(path, **kwargs):
        assert path not in {outside, outside.parent}
        return original_stat(path, **kwargs)

    monkeypatch.setattr(Path, "stat", guarded_stat)
    for entry in ("../music-copy/outside.mp3", outside.as_posix()):
        playlist.write_text(entry, encoding="utf-8")
        with pytest.raises(ValueError, match="Line 1: path outside music root"):
            cli.read_m3u(playlist, music)


def test_import_m3u_rejects_linked_directory(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    link = music / "linked"
    try:
        link.symlink_to(tmp_path, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("cannot create symbolic links on this system")
    playlist = music / "set.m3u"
    playlist.write_text("linked/outside.mp3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Line 1: links"):
        cli.read_m3u(playlist, music)


def test_safe_output_refuses_source_file(tmp_path: Path) -> None:
    source = tmp_path / "track.mp3"
    source.write_bytes(b"keep me")
    try:
        cli._safe_output(source, {source.resolve()})
    except ValueError as exc:
        assert "Refusing to overwrite" in str(exc)
    else:
        raise AssertionError("expected ValueError")
    assert source.read_bytes() == b"keep me"


def test_main_exports_reports_and_prints_summary(tmp_path: Path, monkeypatch, capsys) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "song.mp3").write_bytes(b"audio")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    csv_path = tmp_path / "out" / "library.csv"
    json_path = tmp_path / "out" / "library.json"
    result = cli.main(["scan", str(music), "--csv", str(csv_path), "--json", str(json_path)])
    assert result == 0
    assert csv_path.exists() and json_path.exists()
    assert "Scanned 1 supported audio file(s)." in capsys.readouterr().out


def test_main_returns_error_for_missing_directory(tmp_path: Path, capsys) -> None:
    result = cli.main(["scan", str(tmp_path / "missing")])
    assert result == 2
    assert "Not a directory" in capsys.readouterr().err


def test_main_refuses_output_that_would_overwrite_audio(tmp_path: Path, monkeypatch, capsys) -> None:
    music = tmp_path / "music"
    music.mkdir()
    source = music / "song.mp3"
    source.write_bytes(b"preserve this audio")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    result = cli.main(["scan", str(music), "--csv", str(source)])
    assert result == 2
    assert source.read_bytes() == b"preserve this audio"
    assert "Refusing to overwrite" in capsys.readouterr().err



def test_inspect_file_reads_existing_metadata_and_duration(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "tagged.mp3"
    audio_file.write_bytes(b"audio")

    class Info:
        length = 98.765

    class Audio:
        def __init__(self) -> None:
            self.tags = {"title": ["Track"], "artist": ["Artist"], "album": ["Album"],
                         "genre": ["Goa"], "bpm": ["138"], "initialkey": ["Am"]}
            self.info = Info()

    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: Audio())
    row = cli.inspect_file(audio_file, tmp_path)
    assert row["status"] == "ok"
    assert row["title"] == "Track"
    assert row["artist"] == "Artist"
    assert row["duration_seconds"] == "98.77"
    assert row["bpm"] == "138"
    assert row["key"] == "Am"


def test_inspect_file_handles_metadata_exception(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "broken.mp3"
    audio_file.write_bytes(b"audio")

    def fail(*args, **kwargs):
        raise OSError("bad metadata")

    monkeypatch.setattr(cli, "MutagenFile", fail)
    row = cli.inspect_file(audio_file, tmp_path)
    assert row["status"] == "unreadable"
    assert row["missing_fields"] == "metadata"


def test_main_prints_preview_when_no_exports_requested(tmp_path: Path, monkeypatch, capsys) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "song.mp3").write_bytes(b"audio")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    result = cli.main(["scan", str(music)])
    output = capsys.readouterr().out
    assert result == 0
    assert '"path": "song.mp3"' in output


def test_main_reports_duplicate_groups(tmp_path: Path, monkeypatch, capsys) -> None:
    music = tmp_path / "music"
    music.mkdir()
    (music / "one.mp3").write_bytes(b"same")
    (music / "two.mp3").write_bytes(b"same")
    monkeypatch.setattr(cli, "MutagenFile", lambda *args, **kwargs: None)
    result = cli.main(["scan", str(music), "--duplicates"])
    assert result == 0
    assert "Duplicate groups (byte-identical): 1" in capsys.readouterr().out
