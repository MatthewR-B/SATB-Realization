import itertools
from enum import Enum
from music21 import interval
from voicing import VOICES, Voicing, VoicedRN
from dataclasses import dataclass
from typing import Callable

class ViolationType(Enum):
    PARALLEL_FIFTHS = "parallel 5ths"
    PARALLEL_OCTAVES = "parallel octaves/unison"
    UNEQUAL_FIFTHS = "unequal 5ths" # TODO
    VOICE_OVERLAP = "voice overlap"
    MELODIC_TRITONE = "melodic tritone"
    MELODIC_AUGMENTED_SECOND = "melodic augmented second"
    UNRESOLVED_CHORDAL_SEVENTH = "unresolved chordal 7th" # TODO
    UNRESOLVED_LEADING_TONE = "unresolved leading tone in outer voice" # TODO
    UNRESOLVED_FLAT_TWO = "unresolved flat scale degree 2 in neapolitan chord" # TODO
    CADENTIAL_SIX_FOUR_VOICING = "cadential 64 voicing not correct" # TODO

@dataclass(frozen=True)
class Violation:
    violation_type: ViolationType
    voices: tuple[str, ...]
    voicings: tuple[Voicing, ...]

    def __str__(self) -> str:
        return f"{self.violation_type.value} between {' and '.join(self.voices)} {'/'.join(map(str, self.voicings))}"

def _voice_pairs(v1: Voicing, v2: Voicing):
    """Yield (upper_name, lower_name, (u1, l1), (u2, l2)) for all 6 voice pairs."""
    t1, t2 = tuple(v1), tuple(v2)
    for high, low in itertools.combinations(range(4), 2):
        yield VOICES[high], VOICES[low], (t1[high], t1[low]), (t2[high], t2[low])

def parallel_perfects(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check if two voicings violate parallel 5ths/12ths or parallel octaves/unison and return a list of Violations."""
    v1, v2 = rn1.voicing, rn2.voicing
    violations = []
    for high, low, (u1, l1), (u2, l2) in _voice_pairs(v1, v2):
        if u1 == u2 or l1 == l2:
            continue
        i1 = interval.Interval(l1, u1).simpleName # P12 -> P5 and P8 -> P1
        i2 = interval.Interval(l2, u2).simpleName
        if i1 == i2:
            if i1 == "P5":
                violations.append(Violation(ViolationType.PARALLEL_FIFTHS, (high, low), (v1, v2)))
            elif i1 == "P1":
                violations.append(Violation(ViolationType.PARALLEL_OCTAVES, (high, low), (v1, v2)))
    return violations

def voice_overlap(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check if two voicings have overlap between voices."""
    v1, v2 = rn1.voicing, rn2.voicing
    violations = []
    for high, low, (u1, l1), (u2, l2) in _voice_pairs(v1, v2):
        if u2 < l1 or l2 > u1:
            violations.append(Violation(ViolationType.VOICE_OVERLAP, (high, low), (v1, v2)))
    return violations

def melodic_dissonance(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check for melodic tritones and augmented seconds in upper voices."""
    v1, v2 = rn1.voicing, rn2.voicing
    violations = []
    for voice, p1, p2 in zip(VOICES, v1.upper(), v2.upper()):
        i = interval.Interval(p1, p2).simpleName
        if i == "A4" or i == "d5":
            violations.append(Violation(ViolationType.MELODIC_TRITONE, (voice,), (v1, v2)))
        elif i == "A2":
            violations.append(Violation(ViolationType.MELODIC_AUGMENTED_SECOND, (voice,), (v1, v2)))
    return violations

def smooth_cost(rn1: VoicedRN, rn2: VoicedRN) -> float:
    v1, v2 = rn1.voicing, rn2.voicing
    score = 0.0
    for p1, p2 in zip(v1.upper(), v2.upper()):
        score += max(0, abs(interval.Interval(p1, p2).semitones) - 4) 
    score += max(0, abs(interval.Interval(v1.bass, v2.bass).semitones) - 7)
    
    return score

def doubling_cost(rn: VoicedRN) -> float:
    return 0.0

type Rule = Callable[[VoicedRN, VoicedRN], list[Violation]]
RULES: list[Rule] = [parallel_perfects, voice_overlap, melodic_dissonance]

def check_rules(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    return [viol for rule in RULES for viol in rule(rn1, rn2)]