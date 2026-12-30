# DJ Deck

**Open-source tools for a cleaner, safer DJ music-library workflow.**

DJ Deck is an early-stage project to help DJs inspect, understand, and organize local music libraries. The first milestone is a dependable library-inspection CLI: scan supported audio files, read available tags, identify missing metadata, and export a CSV report.

> Status: early development. This repository does not yet claim production readiness, large-scale adoption, or compatibility with specific DJ applications.

## First milestone

- Recursively scan a local music folder.
- Read common audio tags (title, artist, album, genre, BPM, key, duration).
- Report files with missing useful metadata.
- Export a portable CSV report.
- Keep the first release read-only: it does not move, rename, download, or modify audio files.

## Requirements

- Python 3.10+
- [Mutagen](https://mutagen.readthedocs.io/) (installed automatically)

## Install for development

```bash
git clone https://github.com/Jo2h/DJ-deck.git
cd DJ-deck
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Usage

Scan a folder and print a summary:

```bash
djdeck scan "/path/to/music"
```

Export a CSV report:

```bash
djdeck scan "/path/to/music" --csv library-report.csv
```

The scanner supports MP3, FLAC, M4A/MP4, OGG, Opus, WAV, AIFF, and APE files where Mutagen can read their metadata. Missing or unreadable tags are reported as empty fields; files are not changed.

## Project principles

1. **Read-only by default.** Never alter a user's music collection without a clearly requested, previewable operation.
2. **Honest metadata.** Distinguish missing tags from guessed values.
3. **Portable output.** Prefer open formats such as CSV and JSON.
4. **Tested changes.** Add tests for parsing, edge cases, and file handling.
5. **Community-first.** Keep setup simple, document limitations, and welcome reproducible bug reports.

## Roadmap

- [x] Initial repository and project documentation
- [ ] Read-only library scanner and CSV export
- [ ] Automated tests and continuous integration
- [ ] Duplicate detection based on file hashes (opt-in, read-only)
- [ ] Playlist import/export adapters
- [ ] Carefully reviewed, preview-first organization features

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports should include the operating system, Python version, a minimal reproduction, and logs with personal file paths removed.

## License

MIT. See [LICENSE](LICENSE).
