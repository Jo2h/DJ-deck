# DJ Deck

**Open-source music-library tools for DJs.**

[![CI](https://github.com/Jo2h/DJ-deck/actions/workflows/ci.yml/badge.svg)](https://github.com/Jo2h/DJ-deck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

DJ Deck starts with a practical problem: DJs often inherit large folders of audio files with inconsistent tags, missing BPM/key information, and no reliable overview of their collection. This repository is building small, dependable tools to inspect and prepare those libraries.

> **Project status:** early-stage, actively developing. The current release is a read-only Python CLI. It is not yet a full desktop DJ application, does not perform audio fingerprinting or BPM/key analysis, and does not claim integration with Rekordbox, Traktor, Serato, or other DJ software.

## What works today

- Recursively scans supported local audio files.
- Reads metadata available in file tags: title, artist, album, genre, BPM, musical key, and duration.
- Flags files missing title/artist tags or files whose metadata cannot be read.
- Exports UTF-8 CSV and JSON reports.
- Exports relative-path M3U playlists and imports M3U/M3U8 playlists as JSON inventories.
- Optionally finds byte-identical duplicates using SHA-256.
- Never edits, moves, renames, downloads, or deletes audio files.
- Skips symbolic links while scanning to avoid unintentionally traversing linked locations.

## Supported formats

MP3, FLAC, M4A/MP4, OGG, Opus, WAV, AIFF, and APE, subject to the metadata support provided by Mutagen and the actual file encoding.

## Quick start

Requires Python 3.10 or newer.

### Windows PowerShell

```powershell
git clone https://github.com/Jo2h/DJ-deck.git
cd DJ-deck
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
djdeck scan "D:\Music" --csv library.csv --json library.json
```

### macOS / Linux

```bash
git clone https://github.com/Jo2h/DJ-deck.git
cd DJ-deck
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
djdeck scan "$HOME/Music" --csv library.csv --json library.json
```

## Commands

```bash
djdeck scan "/path/to/music"
djdeck scan "/path/to/music" --csv library.csv
djdeck scan "/path/to/music" --json library.json
djdeck scan "/path/to/music" --m3u setlist.m3u8
djdeck scan "/path/to/music" --duplicates
djdeck scan "/path/to/music" --csv library.csv --json library.json --m3u setlist.m3u8 --duplicates
```

Duplicate detection reads file contents to calculate SHA-256 hashes. It compares exact bytes, not acoustic similarity: differently encoded copies will not be grouped.

### Import a playlist

```bash
djdeck scan music --m3u sets/friday.m3u8
djdeck import-m3u sets/friday.m3u8 --music-root music
```

The second command prints a JSON array in playlist order, including repeated tracks.
For example, `../music/live.flac` in this playlist becomes `live.flac` in the inventory.
The importer checks file presence without opening audio files or writing to the library.
An `ok` status says the file exists, without assessing its audio or tags.

- Use UTF-8 `.m3u` or `.m3u8` files, with or without a byte-order mark. Blank lines and
  `#` comments are ignored. Prefix a filename starting with `#` with `./`.
- An optional `#EXTINF:seconds,label` applies to the next track. Seconds can be a
  nonnegative number or `-1` for unknown duration. The full label, including commas,
  stays intact. Without this line, `duration_seconds` and `label` are empty strings.
- Relative paths start at the playlist directory. After normalizing `.` and `..`, every
  track must be under the required `--music-root`. Local absolute paths are allowed
  within that root. Use forward slashes for portability. Windows also accepts backslashes.
  URLs, UNC paths, links, Windows reparse points and unsupported audio extensions are rejected.

Exit code `0` means all tracks were found. Code `1` returns the full inventory with
`status` set to `missing` for absent tracks. Code `2` reports an input error on stderr
and emits no inventory. Invalid paths and malformed or unpaired `#EXTINF` lines include
the playlist line number.

## Metadata and analysis: an important distinction

DJ Deck currently **reads metadata already stored in files**. It does not calculate BPM, detect musical key, identify genre, or perform waveform/audio analysis. If a track has no BPM or key tag, the report leaves that field empty rather than inventing a value. Future analysis features will be added only with clear accuracy expectations and tests.

## Safety and privacy

- All scanning is local; no music files are uploaded by this tool.
- The scanner opens audio files for reading only.
- Symbolic links are skipped during scanning.
- Duplicate detection is opt-in because it reads every supported file in full.
- Report paths may contain private filenames and folder structure. Review reports before sharing publicly.
- The CLI does not include telemetry, accounts, or network services.
- Export paths are checked to prevent overwriting scanned audio files.

## Development and quality checks

```bash
python -m pip install -e ".[dev]"
pytest --cov=djdeck --cov-report=term-missing
ruff check .
```

GitHub Actions runs the test suite and lint checks on Ubuntu, Windows, and macOS with Python 3.10, 3.11, and 3.12. CI enforces a minimum 75% branch-aware coverage threshold.

## Contributing

We welcome reproducible bug reports, documentation improvements, and focused pull requests. Start with [CONTRIBUTING.md](CONTRIBUTING.md), read the [Code of Conduct](CODE_OF_CONDUCT.md), and use the GitHub issue forms to propose changes. Beginner-friendly work should be explicitly marked in the issue tracker.

Please do not upload copyrighted audio or private music libraries.

## Security

See [SECURITY.md](SECURITY.md) for responsible vulnerability reporting.

## Support

See [SUPPORT.md](SUPPORT.md) for where to ask questions and report problems.

## Roadmap

- [x] Read-only metadata inventory
- [x] CSV and JSON reports
- [x] M3U playlist export
- [x] Exact duplicate detection
- [x] Automated tests and cross-platform CI
- [x] Contributor, support, and security guidance
- [ ] Cross-platform release builds and installable binaries
- [ ] Better metadata normalization and configurable quality checks
- [ ] Playlist importers and DJ-software compatibility tests
- [ ] Optional BPM/key analysis with documented accuracy and licensing
- [ ] Desktop interface after the core library API stabilizes

Roadmap items are plans, not shipped features. Track progress through GitHub Issues and Releases.

## License

MIT. See [LICENSE](LICENSE).
