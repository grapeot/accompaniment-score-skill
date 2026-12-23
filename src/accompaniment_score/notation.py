"""Sixteenth-grid reduction for keyboard and monophonic parts."""

import math
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET

from .midi import metadata


def el(p, tag, value=None, **args):
    n = ET.SubElement(
        p, tag.replace("_", "-"), {k.replace("_", "-"): str(v) for k, v in args.items()}
    )
    if value is not None:
        n.text = str(value)
    return n


def split(ns):
    best = 1e8
    for k in range(len(ns) + 1):
        left, right = ns[:k], ns[k:]
        cost = sum((max(0, n - 56)) ** 2 for n in left) + sum((max(0, 59 - n)) ** 2 for n in right)
        for z in [left, right]:
            if z:
                cost += (
                    max(0, z[-1] - z[0] - 9) ** 2 * 4
                    + max(0, z[-1] - z[0] - 12) ** 2 * 15
                    + max(0, len(z) - 4) * 28
                )
        if left and right:
            cost += 3
        if cost < best:
            best = cost
            choice = (right, left)
    return choice


duration = {
    16: "whole",
    12: "half",
    8: "half",
    6: "quarter",
    4: "quarter",
    3: "eighth",
    2: "eighth",
    1: "16th",
}


def durations(off, n):
    while n:
        for k in duration:
            if k <= n and (
                off % k == 0
                and k in [1, 2, 4, 8, 16]
                or off % 8 == 0
                and k in [6, 12]
                or off % 4 == 0
                and k == 3
            ):
                break
        yield k
        n -= k
        off += k


def beams(items, i):
    t, d, ns, *_ = items[i]
    if not ns or d > 3:
        return []

    def yes(j, level):
        if j < 0 or j >= len(items):
            return False
        u, r, p, *_ = items[j]
        return bool(p) and r <= (3 if level == 1 else 1) and u // 4 == t // 4

    vals = []
    for level in range(1, 3 if d == 1 else 2):
        left, right = yes(i - 1, level), yes(i + 1, level)
        if left or right:
            vals.append("continue" if left and right else ("begin" if right else "end"))
        elif level == 2 and vals:
            vals.append("forward hook" if yes(i + 1, 1) else "backward hook")
    return vals


MAJOR = "Cb Gb Db Ab Eb Bb F C G D A E B F# C#".split()
MINOR = "Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m C#m G#m D#m A#m".split()
NATURAL = dict(zip("CDEFGAB", [0, 2, 4, 5, 7, 9, 11]))
CLEFS = {
    40: ("Violin", "Vln.", "G", 2),
    41: ("Viola", "Vla.", "C", 3),
    42: ("Cello", "Vc.", "F", 4),
}


def signature(key):
    scale = MINOR if key.endswith("m") else MAJOR
    return scale.index(key) - 7


def alteration(step, fifths):
    order = "FCGDAEB" if fifths >= 0 else "BEADGCF"
    return (1 if fifths > 0 else -1) if step in order[: abs(fifths)] else 0


