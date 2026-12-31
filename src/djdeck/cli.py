"""Read-only music-library inspection tools for DJs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import stat
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from mutagen import File as MutagenFile

SUPPORTED_EXTENSIONS = {
    ".mp3", ".flac", ".m4a", ".mp4", ".ogg", ".opus",
    ".wav", ".aiff", ".aif", ".ape",
}
FIELDS = (
    "path", "title", "artist", "album", "genre", "bpm", "key",
    "duration_seconds", "file_size_bytes", "status", "missing_fields",
)


def _first(tags: Any, *names: str) -> str:
    """Return the first non-empty tag value, handling Mutagen's easy and raw tags."""
    if not tags:
        return ""
    for name in names:
        value = tags.get(name)
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            value = value[0] if value else ""
        if value is None:
            continue
        result = str(value).strip()
        if result:
            return result
    return ""


def inspect_file(path: Path, root: Path) -> dict[str, str]:
    """Read common tags from one audio file. Never writes to the file."""
    row = {field: "" for field in FIELDS}
    row["path"] = path.relative_to(root).as_posix()
    try:
        row["file_size_bytes"] = str(path.stat().st_size)
        audio = MutagenFile(path, easy=True)
        if audio is None:
            row["status"] = "unreadable"
            row["missing_fields"] = "title,artist,album,genre,bpm,key,duration_seconds"
            return row
        tags = audio.tags or {}
        row["title"] = _first(tags, "title", "TIT2")
        row["artist"] = _first(tags, "artist", "TPE1")
        row["album"] = _first(tags, "album", "TALB")
        row["genre"] = _first(tags, "genre", "TCON")
        row["bpm"] = _first(tags, "bpm", "TBPM")
        row["key"] = _first(tags, "initialkey", "key", "TKEY")
        if audio.info and getattr(audio.info, "length", None) is not None:
            duration = float(audio.info.length)
            if duration >= 0:
                row["duration_seconds"] = f"{duration:.2f}"
        missing = [name for name in ("title", "artist") if not row[name]]
        row["missing_fields"] = ",".join(missing)
        row["status"] = "needs_review" if missing else "ok"
    except Exception:  # noqa: BLE001
        # A corrupt or unsupported file should not abort an entire library scan.
        row["status"] = "unreadable"
        row["missing_fields"] = "metadata"
    return row


