"""Read-only music-library inspection tools for DJs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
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
        required = ("title", "artist")
        missing = [name for name in required if not row[name]]
        row["missing_fields"] = ",".join(missing)
        row["status"] = "needs_review" if missing else "ok"
    except (OSError, ValueError, TypeError, RuntimeError):
        row["status"] = "unreadable"
        row["missing_fields"] = "metadata"
    return row


def scan_folder(folder: Path) -> list[dict[str, str]]:
    """Return deterministic metadata rows for supported files beneath folder."""
    root = folder.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Not a directory: {folder}")
    paths = (
        path for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    return [inspect_file(path, root) for path in sorted(paths, key=lambda p: p.as_posix().casefold())]


def find_duplicates(folder: Path, rows: list[dict[str, str]]) -> list[list[str]]:
    """Group byte-identical files using SHA-256; reads file contents but never changes them."""
    root = folder.expanduser().resolve()
    by_hash: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        path = root / Path(row["path"])
        try:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            by_hash[digest.hexdigest()].append(row["path"])
        except OSError:
            continue
    return [sorted(paths) for paths in by_hash.values() if len(paths) > 1]


def write_csv(rows: list[dict[str, str]], destination: Path) -> None:
    """Write a spreadsheet-friendly UTF-8 CSV report."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(rows: list[dict[str, str]], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_m3u(rows: list[dict[str, str]], destination: Path, music_root: Path) -> None:
    """Export a portable extended M3U playlist with paths relative to the playlist file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    playlist_dir = destination.expanduser().resolve().parent
    root = music_root.expanduser().resolve()
    lines = ["#EXTM3U"]
    for row in rows:
        source = (root / Path(row["path"])).resolve()
        try:
            relative = Path(__import__("os").path.relpath(source, playlist_dir)).as_posix()
        except ValueError:
            relative = source.as_posix()
        duration = int(float(row["duration_seconds"])) if row["duration_seconds"] else -1
        label = " - ".join(part for part in (row["artist"], row["title"]) if part) or source.stem
        lines.extend((f"#EXTINF:{duration},{label}", relative))
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    args = parser.parse_args(argv)

    try:
        rows = scan_folder(args.folder)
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