def spell(n, fifths):
    candidates = []
    for step, pc in NATURAL.items():
        alt = (n - pc + 6) % 12 - 6
        if abs(alt) <= 1:
            cost = (abs(alt - alteration(step, fifths)), abs(alt), alt if fifths < 0 else -alt)
            candidates.append((cost, step, alt, (n - alt) // 12 - 1))
    return min(candidates)[1:]


def make_staves(part, ppq, piano):
    groups = defaultdict(dict)
    end = 0
    for a, b, n, v in part.notes:
        if not piano and a < end:
            raise ValueError(f"Track {part.index} must be monophonic")
        end = b
        onset = round(a * 4 / ppq)
        if n in groups[onset] or (not piano and groups[onset]):
            raise ValueError(
                f"Grid collision on track {part.index} at tick {a}. Separate rapid attacks."
            )
        groups[onset][n] = max(onset + 1, round(b * 4 / ppq))
    staves = [{} for _ in range(2 if piano else 1)]
    for t, group in sorted(groups.items()):
        hands = split(sorted(group)) if piano else [sorted(group)]
        for st, pitches in zip(staves, hands):
            if pitches:
                st[t] = (pitches, max(group[n] for n in pitches))
    # A key can move between hands. End its chord before either hand reattacks.
    next_pitch = {}
    for t in sorted(groups, reverse=True):
        for staff in staves:
            if t in staff:
                pitches, stop = staff[t]
                staff[t] = pitches, min(stop, *(next_pitch.get(n, stop) for n in pitches))
        next_pitch.update(dict.fromkeys(groups[t], t))
    # End a chord at the next attack on its staff. Keep held tones across barlines.
    for st in staves:
        times = list(st)
        for a, b in zip(times, times[1:]):
            ns, stop = st[a]
            st[a] = (ns, min(stop, b))
    return staves


def events(st, b):
    first = b * 16
    last = first + 16
    items = []

    def emit(t, stop, ns, prev=False, nxt=False):
        for d in durations(t - first, stop - t):
            items.append((t - first, d, ns, prev, nxt or t + d < stop))
            t += d
            prev = True

    pos = first
    for t, (ns, end) in st.items():
        if t >= last:
            break
        if end <= first:
            continue
        if pos < t:
            emit(pos, t, [])
        emit(max(first, t), min(last, end), ns, t < first, end > last)
        pos = min(last, end)
    if pos < last:
        emit(pos, last, [])
    return items


def add_notes(meas, items, fifths, j, piano, held):
    alters = {}
    for ix, (off, d, notes, pre, nxt) in enumerate(items):
        for c, n in enumerate(notes or [None]):
            nt = el(meas, "note")
            if c:
                el(nt, "chord")
            if n is not None:
                step, alt, octave = held.pop(n) if pre else spell(n, fifths)
                if nxt:
                    held[n] = step, alt, octave
                p = el(nt, "pitch")
                el(p, "step", step)
                if alt:
                    el(p, "alter", alt)
                el(p, "octave", octave)
            else:
                el(nt, "rest", **({"measure": "yes"} if d == 16 else {}))
            el(nt, "duration", d)
            ties = [k for k, flag in [("stop", pre), ("start", nxt)] if flag and n is not None]
            for typ in ties:
                el(nt, "tie", type=typ)
            el(nt, "voice", 1 + j)
            if n is not None or d != 16:
                el(nt, "type", duration[d])
            if d in (3, 6, 12):
                el(nt, "dot")
            if n is not None and not pre:
                if alters.get((step, octave), alteration(step, fifths)) != alt:
                    el(nt, "accidental", {-1: "flat", 0: "natural", 1: "sharp"}[alt])
                alters[step, octave] = alt
            if piano:
                el(nt, "staff", 1 + j)
            if not c:
                for k, value in enumerate(beams(items, ix)):
                    el(nt, "beam", value, number=k + 1)
            if ties:
                no = el(nt, "notations")
                for typ in ties:
                    el(no, "tied", type=typ)


def check_xml(xml, parts, ppq):
    """Read back serialized notes. Compare multisets, including part, onset and pitch."""
    parsed = ET.fromstring(xml)
    actual = Counter()
    wanted = Counter(
        (i, round(a * 4 / ppq), n) for i, p in enumerate(parts) for a, _, n, _ in p.notes
    )
    for i, part in enumerate(parsed.findall("part")):
        ties = {}
        for b, bar in enumerate(part.findall("measure")):
            pos = 0
            for elem in bar:
                if elem.tag == "backup":
                    if pos != 16:
                        raise ValueError("Incomplete upper staff")
                    pos -= int(elem.findtext("duration"))
                if elem.tag != "note":
                    continue
                length = int(elem.findtext("duration"))
                if elem.find("chord") is None:
                    start = 16 * b + pos
                    pos += length
                pitch = elem.find("pitch")
                if pitch is None:
                    continue
                n = (
                    NATURAL[pitch.findtext("step")]
                    + 12 * (1 + int(pitch.findtext("octave")))
                    + int(pitch.findtext("alter", "0"))
                )
                key = elem.findtext("staff"), n, pitch.findtext("step")
                if elem.find("tie[@type='stop']") is not None:
                    if ties.pop(key, None) != start:
                        raise ValueError("Broken tie")
                else:
                    actual[i, start, n] += 1
                if elem.find("tie[@type='start']") is not None:
                    ties[key] = start + length
            if pos != 16:
                raise ValueError("Incomplete 4/4 measure")
        if ties:
            raise ValueError("Open ties")
    if actual != wanted:
        raise ValueError("Pitch attack mismatch after engraving")
    return actual.total()


def build(m, parts, title, piano_index=None, bars_per_system=4):
    ppq = m.ticks_per_beat
    if len(parts) > 4:
        raise ValueError("Use at most four pitched tracks")
    piano = next(
        (p for p in parts if (p.program < 8 if piano_index is None else p.index == piano_index)),
        None,
    )
    if piano is None:
        raise ValueError("Select a pitched track with --piano")
    parts = sorted((p for p in parts if p != piano), key=lambda p: p.program) + [piano]
    staves = [make_staves(p, ppq, p == piano) for p in parts]
    count = math.ceil(max(end for s in staves for hand in s for ns, end in hand.values()) / 16)
    if count > 2000:
        raise ValueError("Split scores longer than 2000 bars")
    systems = 2 if len(parts) > 2 else 3 if len(parts) == 2 else 4
    keys = {0: "C"}
    tempo = 120
    for t, e in metadata(m):
        if e.type == "time_signature" and (e.numerator, e.denominator) != (4, 4):
            raise ValueError("Only 4/4 meter is supported")
        if e.type == "key_signature":
            if t % (4 * ppq):
                raise ValueError("Move key changes to barlines")
            keys[t // (4 * ppq)] = e.key
        if e.type == "set_tempo" and not t:
            tempo = round(60000000 / e.tempo)
    root = ET.Element("score-partwise", version="4.0")
    el(el(root, "work"), "work_title", title)
    pl = el(root, "part_list")
    if len(parts) > 2:
        g = el(pl, "part_group", number=1, type="start")
        el(g, "group_symbol", "bracket")
        el(g, "group_barline", "yes")
    for i, p in enumerate(parts):
        pid = f"P{i + 1}"
        keyboard = p == piano
        if keyboard and len(parts) > 2:
            el(pl, "part_group", number=1, type="stop")
        nm, ab, sign, ln = (
            ("Piano", "Pno.", "G", 2)
            if keyboard
            else CLEFS.get(p.program, (p.name[:15], p.name[:5], "G", 2))
        )
        pt = el(pl, "score_part", id=pid)
        el(pt, "part_name", nm)
        el(pt, "part_abbreviation", ab)
        el(el(pt, "score_instrument", id=pid + "-I1"), "instrument_name", nm)
        mi = el(pt, "midi_instrument", id=pid + "-I1")
        el(mi, "midi_channel", i + 1)
        el(mi, "midi_program", p.program + 1)
        part = el(root, "part", id=pid)
        levels = defaultdict(list)
        for a, _, _, v in p.notes:
            levels[round(a * 4 / ppq) // 16].append(v)
        prev = None
        held = [{} for staff in staves[i]]
        for b in range(count):
            meas = el(part, "measure", number=b + 1)
            if b and not b % bars_per_system:
                el(
                    meas,
                    "print",
                    **(
                        {"new_page": "yes"}
                        if b % (bars_per_system * systems) == 0
                        else {"new_system": "yes"}
                    ),
                )
            if b in keys:
                at = el(meas, "attributes")
                if not b:
                    el(at, "divisions", 4)
                key = el(at, "key")
                fifths = signature(keys[b])
                el(key, "fifths", fifths)
                el(key, "mode", "minor" if keys[b].endswith("m") else "major")
                if not b:
                    ts = el(at, "time")
                    el(ts, "beats", 4)
                    el(ts, "beat_type", 4)
                    if keyboard:
                        el(at, "staves", 2)
                    for num in range(1, 3 if keyboard else 2):
                        cl = el(at, "clef", number=num)
                        el(cl, "sign", sign if num == 1 else "F")
                        el(cl, "line", ln if num == 1 else 4)
            if not i and not b:
                di = el(meas, "direction", placement="above")
                metro = el(el(di, "direction_type"), "metronome")
                el(metro, "beat_unit", "quarter")
                el(metro, "per_minute", tempo)
                el(di, "sound", tempo=tempo)
            if levels[b]:
                v = sum(levels[b]) / len(levels[b])
                if prev is None or abs(v - prev) > 17:
                    di = el(meas, "direction", placement="below")
                    el(
                        el(el(di, "direction_type"), "dynamics"),
                        ["pp", "p", "mp", "mf", "f", "ff"][
                            sum(v >= x for x in [36, 50, 65, 80, 100])
                        ],
                    )
                    if keyboard:
                        el(di, "staff", 1)
                    prev = v
            for j, st in enumerate(staves[i]):
                if j:
                    el(el(meas, "backup"), "duration", 16)
                add_notes(meas, events(st, b), fifths, j, keyboard, held[j])
            if b == count - 1:
                el(el(meas, "barline", location="right"), "bar_style", "light-heavy")
    ET.indent(root)
    xml = ET.tostring(root, encoding="unicode")
    total = check_xml(xml, parts, ppq)
    return xml, dict(
        bars=count,
        attacks=total,
        lost_attacks=0,
        track_order=[p.index for p in parts],
        piano=piano.index,
        systems_per_page=systems,
        bars_per_system=bars_per_system,
    )
