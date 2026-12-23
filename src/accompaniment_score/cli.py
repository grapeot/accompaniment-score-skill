"""Offline score and audio operations."""

import argparse
import json
import os
import sys
from pathlib import Path

from . import midi


def parse(argv):
    root = argparse.ArgumentParser(prog="accomp-score", description=__doc__)
    sub = root.add_subparsers(dest="cmd", required=True)
    for cmd, help in [
        ("demo", "Generate an original eight-bar piano study"),
        ("inspect", "Report physical MIDI track indices and timeline"),
        ("arrange", "Append independently authored string lines"),
        ("engrave", "Write A4 PDF, MusicXML and an attack audit"),
        ("render", "Synthesize a WAV preview with FluidSynth"),
        ("transcribe", "Transcribe isolated piano audio on CPU"),
    ]:
        p = sub.add_parser(cmd, help=help)
        if cmd != "demo":
            p.add_argument("source", type=Path)
        if cmd == "arrange":
            p.add_argument(
                "lines", type=Path, help="JSON with [beat, length, pitch, velocity] events"
            )
        if cmd != "inspect":
            p.add_argument(
                "out", type=Path, help="New directory" if cmd == "engrave" else "New file"
            )
        if cmd == "engrave":
            p.add_argument("--title", default="Piano Study")
            p.add_argument("--piano", type=int, help="Zero-based MIDI track index")
            p.add_argument("--bars-per-system", type=int, choices=range(1, 7), default=4)
        if cmd == "render":
            p.add_argument("--soundfont", default=os.getenv("ACCOMP_SOUNDFONT"))
        if cmd == "transcribe":
            p.add_argument("--checkpoint", type=Path, required=True)
            t = p.add_mutually_exclusive_group(required=True)
            t.add_argument("--bpm", type=float)
            t.add_argument("--anchors", type=Path)
    return root.parse_args(argv)


def run(args):
    if args.cmd == "inspect":
        return midi.inspect(args.source)
    if args.out.exists() or args.out.is_symlink():
        raise FileExistsError(args.out)
    if args.cmd == "demo":
        return midi.demo(args.out)
    if args.cmd == "engrave":
        from .engrave import engrave

        return engrave(args.source, args.out, args.title, args.piano, args.bars_per_system)
    if args.cmd == "arrange":
        m, parts = midi.read(args.source)
        if len(parts) != 1 or parts[0].program >= 8:
            raise ValueError("Start from a solo piano MIDI")
        for t, e in midi.metadata(m):
            if e.type == "time_signature" and (e.numerator, e.denominator) != (4, 4):
                raise ValueError("Use 4/4 meter for arrangement")
            if e.type == "key_signature" and t % (4 * m.ticks_per_beat):
                raise ValueError("Move key changes to barlines")
        midi.add_strings(m, json.loads(args.lines.read_text(encoding="utf-8")))
        return midi.save(m, args.out)
    from . import audio

    if args.cmd == "render":
        return audio.render(args.source, args.out, args.soundfont)
    return audio.transcribe(
        args.source,
        args.out,
        args.checkpoint,
        args.bpm,
        json.loads(args.anchors.read_text()) if args.anchors else None,
    )


def main(argv=None):
    try:
        print(json.dumps(run(parse(argv)), ensure_ascii=False))
        return 0
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
