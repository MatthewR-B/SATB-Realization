from music21 import pitch
from dataclasses import dataclass
from typing import Iterator
import copy

VOICES = ("soprano", "alto", "tenor", "bass")

@dataclass
class Voicing:
    soprano: pitch.Pitch
    alto: pitch.Pitch
    tenor: pitch.Pitch
    bass: pitch.Pitch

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

soprano_range = VocalRange("D4","A5")
alto_range = VocalRange("A3","C5")
tenor_range = VocalRange("C3","G4")
bass_range = VocalRange("E2","C4")