"""Optional local transcription and offline SoundFont rendering."""

import array
import contextlib
import hashlib
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import mido as md

from .midi import check_num, new_file, pair, save, track

CHECKPOINT = "c3fa9730725bf4a762f1c14bc80cd5986eacda01b026f5a4a2525cd607876141"
PPQ = 960


def timing(bpm, anchors):
    if anchors is None:
        if not 10 <= check_num(bpm) <= 400:
            raise ValueError("BPM must be between 10 and 400")
        anchors = [[0, 0], [1, 60 / bpm]]
    if not isinstance(anchors, list) or len(anchors) < 2 or anchors[0] != [0, 0]:
        raise ValueError("Provide [beat,second] anchors starting at [0,0]")
    segments = []
    for (a, t), (b, u) in zip(anchors, anchors[1:]):
        for n in (a, t, b, u):
            check_num(n)
        if b <= a or u <= t or round(b * PPQ) <= round(a * PPQ):
            raise ValueError("Anchors must increase in beats and seconds")
        tempo = round((u - t) * 1e6 * PPQ / (round(b * PPQ) - round(a * PPQ)))
        if not 1 <= tempo <= 16777215:
            raise ValueError("Tempo outside MIDI range")
        segments.append((round(a * PPQ), t, tempo))

    def tick(s):
        start, sec, tempo = next(x for x in reversed(segments) if x[1] <= s)
        return start + round((s - sec) * 1e6 * PPQ / tempo)

    events = [(a, md.MetaMessage("set_tempo", tempo=v)) for a, t, v in segments]
    return events, tick


def performance(notes, pedals, length, bpm, anchors):
    tempos, tick = timing(bpm, anchors)
    m = md.MidiFile(ticks_per_beat=PPQ)
    limit = tick(length)
    m.tracks.append(
        track(
            "Tempo",
            [(0, md.MetaMessage("time_signature"))]
            + [(a, v) for a, v in tempos if a < limit]
            + [(limit, md.MetaMessage("end_of_track"))],
        )
    )
    events = []
    last = {}
    for note in sorted(notes, key=lambda e: e["onset_time"], reverse=True):
        t = float(note["onset_time"])
        if not 0 <= t < length:
            continue
        n = int(note["midi_note"])
        a = tick(t)
        b = min(last.get(n, limit), tick(min(length, float(note["offset_time"]))))
        if b <= a:
            continue
        last[n] = a
        events.extend(pair(a, b, n, max(1, min(127, int(note["velocity"]))), 0))
    if not events:
        raise ValueError("No piano notes detected. Check the isolated stem.")
    end = 0
    for p in sorted(pedals, key=lambda e: e["onset_time"]):
        a = max(end, tick(float(p["onset_time"])))
        b = min(limit, tick(float(p["offset_time"])))
        if a >= b:
            continue
        for t, v in [(a, 100), (b, 0)]:
            events.append((t, md.Message("control_change", control=64, value=v)))
        end = b
    m.tracks.append(track("Piano", events))
    return m


def transcribe(source, out, checkpoint, bpm, anchors):
    timing(bpm, anchors)
    with checkpoint.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != CHECKPOINT:
            raise ValueError("Use the supported piano CRNN checkpoint. See docs/audio.md")
    import numpy as np
    import torch
    from piano_transcription_inference import PianoTranscription

    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(source.resolve()),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "-",
        ]
    )
    samples = np.frombuffer(raw, dtype="<f4")
    if (
        len(samples) < 1600
        or not np.isfinite(samples).all()
        or max(abs(samples.min()), abs(samples.max())) < 1e-6
    ):
        raise ValueError("Empty, silent or invalid audio")
    torch.set_num_threads(min(6, torch.get_num_threads()))
    with contextlib.redirect_stdout(sys.stderr):
        engine = PianoTranscription(device="cpu", checkpoint_path=str(checkpoint.resolve()))
        data = engine.transcribe(np.pad(samples, (0, max(0, 160001 - len(samples)))), None)
    m = performance(
        data["est_note_events"], data["est_pedal_events"], len(samples) / 16000, bpm, anchors
    )
    return save(m, out)


def render(source, out, bank):
    if not bank:
        raise ValueError("Provide --soundfont or set ACCOMP_SOUNDFONT")
    if not Path(bank).is_file():
        raise ValueError(f"Missing SoundFont: {bank}")
    length = md.MidiFile(source).length
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder) / "render.wav"
        for gain in (0.4, 0.16, 0.06, 0.02):
            subprocess.run(
                [
                    "fluidsynth",
                    "-ni",
                    "-g",
                    str(gain),
                    "-F",
                    str(dest),
                    "-r",
                    "44100",
                    "-O",
                    "s16",
                    str(Path(bank).resolve()),
                    str(source.resolve()),
                ],
                stdout=sys.stderr,
                check=True,
            )
            with wave.open(str(dest), "rb") as w:
                duration = w.getnframes() / w.getframerate()
                peak = 0
                while data := w.readframes(65536):
                    x = array.array("h", data)
                    if sys.byteorder != "little":
                        x.byteswap()
                    peak = max(peak, abs(min(x)), abs(max(x)))
            if duration + 0.05 < length or not peak:
                raise ValueError("Silent or truncated render")
            if peak < 32000:
                new_file(out, dest.read_bytes())
                return {
                    "duration": duration,
                    "sample_peak_dbfs": 20 * math.log10(peak / 32768),
                    "gain": gain,
                }
        raise ValueError("Insufficient headroom")
