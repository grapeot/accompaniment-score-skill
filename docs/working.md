# Working Log

## Changelog

### 2026-12-23

- Defined the offline Python 3.12 CLI (`demo`, `inspect`, `arrange`, `engrave`, `render`, `transcribe`), documentation set, and portable `accompaniment-score` skill.
- Locked engraving contracts for fixed 4/4 meter, SMF format 0 and 1, one channel per track, up to 4 pitched tracks including one piano, physical zero-based `--piano` indexing, sixteenth-grid chord snapping with attack preservation, and portrait A4 Verovio/CairoSVG output.
- Isolated optional CRNN transcription setup in `docs/audio.md` and required new output paths with nonzero error exits.

- Verified 22 offline tests, Ruff, the wheel build and the end-to-end study. The optional local audio smoke test rendered a piano MIDI, transcribed the WAV and engraved the result.
- Corrected cross-hand reattacks, accidental spelling through key changes, and arrangement input validation.
- Added [reconstruction guidance](../skills/accompaniment-score/reconstruction.md) for separation, timing, instrument choice, note repair and mix verification. The six CLI commands remain unchanged.

## Lessons Learned

- Physical zero-based track indices including conductor tracks keep `inspect` output aligned with `--piano` across format 0 and 1 files.
- Sixteenth-grid chord snapping makes A4 piano scores readable when paired with strict pitch-attack audits and retention of source MIDI as performance master.
- Authoring string parts in quarter beats from zero keeps orchestration decisions explicit with the agent.
- Isolated piano stems still carry side bleed, false harmonics, and missing bass notes. Check the stereo channels before mono reduction.
- Correlated stem passes can agree on a false octave. Verify suspect attacks against the source separately from the MIDI-to-notation audit.
