# Backing Track Reconstruction Guide

Keep a version with only the parts supported by the recording. When the user wants an arrangement, keep new layers independently muteable. For a faithful reconstruction, flag uncertain passages with timestamps. Keep sources, raw MIDI drafts, backups and edit notes local.

Start with the cleanest available material. For aligned MIDI, skip audio extraction. For a mix, identify the exact version by duration, pitch, pickup and section order. The separator, analysis scripts, non-piano transcription tools and sampler below run outside `accomp-score`. Check availability before choosing a path.

## Find a usable signal

Inspect channel layout, sample rate, tuning relative to A440 and the final decay. Keep the original time origin, including any unaccompanied vocal. Audition a sparse phrase, a dense chorus and a break before processing the whole recording. A local separator such as Demucs can remove the lead vocal. Its accompaniment output can still contain the entire band.

```bash
ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate,channels,duration -of json mix.wav
```

For a centered vocal over wide stereo instruments, extract the side signal with FFmpeg. Convert to floating point before channel arithmetic.

```bash
ffmpeg -n -i mix.wav -af 'aformat=sample_fmts=fltp,pan=mono|c0=0.5*c0-0.5*c1' -c:a pcm_f32le side.wav
```

Check frame count and compare shared transients near the start, middle and end of each stem at the same sample rate. A constant offset suggests latency. Growing drift suggests a rate or version mismatch. Correct the cause before matching notes. The side channel removes centered instruments too. For mono or a missing target, use an isolated stem or audition the original. A minimally processed stem, a more isolated pass and the side signal share one source. Agreement helps locate attacks, but these views are correlated.

## Choose a method for each part

Use an appropriate external transcriber or work by ear. When an instrument cannot be isolated, compare exposed passages before assigning a part.

- **Single-note vocals, winds and bass** can use pitch tracking. Check octave jumps against the fundamental and adjacent harmonics. Join vibrato around one stable pitch and preserve intentional slides in the performance track.
- **Fretted chords** require inspecting strum transients and testing candidate voicings against playable chord shapes and bass roots.
- **Bowed strings** have slow attacks and vibrato centers, so confirm continuous phrasing to avoid splitting held notes on bow changes.
- **Drums** rely on transient onset grids and band-limited listening across kick, snare, and cymbals.
- **Pads** can be tracked through chord changes. Compare energy that persists after the piano dampers close with the decay of an exposed piano chord.

Check for a separate attack, decay or melodic motion before treating a harmonic as a second instrument. Keep unsupported parts in the full session. `inspect` rejects General MIDI percussion on channel 10. `engrave` supports one grand staff and up to three single-line parts in 4/4. If needed, export a separate, labeled reduction and list omitted parts. Use an external notation editor for the complete score when the music exceeds these limits.

## Establish time and key

Derive the pulse and sections manually or with external analysis tools. Test half-time and double-time grids against accents and harmonic rhythm. Compare the bass, chord resolutions and transposed repetitions before declaring a key change. A single chromatic chord may be local color. Align a downbeat near each section boundary and test a different beat inside the section for drift.

Write `tempo.json` as pairs of quarter-note position and elapsed seconds starting at `[0, 0]`. Use quarter notes even if the analysis counted bars. In this example the first bar at 96 BPM leaves room for an unaccompanied pickup. The accompaniment enters at beat 4, or 2.5 seconds. The final two bars slow progressively.

```json
[[0, 0], [4, 2.5], [8, 5.0], [12, 7.7], [16, 10.7]]
```

The final slope continues beyond the last point. Check an independent beat and the last release. For a steady pulse, replace `--anchors tempo.json` with `--bpm 96`. See [audio setup](../../docs/audio.md) for the model. Supply isolated piano audio only.

```bash
accomp-score transcribe isolated.wav raw.mid --checkpoint model.pth --anchors tempo.json
```

The transcriber does not infer meter or key. Add verified key signatures to a working MIDI copy in a DAW or with a local script. The engraver accepts barline changes, defaults to C major and prints only the initial tempo. Retain the full tempo map in the performance MIDI.

## Reconcile candidate notes

Run separate passes only where the piano is clear enough. Give each pass a fresh output path and the same timing reference. The CLI writes MIDI without confidence scores. To compare different tempo maps, iterate over the merged file in seconds with `mido`. Every message contributes elapsed time, including releases and controller changes.

```bash
python - <<'PY'
import mido
elapsed = 0.0
for event in mido.MidiFile("raw.mid"):
    elapsed += event.time
    if event.type == "note_on" and event.velocity:
        print(f"{elapsed:.4f}", event.note, event.velocity)
PY
```

Match the same pitch one-to-one by nearest onset. Keep the tolerance below half the shortest genuine same-key repeat in the passage. Review unmatched attacks against the recording, including bass fundamentals, upper partials, repeated phrases and pedal resonance. Check whether a high note has its own attack. Preserve the performed offsets of rolled chords. Keep the raw passes and save a corrected copy with a short record of the time, pitch, decision and evidence.

In one round trip, the eight-bar demo had 72 attacks. After rendering and transcription, the MIDI had 74. At 10.0 and 17.5 seconds, the source struck C3 and C5 together. The transcriber also reported C4. The known source ruled out both extra attacks, even though the MusicXML audit preserved all 74. With an unknown recording, look for independent evidence before removing the middle note. Results depend on the instrument and render.

## Arrange and render

For a new arrangement, save the recovered piano separately. Sketch the bass movement first, connect inner voices by common notes or small steps, and choose where the upper strings enter. Give each line rests and a playable range. Keep room for the singer, especially after a break. Write the [string lines](../../examples/strings.json) in quarter notes. `arrange` appends your lines to solo piano MIDI. It does not compose them.

Use `render` with FluidSynth for a quick preview. For a sampler or DAW render, test a soft passage and the loudest chord across velocity layers. Check note-offs, pedal changes (CC64), repeated notes and the final pedal release. Compare slow string attacks against piano transients. Compensate measured delays in the playback session while keeping the written beats intact. Preserve the tempo map on import.

Listen to the recorded room in each sample before adding early reflections. A shared reverb can place dry parts together. Preserve the decay tail, check mono balance and shape dynamics across phrases. Keep source stems out of a MIDI-only backing track.

## Verify the result

Compare the reference and render at matched loudness. Check a sparse phrase, a dense chorus and the final release. Compare the arrangement with added parts muted. If a vocal is available, audition it over the new backing in a separate mix. Check for gaps, masking and drift. Different sample libraries produce different waveforms even on the same notes. Compare attacks and harmonic motion.

`render` reports sample peak. Measure integrated loudness and true peak on the actual delivery file with external FFmpeg, including after lossy encoding.

```bash
ffmpeg -hide_banner -nostats -i backing.wav -af ebur128=peak=true -f null -
```

Check for clipping and sufficient headroom for the delivery format. Deliver the requested MIDI, audio or score, identify added parts and report unresolved passages by time. State which checks you performed. If a tool is unavailable, deliver the verified subset and identify what remains untested. The [notation audit](../../docs/rfc.md) covers quantized attacks. It cannot verify pedal shading, timbre, omitted instruments or the accuracy of the original transcription.
