# Audio Transcription and Preview Rendering

Offline audio workflow for converting isolated solo piano recordings into MIDI and rendering quick preview audio.

## Environment Setup

Create and activate a Python 3.12 virtual environment with `uv`, then install the audio extra. The audio extra pins `torch` to `2.13.0` for loading the legacy model checkpoint. Ensure `ffmpeg` is installed and available on `PATH`.

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[audio]'
```

Check local prerequisites before running transcription.

```bash
python --version
ffmpeg -version
```

## Model Checkpoint and Trust Boundary

The CLI performs no automatic downloads. Supply the trusted ByteDance `piano_transcription_inference` CRNN checkpoint locally after downloading it manually from Zenodo.

```text
https://zenodo.org/records/4034264/files/CRNN_note_F1%3D0.9677_pedal_F1%3D0.9186.pth?download=1
```

Before running CPU inference, the CLI verifies the checkpoint against this expected SHA256 digest.

```text
c3fa9730725bf4a762f1c14bc80cd5986eacda01b026f5a4a2525cd607876141
```

Only run inference with a trusted checkpoint that passes SHA256 verification. Reject mismatched or unverified files instead of bypassing the check.

## Transcribe Solo Piano to MIDI

Use `--bpm` when the piano recording follows a constant tempo.

```bash
accomp-score transcribe isolated.wav solo.mid --checkpoint model.pth --bpm 96
```

Replace `--bpm 96` with `--anchors examples/tempo.json` when the recording has rubato or tempo changes.

```bash
accomp-score transcribe isolated.wav solo.mid --checkpoint model.pth --anchors examples/tempo.json
```

The list in `examples/tempo.json` starts at `[0, 0]`. Each row pairs a quarter-note position with elapsed seconds. Events after the final anchor follow the last segment slope extended forward.

```json
[
  [0, 0],
  [4, 2.5],
  [8, 5.1]
]
```

## Verified Boundaries and Judgement

- **Piano only.** The CRNN model is built for isolated solo piano. Vocals, percussion, strings, or full mixes degrade accuracy and should not be fed directly.
- **Avoid stereo cancellation.** Inspect stereo tracks before mono summing. Out-of-phase channels or wide stereo processing can cancel fundamentals and weaken note onsets when collapsed to mono.
- **Inspect overtones and pedal.** Strong harmonics, sympathetic resonance, and sustain pedal wash can produce ghost notes, octave doublings, or smeared note releases. Audit dense chords and pedal passages against the source audio.
- **Human check start and end.** Verify the opening alignment relative to `[0, 0]` for leading silence or pickup notes, and check the ending for missed final notes, ringing decay, or timing drift where the last anchor slope extends.

## Optional Preview Rendering

Render transcribed MIDI to WAV with system FluidSynth and a local SoundFont for a quick listening check.

```bash
accomp-score render solo.mid demo.wav --soundfont bank.sf2
```

You can set the `ACCOMP_SOUNDFONT` environment variable to provide the SoundFont path instead of passing `--soundfont` every time.

```bash
export ACCOMP_SOUNDFONT=local/bank.sf2
accomp-score render solo.mid demo.wav
```

Rendering reports sample peak and leaves a release tail at the end of the WAV file. Treat the rendered audio as a verification aid only. Do not promise true peak measurement or acoustic fidelity.