def scan_folder(folder: Path) -> list[dict[str, str]]:
    """Return deterministic metadata rows for supported regular files beneath folder."""
    root = folder.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Not a directory: {folder}")
    paths = (
        path for path in root.rglob("*")
        if not path.is_symlink() and path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    return [
        inspect_file(path, root)
        for path in sorted(paths, key=lambda item: item.as_posix().casefold())
    ]


def find_duplicates(folder: Path, rows: list[dict[str, str]]) -> list[list[str]]:
    """Group byte-identical files using SHA-256; reads file contents but never changes them."""
    root = folder.expanduser().resolve()
    by_hash: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        relative = Path(row["path"])
        if relative.is_absolute() or ".." in relative.parts:
            continue
        path = root / relative
        try:
            if path.is_symlink() or not path.is_file():
                continue
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            by_hash[digest.hexdigest()].append(row["path"])
        except OSError:
            continue
    return sorted(
        (sorted(paths) for paths in by_hash.values() if len(paths) > 1),
        key=lambda group: group[0].casefold(),
    )


def _safe_output(destination: Path, source_files: set[Path]) -> Path:
    """Reject an output path that resolves to one of the scanned source files."""
    target = destination.expanduser().resolve()
    if target in source_files:
        raise ValueError(f"Refusing to overwrite a scanned audio file: {destination}")
    return target


def write_csv(rows: list[dict[str, str]], destination: Path) -> None:
    """Write a spreadsheet-friendly UTF-8 CSV report."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(rows: list[dict[str, str]], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def write_m3u(rows: list[dict[str, str]], destination: Path, music_root: Path) -> None:
    """Export an extended M3U playlist with paths relative to the playlist file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    playlist_dir = destination.expanduser().resolve().parent
    root = music_root.expanduser().resolve()
    lines = ["#EXTM3U"]
    for row in rows:
        relative_source = Path(row["path"])
        if relative_source.is_absolute() or ".." in relative_source.parts:
            continue
        source = (root / relative_source).resolve()
        try:
            relative = Path(os.path.relpath(source, playlist_dir)).as_posix()
        except ValueError:
            relative = source.as_posix()
        if relative.startswith("#"):
            relative = "./" + relative  # Keep a filename from becoming a playlist comment.
        duration_text = row.get("duration_seconds", "")
        try:
            duration = int(float(duration_text)) if duration_text else -1
        except (TypeError, ValueError, OverflowError):
            duration = -1
        label = " - ".join(
            part.replace("\r", " ").replace("\n", " ")
            for part in (row.get("artist", ""), row.get("title", "")) if part
        ) or source.stem
        lines.extend((f"#EXTINF:{duration},{label}", relative))
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _reserved_windows_name(part: str) -> bool:
    if hasattr(os.path, "isreserved"):  # Python 3.13+
        return os.path.isreserved(part)
    return part.endswith((" ", ".")) or Path(part).is_reserved() or any(c in part for c in '<>"|?*')


def _playlist_track(entry: str, playlist_dir: Path, root: Path) -> tuple[str, str]:
    """Check a local path without opening audio or following links from the playlist."""
    path = Path(entry)
    if (
        entry.replace("\\", "/").startswith("//")
        or entry.endswith(("/", "\\"))
        or (path.anchor and not path.is_absolute())
        or ":" in entry[len(path.drive):]
        or ("\\" in entry and os.name != "nt")
        or any(ord(char) < 32 for char in entry)
    ):
        raise ValueError("expected a local audio path")

    # Exports can start with ../ when the playlist lives beside the library.
    # Normalize lexically before making any filesystem queries about an entry.
    candidate = Path(os.path.normpath(playlist_dir / path))
    if not candidate.is_relative_to(root):
        raise ValueError("path outside music root")
    relative = candidate.relative_to(root)
    if relative.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("unsupported audio file extension")
    if os.name == "nt" and any(_reserved_windows_name(part) for part in relative.parts):
        raise ValueError("reserved Windows filename")

    current = root
    for part in relative.parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return relative.as_posix(), "missing"
        # Junctions are reparse points on Windows, including on Python 3.10/3.11.
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("links and reparse points are not allowed")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected a regular audio file")
    return relative.as_posix(), "ok"


def read_m3u(playlist: Path, music_root: Path) -> list[dict[str, str]]:
    """Import playlist order, labels and durations into a root-relative inventory."""
    root = music_root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {music_root}")
    playlist = playlist.expanduser()
    if playlist.suffix.lower() not in {".m3u", ".m3u8"} or not playlist.is_file():
        raise ValueError(f"Expected an M3U or M3U8 file: {playlist}")
    playlist_dir = playlist.parent.resolve()
    rows = []
    duration = label = ""
    metadata_line = None
    with playlist.open(encoding="utf-8-sig") as lines:
        for number, raw in enumerate(lines, 1):
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#EXTINF"):
                if metadata_line is not None:
                    raise ValueError(f"Line {metadata_line}: #EXTINF without a track")
                match = re.fullmatch(r"#EXTINF:(-1|[0-9]+(?:\.[0-9]+)?),(.*)", line)
                if not match:
                    raise ValueError(f"Line {number}: malformed #EXTINF")
                duration, label = match.groups()
                metadata_line = number
            elif not line.startswith("#"):
                try:
                    path, status = _playlist_track(line, playlist_dir, root)
                except (ValueError, OSError) as exc:
                    raise ValueError(f"Line {number}: {exc}") from exc
                rows.append({
                    "path": path, "status": status, "duration_seconds": duration, "label": label,
                })
                duration = label = ""
                metadata_line = None
    if metadata_line is not None:
        raise ValueError(f"Line {metadata_line}: #EXTINF without a track")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="djdeck",
        description="Inspect a DJ music library without changing audio files.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan = subparsers.add_parser("scan", help="Scan a folder and export metadata reports.")
    scan.add_argument("folder", type=Path, help="Folder containing music files")
    scan.add_argument("--csv", dest="csv_path", type=Path, help="Write a CSV report")
    scan.add_argument("--json", dest="json_path", type=Path, help="Write a JSON report")
    scan.add_argument("--m3u", dest="m3u_path", type=Path, help="Export an M3U playlist")
    scan.add_argument(
        "--duplicates", action="store_true",
        help="Find byte-identical files with SHA-256 (reads full files; no changes made)",
    )
    playlist = subparsers.add_parser("import-m3u", help="Read a local playlist as JSON.")
    playlist.add_argument("playlist", type=Path, help="UTF-8 M3U or M3U8 file")
    playlist.add_argument("--music-root", type=Path, required=True, help="Allowed music folder")
    args = parser.parse_args(argv)

    if args.command == "import-m3u":
        try:
            rows = read_m3u(args.playlist, args.music_root)
        except (OSError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(rows, indent=2))
        return 1 if any(row["status"] == "missing" for row in rows) else 0

    try:
        rows = scan_folder(args.folder)
        source_files = {
            (args.folder.expanduser().resolve() / Path(row["path"])).resolve()
            for row in rows
        }
        for output in (args.csv_path, args.json_path, args.m3u_path):
            if output is not None:
                _safe_output(output, source_files)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    needs_review = sum(row["status"] != "ok" for row in rows)
    print(f"Scanned {len(rows)} supported audio file(s).")
    print(f"Files needing review: {needs_review}")
    if args.csv_path:
        write_csv(rows, args.csv_path)
        print(f"CSV report written to: {args.csv_path}")
    if args.json_path:
        write_json(rows, args.json_path)
        print(f"JSON report written to: {args.json_path}")
    if args.m3u_path:
        write_m3u(rows, args.m3u_path, args.folder)
        print(f"M3U playlist written to: {args.m3u_path}")
    if args.duplicates:
        groups = find_duplicates(args.folder, rows)
        print(f"Duplicate groups (byte-identical): {len(groups)}")
        for group in groups:
            print("  " + " | ".join(group))
    if not any((args.csv_path, args.json_path, args.m3u_path, args.duplicates)):
        print(json.dumps(rows[:10], indent=2, ensure_ascii=False))
        if len(rows) > 10:
            print(f"... {len(rows) - 10} more row(s); use an export option to save all.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
