# Compatibility and feature boundaries

## Runtime

- Python: 3.10, 3.11, and 3.12 are covered by CI.
- Operating systems: Ubuntu, Windows, and macOS are included in the CI matrix.
- Dependency: Mutagen 1.x for reading metadata.

## Audio containers

DJ Deck attempts to inspect MP3, FLAC, M4A/MP4, OGG, Opus, WAV, AIFF, and APE files. Actual metadata availability depends on the codec, container, and tags present in each file.

## Metadata semantics

| Field | Current behavior |
| --- | --- |
| Title / artist | Read from tags; missing values are flagged for review |
| Album / genre | Read from tags when present |
| BPM | Read from existing BPM tags only |
| Musical key | Read from existing key tags only |
| Duration | Read from the audio stream information when available |

No audio-derived BPM/key/genre inference is currently performed.

## DJ software

There are no verified native integrations with Rekordbox, Traktor, Serato, VirtualDJ, or Engine DJ yet. M3U is a generic playlist export, not a guarantee of complete DJ-software compatibility. Compatibility claims will be added only after tests against documented formats and versions.
