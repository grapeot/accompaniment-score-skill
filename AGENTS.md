# AGENTS.md

Developer rules for working in this repository.

## Setup and Tests

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[dev]'
pytest
```

## Rules

- Update `docs/working.md` per milestone with Changelog entries and Lessons Learned.
- Obtain explicit user permission before creating git commits.
- Keep private media, stems, checkpoints, SoundFonts, machine paths, and private names out of this repository.
- Map private aliases outside the repository through the local workspace index.
- Bundle no models, sample banks, or songs.
- Keep the CLI offline with no service, require new output paths, and exit nonzero on errors.

## Docs

- `docs/prd.md` product scope
- `docs/rfc.md` CLI and format contracts
- `docs/test.md` offline tests and manual checks
- `docs/working.md` milestone log
- `docs/audio.md` optional transcription setup
- `skills/accompaniment-score/SKILL.md` portable agent skill
