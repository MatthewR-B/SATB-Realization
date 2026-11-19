from music21 import pitch, roman
from dataclasses import dataclass
from typing import Iterator
import copy
import itertools

VOICES = ("soprano", "alto", "tenor", "bass")

@dataclass(frozen=True)
class Voicing:
    soprano: pitch.Pitch
    alto: pitch.Pitch
    tenor: pitch.Pitch
    bass: pitch.Pitch

    def is_ordered(self) -> bool:
        """Return True if there is no voice crossing and the upper voices are an octave or less apart."""
        if not self.soprano >= self.alto >= self.tenor >= self.bass:
            return False
        midis = (self.soprano.midi, self.alto.midi, self.tenor.midi)
        return midis[0] - midis[1] <= 12 and midis[1] - midis[2] <= 12

    def __iter__(self) -> Iterator[pitch.Pitch]:
        return iter((self.soprano, self.alto, self.tenor, self.bass))

class VocalRange:
    def __init__(self, low: str, high: str):
        self.low = pitch.Pitch(low)
        self.high = pitch.Pitch(high)

    def adjust_octave(self, p: pitch.Pitch) -> list[pitch.Pitch]:
        pitches: list[pitch.Pitch] = []
        for o in range(2,7):
            p2 = copy.deepcopy(p)
            p2.octave = o
            if self.low <= p2 <= self.high:
                pitches.append(p2)
        return pitches

_soprano_range = VocalRange("C4","G5")
_alto_range = VocalRange("G3","C5")
_tenor_range = VocalRange("C3","G4")
_bass_range = VocalRange("E2","C4")

def generate_voicings(rn: roman.RomanNumeral) -> Iterator[Voicing]:
    pitches = list(rn.pitches)
    bass_pitch = rn.bass()
    bass_options = _bass_range.adjust_octave(bass_pitch)
    pitches.remove(bass_pitch)

    upper_ranges = (_soprano_range, _alto_range, _tenor_range)
    for ordered_pitches in itertools.product(pitches, repeat=4):
        if len(set(ordered_pitches)) != len(pitches):
            continue
        upper_options = (r.adjust_octave(p) for r, p in zip(upper_ranges, ordered_pitches))
        candidates = (Voicing(*args) for args in itertools.product(*upper_options, bass_options)) 
        for v in candidates:
            if v.is_ordered():
                yield v