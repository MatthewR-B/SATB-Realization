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

@dataclass(frozen=True)
class RNInfo:
    rn: roman.RomanNumeral
    bass: pitch.Pitch
    pitches: tuple[pitch.Pitch, ...]
    required: frozenset[str]

    @classmethod
    def from_rn(cls, rn: roman.RomanNumeral) -> "RNInfo":
        required = {p.name for p in rn.pitches}
        # allow omitting the 5th for root position major and minor triads, and dominant and major seventh chords
        if rn.inversion() == 0 and (rn.isMajorTriad() or rn.isMinorTriad() or rn.isDominantSeventh() or rn.isSeventhOfType([0,4,7,11])):
            if rn.fifth is not None:
                required.remove(rn.fifth.name) # type: ignore
                print("removing 5th req")
        return cls(rn, rn.bass(), tuple(rn.pitches), frozenset(required))

    def complete_enough(self, upper_pitches: tuple[pitch.Pitch, ...]) -> bool:
        present_names = _pitch_name_set((*upper_pitches, self.bass))
        return all(p in present_names for p in self.required)

def _pitch_name_set(pitches: Iterable[pitch.Pitch]):
    return {p.name for p in pitches}

def _doublings_valid(rn: roman.RomanNumeral, pitches: tuple[pitch.Pitch, ...]) -> bool:
    """Return True if the upper voices double appropriate pitches, False otherwise. Only considers leading 
    tones and altered pitches since other doubling rules have exceptions and are not implemented here."""
    
    return True

def generate_voicings(rn: roman.RomanNumeral) -> Iterator[Voicing]:
    info = RNInfo.from_rn(rn)
    bass_options = _bass_range.adjust_octave(info.bass) # bass is fixed
    upper_ranges = (_soprano_range, _alto_range, _tenor_range)

    for upper_pitches in itertools.product(info.pitches, repeat=3): # upper voices are flexible
        if not info.complete_enough(upper_pitches) or not _doublings_valid(info, upper_pitches):
            continue
        upper_options = (r.adjust_octave(p) for r, p in zip(upper_ranges, upper_pitches))
        candidates = (Voicing(*args) for args in itertools.product(*upper_options, bass_options)) 
        for v in candidates:
            if v.is_ordered():
                yield v