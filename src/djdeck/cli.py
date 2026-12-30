"""Read-only music library scanner and CSV exporter."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from mutagen import File as MutagenFile

SUPPORTED_EXTENSIONS = {
    ".mp3", ".flac", ".m4a", ".mp4", ".ogg", ".opus",
    ".wav", ".aiff", ".aif", ".ape",
}
FIELDS = ("path", "title", "artist", "album", "genre", "bpm", "key", "duration_seconds")


def _first(tags: Any, *names: str) -> str:
    if not tags:
        return ""
    for name in names:
        value = tags.get(name)
        if value is not None:
            if isinstance(value, (list, tuple)):
                value = value[0] if value else ""
            return str(value).strip()
    return ""


def inspect_file(path: Path, root: Path) -> dict[str, str]:
    """Read common tags from one audio file. Never writes to the file."""
    row = {field: "" for field in FIELDS}
    row["path"] = path.relative_to(root).as_posix()
    try:
        audio = MutagenFile(path, easy=True)
        if audio is None:
            return row
        tags = audio.tags or {}
        row["title"] = _first(tags, "title", "TIT2")
        row["artist"] = _first(tags, "artist", "TPE1")
        row["album"] = _first(tags, "album", "TALB")
        row["genre"] = _first(tags, "genre", "TCON")
        row["bpm"] = _first(tags, "bpm", "TBPM")
        row["key"] = _first(tags, "initialkey", "key", "TKEY")
        if audio.info and getattr(audio.info, "length", None) is not None:
            row["duration_seconds"] = f"{float(audio.info.length):.2f}"
    except (OSError, ValueError, TypeError):
        # Keep a row for unreadable files so users can review them.
        pass
    return row


def scan_folder(folder: Path) -> list[dict[str, str]]:
    """Return metadata rows for supported files beneath folder."""
    root = folder.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Not a directory: {folder}")
    paths = sorted(
        (p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS),
        key=lambda p: str(p).casefold(),
    )
    return [inspect_file(path, root) for path in paths]


def write_csv(rows: list[dict[str, str]], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect a DJ music library without changing audio files.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan = subparsers.add_parser("scan", help="Scan a folder and optionally export CSV/JSON.")
    scan.add_argument("folder", type=Path, help="Folder containing music files")
    scan.add_argument("--csv", dest="csv_path", type=Path, help="Write a CSV report")
    scan.add_argument("--json", dest="json_path", type=Path, help="Write a JSON report")
    args = parser.parse_args(argv)

    try:
        rows = scan_folder(args.folder)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    missing = sum(not row["title"] or not row["artist"] for row in rows)
    print(f"Scanned {len(rows)} supported audio file(s).")
    print(f"Files missing title or artist: {missing}")
    if args.csv_path:
        write_csv(rows, args.csv_path)
        print(f"CSV report written to: {args.csv_path}")
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"JSON report written to: {args.json_path}")
    if not args.csv_path and not args.json_path:
        print(json.dumps(rows[:10], indent=2, ensure_ascii=False))
        if len(rows) > 10:
            print(f"... {len(rows) - 10} more row(s); use --csv or --json to export all.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
