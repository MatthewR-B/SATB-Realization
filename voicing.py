from music21 import pitch, roman, key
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
        """Return True if there is no voice crossing and the upper voices are an octave or less apart, False otherwise."""
        if not self.soprano.midi >= self.alto.midi >= self.tenor.midi >= self.bass.midi:
            return False
        midis = (self.soprano.midi, self.alto.midi, self.tenor.midi)
        return midis[0] - midis[1] <= 12 and midis[1] - midis[2] <= 12
    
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
            if self.low.midi <= p2.midi <= self.high.midi:
                pitches.append(p2)
        return pitches

_soprano_range = VocalRange("C4","G5")
_alto_range = VocalRange("G3","C5")
_tenor_range = VocalRange("C3","G4")
_bass_range = VocalRange("E2","C4")

@dataclass(frozen=True)
class RNInfo:
    rn: roman.RomanNumeral
    root: pitch.Pitch
    bass: pitch.Pitch
    local_key: key.Key
    pitches: tuple[pitch.Pitch, ...]
    required: frozenset[str]
    no_double: frozenset[str]

    @classmethod
    def from_rn(cls, rn: roman.RomanNumeral) -> "RNInfo":
        required = {p.name for p in rn.pitches}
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

        return cls(rn, rn.root(), rn.bass(), rn_key, tuple(rn.pitches), frozenset(required), frozenset(no_double))

def _any_others_doubled(pitch_names: list[str], doubled_pitch: pitch.Pitch) -> bool:
    return any(pitch_names.count(p) > 1 for p in set(pitch_names) if p != doubled_pitch.name)

def _doublings_valid(info: RNInfo, pitches: tuple[pitch.Pitch, ...]) -> bool:
    """Return True if the pitches have appropriate doubling, False otherwise."""
    rn = info.rn
    pitch_names = [p.name for p in (*pitches, info.bass)]
    if any(pitch_names.count(p) >= 2 for p in info.no_double):
        return False

    # if 5th omitted, only double root
    fifth = rn.fifth
    if fifth is not None and fifth.name not in pitch_names:
        if _any_others_doubled(pitch_names, info.root):
            return False

    # if bII, only double third
    if rn.isNeapolitan():
        assert rn.third
        if _any_others_doubled(pitch_names, rn.third):
            return False

    # if It+6, only double tonic
    if rn.isItalianAugmentedSixth():
        assert isinstance(rn.key, key.Key)
        if _any_others_doubled(pitch_names, rn.key.tonic):
            return False

    return True

def generate_voicings(info: RNInfo) -> list[VoicedRN]:
    bass_options = _bass_range.adjust_octave(info.bass) # bass is fixed
    upper_ranges = (_soprano_range, _alto_range, _tenor_range)

    voicings: list[VoicedRN] = []
    for upper_pitches in itertools.product(info.pitches, repeat=3): # upper voices are flexible
        present_names = {p.name for p in (*upper_pitches, info.bass)}
        if not info.required <= present_names or not _doublings_valid(info, upper_pitches):
            continue
        upper_options = (r.adjust_octave(p) for r, p in zip(upper_ranges, upper_pitches))
        candidates = (Voicing(*args) for args in itertools.product(*upper_options, bass_options)) 
        voicings.extend(VoicedRN(v, info) for v in candidates if v.is_ordered())
    return voicings