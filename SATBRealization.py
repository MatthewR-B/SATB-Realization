from music21 import stream, meter, note, clef, layout, key, pitch, duration
import copy
from typing import Iterable, Iterator
from dataclasses import dataclass

VOICES = ("soprano", "alto", "tenor", "bass")

@dataclass
class Voicing:
    soprano: pitch.Pitch
    alto: pitch.Pitch
    tenor: pitch.Pitch
    bass: pitch.Pitch

    def __iter__(self) -> Iterator[pitch.Pitch]:
        return iter((self.soprano, self.alto, self.tenor, self.bass))

class SATBRealization():
    def __init__(self, ts: str, ks: str):
        self.time_signature = meter.TimeSignature(ts)
        self.key_signature = key.Key(ks)
        self.chords: list[Voicing] = []

    def voice(self, name: str) -> list[pitch.Pitch]:
        return [getattr(v, name) for v in self.chords]
        
    def to_score(self, rhythm: Iterable[duration.Duration]) -> stream.Score:
        upper = stream.Part()
        lower = stream.Part()

        def _add_measure(measure_n: int) -> tuple[stream.Voice, ...]:
            voices = tuple(stream.Voice(id=str(i + 1)) for i in range(4))
            for staff, vs in ((upper, voices[:2]), (lower, voices[2:])):
                new_measure = stream.Measure(number=measure_n)
                for v in vs:
                    new_measure.insert(0,v) 
                staff.append(new_measure)
            return voices

        measure_n = 1
        voices: tuple[stream.Voice, ...] = tuple()
        bar_length = self.time_signature.barDuration.quarterLength
        for voicing, d in zip(self.chords, rhythm):
            if not voices or voices[0].highestTime >= bar_length - 1e-9:
                voices = _add_measure(measure_n)
                measure_n += 1

            for i, p in enumerate(voicing):
                n = note.Note(pitch = copy.deepcopy(p), duration = copy.deepcopy(d))
                if i % 2 == 0:
                    n.stemDirection = "up"
                else:
                    n.stemDirection = "down"
                voices[i].append(n)

        for staff, cl in ((upper, clef.TrebleClef()), (lower, clef.BassClef())):
            first = staff.getElementsByClass(stream.Measure).first()
            last = staff.getElementsByClass("Measure").last()
            if first is None or last is None:
                raise ValueError("Cannot get first and last measures of an empty score.")
            first.insert(0, copy.deepcopy(self.time_signature))
            first.insert(0, copy.deepcopy(self.key_signature))
            first.insert(0, cl)
            staff.makeAccidentals(inPlace=True)
            first.rightBarline = "final"

        display_score = stream.Score()
        display_score.insert(0, upper)
        display_score.insert(0, lower)
        display_score.insert(0, layout.StaffGroup([upper, lower], symbol="brace"))
        return display_score