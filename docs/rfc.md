# Technical Design (RFC)

## Architecture

Offline Python 3.12 CLI (`accomp-score`) with six subcommands and no service. Engraving depends on Verovio, CairoSVG, and system Cairo. Optional rendering calls system FluidSynth. Optional transcription calls `ffmpeg` and a local trusted CRNN model documented in `docs/audio.md`.

## Engraving Contract

```bash
accomp-score engrave ensemble.mid out --title "Tidal Study"
```

- Writes `score.musicxml`, `score.pdf`, and `audit.json` inside a new directory `out`.
- Enforces fixed 4/4 meter, SMF format 0 or 1, one channel per track, and up to 4 pitched note tracks including one piano.
- Selects the first pitched track with GM program 0 through 7 as piano by default. `--piano 1` selects physical zero-based track index 1 including any conductor track.
- Enforces monophonic string tracks per part.
- Snaps closely spaced piano chords to a sixteenth grid for reading and preserves every source pitch attack or exits nonzero.
- Outputs portrait A4 pages with approximate dynamic marks. Retain the source MIDI as the performance master.

The grid rounds onsets to the nearest sixteenth. Repeated keys in a single grid cell stop the export. Each hand uses a shared duration for simultaneous notes, capped at its next onset or a repeated key in either hand. Ties preserve spelling across key changes. The score shows the initial tempo, barline key changes and approximate dynamics. Timing detail, pedal, expression and trailing silence remain in the performance MIDI. A missing meter defaults to 4/4. A missing key defaults to C major.

The audit compares `(part, quantized onset, pitch)` multisets after parsing the written XML, counting tied continuations once. It verifies 16 divisions per bar per staff and checks each rendered page's bar count. Inspect the PDF visually for crowding or clipping. Choose `--bars-per-system` from 1 to 6, default 4.

## Arrangement, Rendering, and Transcription

```bash
accomp-score arrange study.mid examples/strings.json ensemble.mid
accomp-score render ensemble.mid out.wav --soundfont bank.sf2
accomp-score transcribe piano.wav solo.mid --checkpoint model.pth --bpm 96
```

- `arrange` reads independent string lines authored in quarter beats from zero (`examples/strings.json`) and appends tracks while preserving the piano events. Each ordered row has `[onset, duration, pitch, velocity]`. Durations must be positive and each line monophonic. Use integer velocities 1–127. The accepted MIDI pitch ranges are violin 55–100, viola 48–88 and cello 36–84. Confirm the actual player's range separately.
- `render` writes `out.wav` via FluidSynth, checks peak headroom, and leaves room for ending release.
- `transcribe` accepts isolated piano audio or stems only. Optional `--anchors tempo.json` supplies a JSON list of `[quarter_beat, seconds]` pairs starting at `[0, 0]`.

## Failure Mode

Every writing command requires new target paths and exits nonzero on invalid inputs, missing binaries, or failed checks.
