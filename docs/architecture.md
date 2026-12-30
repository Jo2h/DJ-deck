# Architecture

## Current scope

DJ Deck is currently a small Python command-line application. The repository is intentionally starting with a stable, testable library-inspection core before introducing a desktop UI or audio-analysis services.

## Data flow

1. The CLI validates the requested music-folder path.
2. The scanner walks the folder deterministically and skips symbolic links.
3. Mutagen reads metadata from supported local audio files.
4. Each file becomes a normalized report row. Missing metadata remains empty and is never guessed.
5. Optional exporters write CSV, JSON, or M3U output.
6. Optional duplicate detection calculates SHA-256 hashes and groups byte-identical files.

## Trust boundaries and safety

- Audio files are treated as user-owned local input and opened read-only.
- The scanner does not upload files or call network services.
- Symlinks are skipped to avoid unintentionally traversing external locations.
- Export targets are checked against scanned audio paths before writing.
- Duplicate detection is opt-in because it reads complete file contents.
- Reports can expose personal filenames and directory layouts; users should review them before sharing.

## Current limitations

- BPM and musical key are read from existing tags; they are not detected from audio.
- Genre is read from existing tags; no machine-learning classification is performed.
- Duplicate detection finds exact byte matches, not acoustically similar tracks.
- M3U export is implemented; import and DJ-software-specific adapters are not yet implemented.
- There is no desktop UI, cloud sync, account system, telemetry, or subscription infrastructure.

## Planned evolution

The next architectural steps are metadata normalization, safe playlist import, broader generated fixture tests, and optional analysis behind clearly documented interfaces. Desktop UI and integrations should depend on a stable core API rather than embedding business logic in the interface.
