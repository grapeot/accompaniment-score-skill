---
name: accompaniment-score
description: Offline piano accompaniment transcription, agent-authored monophonic string arrangement, portrait A4 score engraving, and optional preview rendering via accomp-score.
---

# Accompaniment Score Skill

Start from the closest available musical source. For a score request with existing MIDI, inspect and engrave it directly. For a recording, identify the exact performance by duration, pitch and pickup. If vocals or drums mask the piano, isolate a stem locally before running the piano model. If no usable input exists, report the missing material. A demo only verifies the installation.

Resolve linked files from the canonical skill location. Run commands from the repository root and keep output paths outside the source tree. Map private song titles and aliases outside this repository via the local workspace index. Keep private media, checkpoints, and SoundFonts out of version control.

## Setup

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e .
```

Install system Cairo for engraving. See [audio setup](../../docs/audio.md) for optional transcription and [format contracts](../../docs/rfc.md) for track and JSON details.

## Commands and Output Contracts

```bash
accomp-score demo study.mid
accomp-score inspect study.mid
accomp-score arrange study.mid examples/strings.json ensemble.mid
accomp-score engrave ensemble.mid out --title "Tidal Study"
accomp-score render ensemble.mid out.wav --soundfont bank.sf2
accomp-score transcribe piano.wav solo.mid --checkpoint model.pth --bpm 96
```

- **New outputs only** Target files and directories must be new. Existing paths exit nonzero.
- **Track inspection** `inspect` prints physical zero-based track indices including conductor tracks. Pass `--piano 1` (or the inspected index) when default GM program 0 through 7 selection picks another track.
- **Engraving** Writes `score.musicxml`, portrait A4 `score.pdf` (Verovio, CairoSVG, system Cairo), and `audit.json`. Requires fixed 4/4 meter, SMF format 0 or 1, one channel per track, up to 4 pitched tracks including one piano, and monophonic strings. Close piano chords snap to a sixteenth grid for reading and preserve every pitch attack or fail nonzero. Keep the source MIDI as performance master. Dynamic marks are approximate.
- **Arrangement** Write the [string parts](../../examples/strings.json) as ordered rows of `[start beat, length in beats, MIDI pitch, velocity]`. Count quarter notes from zero, including opening rests. The CLI assembles the lines you supply.
- **Preview render** Optional system FluidSynth writes `out.wav` from a user SoundFont (`bank.sf2`). Check peak level and allow ending release.
- **Transcription** Optional local trusted CRNN and `ffmpeg` run on isolated piano audio or stems only. Optional `--anchors tempo.json` lists `[quarter_beat, seconds]` pairs starting at `[0, 0]`.

## Agent Judgment

- **Bleed check** Audition stereo side channels to judge bleed before trusting transcribed notes.
- **Musical alignment** Listen for section changes and align both pickup and last beat in `tempo.json`.
- **Pitch repair** Audit transcribed MIDI for false upper harmonics and missing bass notes before engraving.
- **Provenance** Distinguish newly authored arrangement parts from recovered source parts in file names and notes.

For an exact reconstruction request, keep unconfirmed layers out of the main version. Compare low notes and upper partials against repeated phrases and exposed attacks. Solo the uncertain passage in the stem and the rendering at comparable levels. A loud overtone can look like a new note. If two plausible interpretations remain, identify the time and describe the uncertainty.

For an arrangement, save the recovered piano separately. Sketch the bass movement first, connect inner tones by common notes or small steps, and choose where the upper strings enter. Give each line rests and a playable range. Leave the singer space at the return from a break. Compare the busiest chorus and a quiet transition with and without the added parts. Keep the added instruments on separate, muteable tracks.

## Acceptance Checks

- Verify `audit.json` shows the expected track mapping and zero dropped pitch attacks. This compares MusicXML against MIDI. It cannot establish how accurately MIDI matches the recording.
- Review every portrait A4 PDF page for rests, ties, accidentals, key changes, staff visibility and unclipped edges. Try `--bars-per-system 3` if runs look crowded.
- Verify WAV peak headroom and complete ending release when `render` runs.

Deliver the PDF and editable MusicXML together for a sheet music request. For a backing track, deliver the performance MIDI and requested audio. Name the sound source, disclose new parts, and distinguish actual listening from automated verification.

## Troubleshooting

- **Existing path failure** Pick a new file or directory path.
- **Missing Cairo, FluidSynth, or ffmpeg** Install the system binary or library and review `docs/audio.md` for transcription extras.
- **Wrong piano track** Run `accomp-score inspect` and pass the physical zero-based index to `--piano`.
- **Engrave validation failure** Check fixed 4/4 meter, one channel per track, 4-track cap, and strictly monophonic string parts.
- **Attack preservation failure** Inspect the piano MIDI for malformed duplicate simultaneous attacks, repair the MIDI, and engrave to a new directory.
