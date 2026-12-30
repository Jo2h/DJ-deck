# DJ Deck

**Open-source music-library tools for DJs.**

DJ Deck starts with a practical problem: DJs often inherit large folders of audio files with inconsistent tags, missing BPM/key information, and no reliable overview of their collection. This repository is building small, dependable tools to inspect and prepare those libraries.

> **Project status:** early-stage, actively developing. The current release is a read-only Python CLI. It is not yet a full desktop DJ application, does not perform audio fingerprinting or BPM/key analysis, and does not claim integration with Rekordbox, Traktor, Serato, or other DJ software.

## What works today

- Recursively scans supported local audio files.
- Reads metadata available in file tags: title, artist, album, genre, BPM, musical key, and duration.
- Flags files missing title/artist tags or files whose metadata cannot be read.
- Exports UTF-8 CSV and JSON reports.
- Exports an M3U playlist with relative paths.
- Optionally finds byte-identical duplicates using SHA-256.
- Never edits, moves, renames, downloads, or deletes audio files.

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

## Metadata and analysis: an important distinction

DJ Deck currently **reads metadata already stored in files**. It does not calculate BPM, detect musical key, identify genre, or perform waveform/audio analysis. If a track has no BPM or key tag, the report leaves that field empty rather than inventing a value. Future analysis features will be added only with clear accuracy expectations and tests.

## Safety and privacy

- All scanning is local; no music files are uploaded by this tool.
- The scanner opens audio files for reading only.
- Duplicate detection is opt-in because it reads every supported file in full.
- Reports may contain personal filenames and folder structure. Review them before sharing publicly.
- No telemetry, account, or network service is included in this CLI.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## Roadmap

- [x] Read-only metadata inventory
- [x] CSV and JSON reports
- [x] M3U playlist export
- [x] Exact duplicate detection
- [x] Initial automated tests and CI workflow
- [ ] Cross-platform release builds and installable binaries
- [ ] Better metadata normalization and configurable quality checks
- [ ] Playlist importers and DJ-software compatibility tests
- [ ] Optional BPM/key analysis with documented accuracy and licensing
- [ ] Desktop interface after the core library API stabilizes

Roadmap items are plans, not shipped features. Track progress through GitHub Issues and Releases.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). We welcome bug reports, reproducible test cases, documentation improvements, and focused pull requests. Please do not upload copyrighted audio or private music libraries.

## Security

Please see [SECURITY.md](SECURITY.md) for responsible vulnerability reporting.

## License

MIT. See [LICENSE](LICENSE).
