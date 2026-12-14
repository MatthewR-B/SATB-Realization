from music21 import stream, meter, note, clef, layout, key, metadata
from typing import Iterable
from voicing import VoicedRN
import copy

def _add_measure(measure_n: int, upper: stream.Part, lower: stream.Part) -> tuple[stream.Voice, ...]:
    voices = tuple(stream.Voice(id=str(i + 1)) for i in range(4))
    for staff, vs in ((upper, voices[:2]), (lower, voices[2:])):
        new_measure = stream.Measure(number=measure_n)
        for v in vs:
            new_measure.insert(0,v) 
        staff.append(new_measure)
    return voices

def _make_accidentals(staff: stream.Part, ks: key.KeySignature) -> None:
    """Set accidental display for a staff whose measures contain Voices, fixing music21's extra courtesy accidentals"""
    altered = ks.alteredPitches
    past_measure: list = []
    for m in staff.getElementsByClass(stream.Measure):
        notes = list(m.recurse().getElementsByClass(note.Note))
        offsets = sorted({n.getOffsetInHierarchy(m) for n in notes})
        past: list = []
        for off in offsets:
            simultaneous = [n for n in notes if n.getOffsetInHierarchy(m) == off]
            for n in simultaneous:
                n.pitch.updateAccidentalDisplay(
                    pitchPast=past, pitchPastMeasure=past_measure, alteredPitches=altered
                )
            past.extend(n.pitch for n in simultaneous)
        past_measure = past

def to_score(voiced_rns: list[VoicedRN], ts: str, ks: str, r: Iterable[float]) -> stream.Score:
    if not voiced_rns:
        raise ValueError("No voicings provided")
    time_signature = meter.TimeSignature(ts)
    key_signature = key.Key(ks)
    bar_length = time_signature.barDuration.quarterLength
    # if abs(sum(r) - bar_length) > 1e-8:
    #     raise ValueError("Rhythm pattern must sum to a whole bar.")
    # rhythm = itertools.cycle((duration.Duration(quarterLength=q) for q in r))
    rhythm = r

    upper = stream.Part()
    lower = stream.Part()

    measure_n = 1
    voices: tuple[stream.Voice, ...] = ()
    for v_rn, ql in zip(voiced_rns, rhythm):
        if not voices or voices[0].highestTime >= bar_length - 1e-8:
            voices = _add_measure(measure_n, upper, lower)
            measure_n += 1

        for i, p in enumerate(v_rn.voicing):
            n = note.Note(pitch = copy.deepcopy(p), quarterLength = ql)
            if n.pitch.accidental is not None and n.pitch.accidental.alter == 0:
                n.pitch.accidental = None
            if i % 2 == 0:
                n.stemDirection = "up"
            else:
                n.stemDirection = "down"
            if i == 3:
                n.lyric = v_rn.info.rn.figure
            voices[i].append(n)

    rest_padding = bar_length - voices[0].highestTime # type: ignore
    for staff, cl in ((upper, clef.TrebleClef()), (lower, clef.BassClef())):
        first = staff.getElementsByClass(stream.Measure).first()
        last = staff.getElementsByClass(stream.Measure).last()
        if first is None or last is None:
            raise ValueError("Cannot get first and last measures of an empty score.")
        first.insert(0, copy.deepcopy(time_signature))
        first.insert(0, copy.deepcopy(key_signature))
        first.insert(0, cl)
        if rest_padding > 1e-8:
            for voice in last.getElementsByClass(stream.Voice):
                voice.append(note.Rest(length=rest_padding))
        last.rightBarline = "final"
        _make_accidentals(staff, key_signature)

    display_score = stream.Score()
    display_score.insert(0, upper)
    display_score.insert(0, lower)
    display_score.insert(0, layout.StaffGroup([upper, lower], symbol="brace"))
    display_score.insert(0, metadata.Metadata())
    display_score.metadata.title = "Realization"
    return display_score