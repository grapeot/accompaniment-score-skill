---
name: accompaniment-score
description: Reconstruct backing tracks from recordings, review piano transcription, write string parts and engrave ensemble MIDI as MusicXML and PDF. Includes guidance for external stem separation, non-piano parts and mix verification.
---

# Accompaniment Score Skill

## Choose the starting point

For compatible MIDI, run `inspect` and `engrave` directly. Use `render` for playback. Only use `arrange` to append lines you have written for a solo piano MIDI.

Load the [reconstruction guide](reconstruction.md) for a mixed recording, isolated stems, tempo drift, uncertain notes, non-piano parts, added orchestration or a finished mix. It covers local separation, beat mapping, comparing transcription passes, instrument-specific checks and sampler rendering. Only isolated piano transcription is built into `accomp-score`. Other instruments need external tools or manual work.

Keep recovered parts distinct from new layers. Check playback against the exact recording, including its pickup, modulation and final decay. A successful score audit verifies the transfer from MIDI to notation. It cannot establish transcription accuracy. If the source is missing, report what is needed. The demo only verifies installation.

Resolve linked files from the canonical skill location. Run commands from the repository root and keep output paths outside the source tree. Map private song titles and aliases outside this repository via the local workspace index. Keep private media, checkpoints, and SoundFonts out of version control.

## Setup

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e .
```

Install system Cairo for engraving. See [audio setup](../../docs/audio.md) for optional transcription and [format contracts](../../docs/rfc.md) for track and JSON details.

## CLI examples

Run the study from the repository root. The temporary directory keeps the MIDI and score outside the source tree. For a real project, set `work` to a persistent project directory.

```bash
work=$(mktemp -d)
accomp-score demo "$work/study.mid"
accomp-score inspect "$work/study.mid"
accomp-score arrange "$work/study.mid" examples/strings.json "$work/ensemble.mid"
accomp-score engrave "$work/ensemble.mid" "$work/out" --title "Tidal Study"
```

For optional audio, supply a SoundFont or isolated piano recording and checkpoint in the project directory.

```bash
accomp-score render "$work/ensemble.mid" "$work/out.wav" --soundfont "$work/bank.sf2"
accomp-score transcribe "$work/piano.wav" "$work/solo.mid" --checkpoint "$work/model.pth" --bpm 96
```

- **New outputs only** Target files and directories must be new. Existing paths exit nonzero.
- **Track inspection** `inspect` lists pitched tracks by physical zero-based index. Count any conductor track when interpreting these indices. Pass `--piano 1` (or the inspected index) when default GM program 0 through 7 selection picks another track.
- **Engraving** Writes `score.musicxml`, portrait A4 `score.pdf` (Verovio, CairoSVG, system Cairo), and `audit.json`. Requires fixed 4/4 meter, SMF format 0 or 1, one channel per track, up to 4 pitched tracks including one piano, and monophonic strings. Close piano chords snap to a sixteenth grid for reading and preserve every pitch attack or fail nonzero. Keep the source MIDI as performance master. Dynamic marks are approximate.
- **Arrangement** Write the [string parts](../../examples/strings.json) as ordered rows of `[start beat, length in beats, MIDI pitch, velocity]`. Count quarter notes from zero, including opening rests. The CLI assembles the lines you supply.
- **Preview render** Optional system FluidSynth writes `out.wav` from a user SoundFont (`bank.sf2`). Check peak level and allow ending release.
- **Transcription** Optional local trusted CRNN and `ffmpeg` run on isolated piano audio or stems only. Optional `--anchors tempo.json` lists `[quarter_beat, seconds]` pairs starting at `[0, 0]`.

## Acceptance Checks

- Verify `audit.json` shows the expected track mapping and zero dropped pitch attacks. Review the hand split and confirm the printed barlines agree with the performance.
- Review every portrait A4 PDF page for rests, ties, accidentals, key changes, staff visibility and unclipped edges. Try `--bars-per-system 3` if runs look crowded.
- Verify WAV peak headroom and complete ending release when `render` runs.

Deliver the PDF and editable MusicXML together for a sheet music request. For a backing track, deliver the performance MIDI and requested audio. Name the sound source, disclose new parts, and distinguish actual listening from automated verification.

## Troubleshooting

- **Existing path failure** Pick a new file or directory path.
- **Missing Cairo, FluidSynth, or ffmpeg** Install the system binary or library and review `docs/audio.md` for transcription extras.
- **Wrong piano track** Run `accomp-score inspect` and pass the physical zero-based index to `--piano`.
- **Engrave validation failure** Check fixed 4/4 meter, one channel per track, 4-track cap, and strictly monophonic string parts.
- **Attack preservation failure** Inspect the piano MIDI for malformed duplicate simultaneous attacks, repair the MIDI, and engrave to a new directory.
