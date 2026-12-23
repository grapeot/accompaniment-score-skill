import json
from pathlib import Path

import mido
import pytest
from pypdf import PdfReader

from accompaniment_score import audio, midi, notation
from accompaniment_score.cli import main


def invoke(*args):
    return main(list(map(str, args)))


def test_roundtrip(tmp_path):
    d = tmp_path / "study.mid"
    e = tmp_path / "ensemble.mid"
    out = tmp_path / "out"
    assert invoke("demo", d) == 0
    assert invoke("inspect", d) == 0
    report = midi.inspect(d)
    assert report["tracks"][0]["index"] == 1
    assert report["format"] == 1 and report["tracks"][0]["attacks"] == 72
    assert invoke("arrange", d, Path(__file__).parents[1] / "examples/strings.json", e) == 0
    assert invoke("engrave", e, out, "--title", "Tidal Study", "--bars-per-system", 2) == 0
    audit = json.loads((out / "audit.json").read_text())
    assert audit["attacks"] == 78 and audit["lost_attacks"] == 0 and audit["bars"] == 8
    assert audit["track_order"] == [2, 3, 4, 1]
    pages = PdfReader(out / "score.pdf").pages
    assert len(pages) == 2
    assert float(pages[0].mediabox.width) == pytest.approx(595.28, abs=0.1)
    assert float(pages[0].mediabox.height) == pytest.approx(841.89, abs=0.1)
    assert (out / "score.musicxml").read_text().count("<staves>2</staves>") == 1
    assert invoke("engrave", e, out) == 1
    assert invoke("demo", d) == 1
    assert midi.inspect(d) == report


def make(tmp_path, events, typ=0):
    m = mido.MidiFile(type=typ, ticks_per_beat=480)
    m.tracks.append(midi.track("Keys", events))
    path = tmp_path / "test.mid"
    m.save(path)
    return midi.read(path)


def test_type0_repeated_pitch_zero_velocity_release_and_ties(tmp_path):
    m, p = make(
        tmp_path,
        [
            (0, mido.Message("program_change", program=12)),
            (0, mido.MetaMessage("key_signature", key="F")),
            (0, mido.Message("note_on", note=71)),
            (480, mido.Message("note_on", note=71, velocity=0)),
        ]
        + midi.pair(480, 2400, 71, 64, 0),
    )
    with pytest.raises(ValueError, match="--piano"):
        notation.build(m, p, "Test")
    xml, audit = notation.build(m, p, "Study", 0)
    assert audit["attacks"] == 2 and audit["bars"] == 2
    assert '<tie type="stop"' in xml and "<accidental>natural" in xml
    with pytest.raises(ValueError, match="mismatch"):
        notation.check_xml(xml.replace("<step>B</step>", "<step>A</step>", 1), p, 480)


def test_grid_collision(tmp_path):
    m, p = make(tmp_path, midi.pair(0, 20, 60, 55, 0) + midi.pair(30, 100, 60, 60, 0))
    with pytest.raises(ValueError, match="collision"):
        notation.build(m, p, "Test")


@pytest.mark.parametrize(
    "extra",
    [
        midi.pair(0, 240, 75, 66, 1),
        midi.pair(1, 100, 60, 80, 0),
        [(100, mido.Message("note_on", note=73))],
    ],
)
def test_invalid_midi(tmp_path, extra):
    with pytest.raises(ValueError):
        make(tmp_path, midi.pair(0, 240, 60, 60, 0) + extra)


def test_constraints(tmp_path):
    m, p = make(tmp_path, midi.pair(0, 240, 60, 60, 0) + midi.pair(0, 240, 72, 80, 0))
    with pytest.raises(ValueError, match="monophonic"):
        notation.build(m, p * 1 + [midi.Track(1, "Viola", 41, 1, p[0].notes)], "Study")
    with pytest.raises(ValueError, match="four"):
        notation.build(m, p * 5, "Study")
    m.tracks[0].insert(0, mido.MetaMessage("time_signature", numerator=3))
    with pytest.raises(ValueError, match="4/4"):
        notation.build(m, p, "Study")


@pytest.mark.parametrize(
    "lines",
    [
        {},
        {"cello": [[0, 4, 37, 60], [3, 1, 40, 60]]},
        {"violin": [[0, 1, 33, 64]]},
        {"viola": [[0, 0, 50, 72]]},
    ],
)
def test_bad_arrangement(lines):
    with pytest.raises(ValueError):
        midi.add_strings(mido.MidiFile(), lines)


@pytest.mark.parametrize(
    "anchors", [[[1, 0], [4, 3]], [[0, 0], [0, 4]], [[0, 0], [4, 1], [8, 0.9]], []]
)
def test_invalid_timing(anchors):
    with pytest.raises(ValueError):
        audio.timing(None, anchors)


def test_audio_timing(tmp_path):
    anchors = [[0, 0], [4, 2], [8, 5]]
    _, tick = audio.timing(None, anchors)
    assert tick(2) == 3840 and tick(5.75) == 8640
    m = audio.performance(
        [dict(onset_time=2, offset_time=5, midi_note=49, velocity=69)],
        [dict(onset_time=1, offset_time=7)],
        6,
        None,
        anchors,
    )
    midi.save(m, tmp_path / "p.mid")
    assert abs(m.length - 6) < 0.001
    assert midi.read(tmp_path / "p.mid")[1][0].notes == [(3840, 7680, 49, 69)]
    assert [msg.value for msg in m if msg.type == "control_change"] == [100, 0]


def test_missing_audio_inputs(tmp_path):
    garbage = tmp_path / "invalid"
    garbage.write_bytes(b"bad")
    assert (
        invoke("transcribe", garbage, tmp_path / "empty.mid", "--bpm", 100, "--checkpoint", garbage)
        == 1
    )
    assert (
        invoke("render", garbage, tmp_path / "empty.wav", "--soundfont", tmp_path / "bad.sf2") == 1
    )
    assert not (tmp_path / "empty.mid").exists()


def test_pitch_spelling():
    for key in range(-7, 8):
        for n in range(21, 109):
            step, alt, octave = notation.spell(n, key)
            assert notation.NATURAL[step] + 12 * (octave + 1) + alt == n


def test_tie_spelling_across_key_change(tmp_path):
    m, p = make(
        tmp_path,
        [(1920, mido.MetaMessage("key_signature", key="F"))] + midi.pair(1440, 2400, 66, 64, 0),
    )
    xml, audit = notation.build(m, p, "Modulation")
    assert xml.count("<step>F</step>") == 2 and xml.count("<alter>1</alter>") == 2
    assert audit["attacks"] == 1


@pytest.mark.parametrize(
    "msg",
    [mido.Message("program_change", program=40), mido.MetaMessage("time_signature", numerator=3)],
)
def test_reject_incompatible_arrangement(tmp_path, msg):
    make(tmp_path, [(0, msg)] + midi.pair(0, 480, 70, 60, 0))
    assert (
        invoke(
            "arrange",
            tmp_path / "test.mid",
            Path(__file__).parents[1] / "examples/strings.json",
            tmp_path / "result.mid",
        )
        == 1
    )
    assert not (tmp_path / "result.mid").exists()


def test_cross_hand_reattack(tmp_path):
    _, parts = make(
        tmp_path,
        midi.pair(0, 1920, 48, 55, 0)
        + midi.pair(0, 480, 58, 55, 0)
        + midi.pair(0, 480, 72, 55, 0)
        + midi.pair(480, 960, 58, 60, 0),
    )
    right, left = notation.make_staves(parts[0], 480, True)
    assert 58 in left[0][0] and left[0][1] <= 4 and right[4][0] == [58]
