# Contributing to DJ Deck

Thanks for considering a contribution. DJ Deck aims to make DJ music-library workflows safer and more reliable.

## Ways to contribute

- Reproduce and report bugs with clear steps.
- Improve documentation and cross-platform installation.
- Add tests for supported metadata formats and edge cases.
- Improve metadata quality checks without silently guessing values.
- Propose playlist interoperability improvements backed by sample files that you have the right to share.

## Development setup

Python 3.10+ is required.

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## Pull request expectations

1. Explain the user problem and why the change is useful.
2. Keep pull requests focused and reasonably small.
3. Add or update tests for behavior changes.
4. Document supported formats, limitations, and platform differences.
5. Do not include copyrighted audio, private music collections, credentials, tokens, or personal file paths.
6. Preserve read-only behavior unless a separately reviewed feature explicitly requests a safe, preview-first write operation.

## Code and data safety

The default scanner must not modify source audio files. Any future feature that changes a user's library must require explicit opt-in, show a preview, handle collisions safely, and provide a recovery strategy.

## Reporting bugs

Include your operating system, Python version, DJ Deck version or commit, command used, expected behavior, actual behavior, and a minimal reproduction. Remove private names and paths from logs before posting.
