from music21 import stream, meter, note, clef, layout, key, pitch, duration, metadata
from voicing import Voicing
from typing import Iterable
import itertools
import copy

class SATBRealization():
    def __init__(self, ts: str, ks: str, r: tuple[float, ...]):
        self.time_signature = meter.TimeSignature(ts)
        self.key_signature = key.Key(ks)
        self.bar_length = self.time_signature.barDuration.quarterLength
        if sum(r) - self.bar_length > 1e-8:
            raise ValueError("Rhythm pattern must sum to a whole bar.")
        self.rhythm = itertools.cycle((duration.Duration(quarterLength=q) for q in r))
        self.chords: list[Voicing] = []

    def voice(self, name: str) -> list[pitch.Pitch]:
        return [getattr(v, name) for v in self.chords]
        
    def to_score(self) -> stream.Score:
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
        voices: tuple[stream.Voice, ...] = ()
        for voicing, d in zip(self.chords, self.rhythm):
            if not voices or voices[0].highestTime >= self.bar_length - 1e-8:
                voices = _add_measure(measure_n)
                measure_n += 1

            for i, p in enumerate(voicing):
                n = note.Note(pitch = copy.deepcopy(p), duration = copy.deepcopy(d))
                if i % 2 == 0:
                    n.stemDirection = "up"
                else:
                    n.stemDirection = "down"
                voices[i].append(n)

        rest_padding = self.bar_length - voices[0].highestTime # type: ignore
        for staff, cl in ((upper, clef.TrebleClef()), (lower, clef.BassClef())):
            first = staff.getElementsByClass(stream.Measure).first()
            last = staff.getElementsByClass(stream.Measure).last()
            if first is None or last is None:
                raise ValueError("Cannot get first and last measures of an empty score.")
            first.insert(0, copy.deepcopy(self.time_signature))
            first.insert(0, copy.deepcopy(self.key_signature))
            first.insert(0, cl)
            if rest_padding > 1e-8:
                for voice in last.getElementsByClass(stream.Voice):
                    voice.append(note.Rest(length=rest_padding))
            last.rightBarline = "final"
            staff.makeAccidentals(inPlace=True)

        display_score = stream.Score()
        display_score.insert(0, upper)
        display_score.insert(0, lower)
        display_score.insert(0, layout.StaffGroup([upper, lower], symbol="brace"))
        display_score.insert(0, metadata.Metadata())
        display_score.metadata.title = "Realization"
        return display_score