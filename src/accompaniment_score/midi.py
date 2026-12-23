"""MIDI I/O and explicit arrangement, measured in quarter notes."""

import io
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

import mido as md


@dataclass
class Track:
    index: int
    name: str
    program: int
    channel: int
    notes: list  # absolute onset tick, release tick, pitch, velocity


def new_file(path, data):
    with Path(path).open("xb") as f:
        f.write(data)


def save(m, path):
    stream = io.BytesIO()
    m.save(file=stream)
    new_file(path, stream.getvalue())
    return {"path": str(path), "duration": m.length}


def track(name, events):
    t = md.MidiTrack()
    t.name = name
    prev = 0
    for tick, msg in sorted(events, key=lambda x: (x[0], x[1].type == "note_on")):
        t.append(msg.copy(time=tick - prev))
        prev = tick
    return t


def pair(a, b, n, v, ch):
    if a < 0 or b <= a:
        raise ValueError(f"Invalid note interval {a}..{b}")
    return [
        (a, md.Message("note_on", channel=ch, note=n, velocity=v)),
        (b, md.Message("note_off", channel=ch, note=n, velocity=0)),
    ]


def read(path):
    m = md.MidiFile(path)
    if m.type == 2 or m.ticks_per_beat <= 0:
        raise ValueError("Use a synchronous format 0 or 1 MIDI with PPQ timing")
    parts = []
    for i, tr in enumerate(m.tracks):
        programs = {}
        active = {}
        notes = []
        voices = set()
        t = 0
        for e in tr:
            t += e.time
            if e.type == "program_change":
                programs[e.channel] = e.program
            if e.type not in ("note_on", "note_off"):
                continue
            key = (e.channel, e.note)
            if e.type == "note_on" and e.velocity:
                if key in active:
                    raise ValueError(f"Track {i} has overlapping pitch {e.note} at tick {t}")
                active[key] = (t, e.velocity)
                voices.add((e.channel, programs.get(e.channel, 0)))
            else:
                if key not in active:
                    raise ValueError(f"Unmatched release on track {i} at tick {t}")
                a, v = active.pop(key)
                if t <= a:
                    raise ValueError(f"Zero duration on track {i} at tick {t}")
                notes.append((a, t, e.note, v))
        if active:
            raise ValueError(f"Unreleased notes on track {i}")
        if not notes:
            continue
        if len(voices) != 1:
            raise ValueError(f"Split track {i} by channel and instrument")
        ch, pr = voices.pop()
        if ch == 9:
            raise ValueError("Separate percussion before using the pitched score workflow")
        parts.append(Track(i, tr.name or f"Part {i}", pr, ch, sorted(notes)))
    if not parts:
        raise ValueError("No pitched notes")
    return m, parts


def metadata(m):
    time = 0
    for msg in md.merge_tracks(m.tracks):
        time += msg.time
        if msg.type in ("key_signature", "time_signature", "set_tempo", "marker"):
            yield time, msg


def inspect(path):
    m, parts = read(path)
    return dict(
        format=m.type,
        ppq=m.ticks_per_beat,
        seconds=m.length,
        tracks=[
            dict(
                index=p.index,
                name=p.name,
                program=p.program,
                channel=p.channel,
                attacks=len(p.notes),
                low=min(n[2] for n in p.notes),
                high=max(n[2] for n in p.notes),
            )
            for p in parts
        ],
        events=[dict(msg.dict(), time=t) for t, msg in metadata(m)],
    )


def check_num(v):
    if type(v) not in (int, float) or not isfinite(v):
        raise ValueError(f"Expected a finite number, got {v!r}")
    return v


def add_strings(m, lines):
    if not isinstance(lines, dict) or not lines or lines.keys() - {"violin", "viola", "cello"}:
        raise ValueError("Use a nonempty object of violin, viola or cello lines")
    m.type = 1
    busy = {msg.channel for tr in m.tracks for msg in tr if hasattr(msg, "channel")}
    for name, program, low, high in [
        ("violin", 40, 55, 100),
        ("viola", 41, 48, 88),
        ("cello", 42, 36, 84),
    ]:
        if name not in lines:
            continue
        ch = next((i for i in range(16) if i != 9 and i not in busy), None)
        if ch is None:
            raise ValueError("No free MIDI channel for strings")
        busy.add(ch)
        events = [(0, md.Message("program_change", channel=ch, program=program))]
        last = 0
        if not isinstance(lines[name], list) or not lines[name]:
            raise ValueError(f"Empty line for {name}")
        for row in lines[name]:
            a, d, n, v = map(check_num, row)
            if (
                type(n) is not int
                or type(v) is not int
                or not low <= n <= high
                or not 1 <= v <= 127
            ):
                raise ValueError(f"Check pitch and velocity for {name} {row}")
            start, end = round(a * m.ticks_per_beat), round((a + d) * m.ticks_per_beat)
            if a < 0 or start < last:
                raise ValueError(f"Overlapping or unordered {name} {row}")
            events.extend(pair(start, end, n, v, ch))
            last = end
        m.tracks.append(track(name.title(), events))


def demo(out):
    m = md.MidiFile(ticks_per_beat=480)
    m.tracks.append(
        track(
            "Conductor",
            [
                (0, md.MetaMessage("set_tempo", tempo=625000)),
                (0, md.MetaMessage("time_signature")),
                (0, md.MetaMessage("key_signature", key="C")),
            ],
        )
    )
    events = []
    for bar, root in enumerate([48, 41, 45, 43, 48, 41, 43, 48]):
        a = bar * 1920
        events.extend(pair(a, a + 1920, root, 54, 0))
        for j, offset in enumerate(
            [0, 7, 12, 7, 3 if root == 45 else 4, 7, 12, 16 if root != 45 else 15]
        ):
            t = a + j * 240
            events += pair(t, t + 220, root + 24 + offset, 68 - (j % 2) * 10, 0)
    m.tracks.append(track("Piano", events))
    return save(m, out)
