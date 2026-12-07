from music21 import pitch, roman, key
from dataclasses import dataclass
from typing import Iterator, Iterable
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
        """Return True if there is no voice crossing and the upper voices are an octave or less apart, False otherwise."""
        if not self.soprano >= self.alto >= self.tenor >= self.bass:
            return False
        midis = (self.soprano.midi, self.alto.midi, self.tenor.midi)
        return midis[0] - midis[1] <= 12 and midis[1] - midis[2] <= 12

    def is_complete(self, rn: roman.RomanNumeral) -> bool:
        """Return True if every chord tone of rn appears in some voice, False otherwise."""
        return _pitch_name_set(self) >= _pitch_name_set(rn.pitches)

    def is_independent(self) -> bool:
        """Return True if no two voices share the same pitch name and octave, False otherwise."""
        return len({p.nameWithOctave for p in self}) == 4
    
    def upper(self) -> Iterator[pitch.Pitch]:
        return iter((self.soprano, self.alto, self.tenor))

    def __iter__(self) -> Iterator[pitch.Pitch]:
        return iter((self.soprano, self.alto, self.tenor, self.bass))

    def __str__(self) -> str:
        return f'Voicing({", ".join(f"{v}={p.nameWithOctave}" for v, p in zip(VOICES, self))})'

@dataclass(frozen=True)
class VoicedRN:
    voicing: Voicing
    info: RNInfo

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
    no_double: frozenset[str]

    @classmethod
    def from_rn(cls, rn: roman.RomanNumeral) -> "RNInfo":
        required = _pitch_name_set(rn.pitches)
        # allow omitting the 5th for root position major and minor triads, and seventh chords other than fully and half diminished
        omittable_seventh = rn.isSeventh() and not (rn.isDiminishedSeventh() or rn.isHalfDiminishedSeventh())
        if rn.inversion() == 0 and (rn.isMajorTriad() or rn.isMinorTriad() or omittable_seventh):
            if rn.fifth is not None:
                required.remove(rn.fifth.name) # type: ignore

        no_double: set[str] = set()
        # avoid doubling leading tone (or temporary leading tone in applied chord)
        if not isinstance(rn.key, key.Key):
            raise ValueError("Roman numeral does not have a key.")
        rn_key = rn.key if rn.secondaryRomanNumeralKey is None else rn.secondaryRomanNumeralKey
        lt = rn_key.getLeadingTone() 
        if lt is None:
            raise ValueError("Key of roman numeral does not have a leading tone.")
        no_double.add(lt.name)

        # avoid doubling chordal 7ths
        if rn.seventh is not None:
            no_double.add(rn.seventh.name)

        return cls(rn, rn.bass(), tuple(rn.pitches), frozenset(required), frozenset(no_double))

    def complete_enough(self, upper_pitches: tuple[pitch.Pitch, ...]) -> bool:
        present_names = _pitch_name_set((*upper_pitches, self.bass))
        return all(p in present_names for p in self.required)

def _pitch_name_set(pitches: Iterable[pitch.Pitch]) -> set[str]:
    return {p.name for p in pitches}

def _doublings_valid(info: RNInfo, pitches: tuple[pitch.Pitch, ...]) -> bool:
    """Return True if the pitches have appropriate doubling, False otherwise."""
    pitch_names = [p.name for p in (*pitches, info.bass)]
    if any(pitch_names.count(p) >= 2 for p in info.no_double):
        return False

    fifth = info.rn.fifth
    if fifth is not None and fifth.name not in pitch_names:
        # 5th omitted: only the root may be doubled (or tripled)
        root = info.rn.root().name
        if any(pitch_names.count(n) > 1 for n in set(pitch_names) if n != root):
            return False

    return True

def generate_voicings(info: RNInfo) -> list[VoicedRN]:
    bass_options = _bass_range.adjust_octave(info.bass) # bass is fixed
    upper_ranges = (_soprano_range, _alto_range, _tenor_range)

    voicings: list[VoicedRN] = []
    for upper_pitches in itertools.product(info.pitches, repeat=3): # upper voices are flexible
        if not info.complete_enough(upper_pitches) or not _doublings_valid(info, upper_pitches):
            continue
        upper_options = (r.adjust_octave(p) for r, p in zip(upper_ranges, upper_pitches))
        candidates = (Voicing(*args) for args in itertools.product(*upper_options, bass_options)) 
        voicings.extend(VoicedRN(v, info) for v in candidates if v.is_ordered())
    return voicings