# Verification and Test Plan

## Automated Offline Tests

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[dev]'
pytest
```

Tests run fully offline against synthetic fixtures in temporary directories with zero bundled models, sample banks, or songs. The suite covers the cases below.

- `demo` generation and `inspect` reporting of format, meter, channels, programs, and physical zero-based track indices including conductor tracks.
- `engrave` validation of fixed 4/4, SMF format 0 and 1, one channel per track, 4-track limit, `--piano` selection, monophonic strings, sixteenth-grid chord snapping, zero lost pitch attacks in `audit.json`, and portrait A4 output.
- `arrange` assembly from quarter beats starting at zero using `examples/strings.json`.
- Anchor parsing starting at `[0, 0]` and nonzero exit codes for existing output paths or malformed inputs.

## Manual Checks

```bash
accomp-score demo study.mid
accomp-score inspect study.mid
accomp-score arrange study.mid examples/strings.json ensemble.mid
accomp-score engrave ensemble.mid out --title "Tidal Study"
```

- Inspect `out/score.pdf` pages for rests, ties, accidentals, key changes, dynamic approximations, and unclipped page edges.
- Confirm re-running against existing outputs exits nonzero.
- For optional `render`, verify peak amplitude and full ending release.
- For optional `transcribe`, check stereo side bleed, section changes, pickup and last-beat alignment, false harmonics, and missing bass notes.
