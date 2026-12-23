# Product Requirements

## Objective

Deliver an offline Python 3.12 CLI (`accomp-score`) and one portable agent skill (`accompaniment-score`) for turning piano accompaniment MIDI files or isolated piano stems into portrait A4 sheet music, agent-authored string parts, and optional preview audio. No background service is used.

## Capabilities

- `demo` writes a synthetic MIDI study for offline verification.
- `inspect` reports SMF format, tempo, meter, physical zero-based track indices, channels, GM programs, and pitch ranges.
- `arrange` merges agent-authored independent string lines in quarter beats from zero with solo piano MIDI. Automatic orchestration is excluded.
- `engrave` outputs `score.musicxml`, portrait A4 `score.pdf`, and `audit.json` via Verovio and CairoSVG.
- `render` synthesizes optional WAV previews via system FluidSynth and a user SoundFont.
- `transcribe` converts isolated piano stems into solo MIDI using an optional local trusted CRNN checkpoint, `ffmpeg`, and optional tempo anchors.

## Constraints

- Fixed 4/4 meter, SMF format 0 or 1, one channel per track, up to 4 pitched note tracks including one piano, and monophonic string parts.
- Approximate dynamic marks. Source MIDI remains the performance master.
- New output files only, nonzero CLI errors, and no bundled models, sample banks, or songs.
