# Contributing to DJ Deck

Thanks for helping improve DJ Deck.

## Before opening a pull request

- Search existing issues to avoid duplicates.
- Explain the user problem and the proposed solution.
- Keep changes focused and include tests for new behavior.
- Never include copyrighted audio, private music collections, credentials, or personal paths in commits.
- Do not add features that modify, move, rename, or delete user files without explicit opt-in and a preview.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## Pull requests

Describe what changed, why it is needed, how it was tested, and any known limitations. Small, reviewable pull requests are preferred.
