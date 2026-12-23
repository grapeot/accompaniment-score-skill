# Accompaniment Score

Turn a piano MIDI or an isolated piano recording into an editable ensemble score. The [agent skill](skills/accompaniment-score/SKILL.md) guides transcription review and string writing. The Python CLI checks the parts and engraves an A4 PDF alongside MusicXML.

For a quick trial, run the eight-bar study below. You can also skip straight to `engrave` with your own piano or piano-and-strings MIDI.

## Agent Installation

Ask Codex, Claude Code, Cursor, OpenCode, or another agent to install `https://github.com/grapeot/accompaniment-score-skill`. Instruct the agent to follow the target `AGENTS.md` or `CLAUDE.md` and `WORKSPACE.md`, set up the Python 3.12 environment, and add only `skills/accompaniment-score/SKILL.md` to `rules/skills/INDEX.md`, `skills/INDEX.md`, or a short pointer in the agent file. Map private aliases outside this repository via the local workspace index.

## Local Setup

Install Cairo with `brew install cairo` on macOS or `sudo apt install libcairo2` on Ubuntu. From the repository root, run

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e .
```

Engraving uses Verovio and CairoSVG and needs system Cairo. Optional rendering uses system FluidSynth with a local SoundFont. Optional transcription uses `ffmpeg` and a local trusted CRNN checkpoint with extra setup in [the audio guide](docs/audio.md). No models, sample banks, or songs are bundled.

## Try the included study

```bash
accomp-score demo study.mid
accomp-score inspect study.mid
accomp-score arrange study.mid examples/strings.json ensemble.mid
accomp-score engrave ensemble.mid out --title "Tidal Study"
```

Open `out/score.pdf` for the five-staff score. Edit `out/score.musicxml` in a notation editor. The [audit](docs/rfc.md) compares each part, grid onset and pitch after reading back the XML. The study only adds strings for its first two bars. Try extending [these lines](examples/strings.json) across the remaining six.

The engraving supports 4/4 with one piano and up to three single-line parts on separate tracks. Keep your original MIDI for playback. The printed score simplifies note lengths and dynamics.

## Optional audio

See [model setup and listening checks](docs/audio.md) for the required local files.

```bash
accomp-score render ensemble.mid out.wav --soundfont bank.sf2
accomp-score transcribe piano.wav solo.mid --checkpoint model.pth --bpm 96
```

Output files and directories must be new. Errors exit nonzero.
