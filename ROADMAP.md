# DJ Deck roadmap

This roadmap describes intended direction, not promised release dates. Priorities may change based on user feedback, maintainer capacity, and technical validation.

## Guiding principles

1. Protect the user's original music files. Read-only behavior is the default.
2. Prefer transparent, testable metadata over guessed values.
3. Keep the core library independent of any one desktop UI or DJ application.
4. Make compatibility claims only after reproducible tests.
5. Keep privacy local-first; no upload or telemetry without clear opt-in.

## Current foundation

- [x] Local recursive audio-file inventory
- [x] Existing-tag extraction for common DJ metadata
- [x] CSV and JSON reports
- [x] Extended M3U export
- [x] Opt-in exact duplicate detection
- [x] Automated tests and cross-platform CI configuration
- [x] Contributor, security, support, and issue-reporting guidance

## Near-term priorities

- [ ] Generated, redistributable audio fixtures for realistic metadata tests
- [ ] BPM and musical-key normalization that preserves raw values
- [ ] Read-only M3U/M3U8 import with safe path handling
- [ ] More robust malformed-file and filesystem edge-case coverage
- [ ] Publish installable packages after CI and release workflows are validated

## Later exploration

- [ ] Optional BPM and key analysis, evaluated against a documented reference dataset
- [ ] Genre and mood tagging with transparent confidence and user review
- [ ] Library organization suggestions with preview-first workflows
- [ ] Verified import/export adapters for DJ software, beginning with documented formats
- [ ] Desktop UI built on the stable core API
- [ ] Optional integrations and remote queue workflows, designed with explicit privacy controls

## How to influence priorities

Open a feature request with the DJ workflow problem, expected behavior, and any compatibility details. Focused pull requests and reproducible bug reports are especially welcome.
