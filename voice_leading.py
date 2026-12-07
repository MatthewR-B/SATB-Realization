import itertools
from enum import Enum
from music21 import interval
from voicing import Voicing, VOICES
from dataclasses import dataclass
from typing import Callable

class ViolationType(Enum):
    PARALLEL_FIFTHS = "parallel 5ths"
    PARALLEL_OCTAVES = "parallel octaves/unison"
    UNEQUAL_FIFTHS = "unequal 5ths" # ???
    VOICE_OVERLAP = "voice overlap"
    MELODIC_TRITONE = "melodic tritone"
    MELODIC_AUGMENTED_SECOND = "melodic augmented second"
    UNRESOLVED_CHORDAL_SEVENTH = "unresolved chordal 7th"
    UNRESOLVED_LEADING_TONE = "unresolved leading tone in outer voice"
    UNRESOLVED_FLAT_TWO = "unresolved flat scale degree 2 in neapolitan chord"
    CADENTIAL_SIX_FOUR_VOICING = "cadential 64 voicing not correct"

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

_PARALLEL_VIOLATIONS = {"P5": ViolationType.PARALLEL_FIFTHS, "P1": ViolationType.PARALLEL_OCTAVES}

def parallel_perfects(v1: Voicing, v2: Voicing) -> list[Violation]:
    """Check if two voicings violate parallel 5ths/12ths or parallel octaves/unison and return a list of Violations."""
    violations = []
    for high, low, (u1, l1), (u2, l2) in _voice_pairs(v1, v2):
        if u1 == u2 or l1 == l2: # do not raise a violation when either voice does not move
            continue
        i1 = interval.Interval(l1, u1).simpleName # P12 -> P5 and P8 -> P1
        i2 = interval.Interval(l2, u2).simpleName
        if i1 == i2 and i1 in _PARALLEL_VIOLATIONS:
            violations.append(Violation(_PARALLEL_VIOLATIONS[i1], (high, low), (v1, v2)))
    return violations

def voice_overlap(v1: Voicing, v2: Voicing) -> list[Violation]:
    """Check if two voicings have overlap between voices."""
    violations = []
    for high, low, (u1, l1), (u2, l2) in _voice_pairs(v1, v2):
        if u2 < l1 or l2 > u1:
            violations.append(Violation(ViolationType.VOICE_OVERLAP, (high, low), (v1, v2)))
    return violations

_MELODIC_VIOLATIONS = {"A4": ViolationType.MELODIC_TRITONE, "d5": ViolationType.MELODIC_TRITONE, "A2": ViolationType.MELODIC_AUGMENTED_SECOND}

def melodic_dissonance(v1: Voicing, v2: Voicing) -> list[Violation]:
    """Check for melodic tritones and augmented seconds in upper voices."""
    violations = []
    for voice, p1, p2 in zip(VOICES, v1.upper(), v2.upper()):
        i = interval.Interval(p1, p2).simpleName
        if i in _MELODIC_VIOLATIONS:
            violations.append(Violation(_MELODIC_VIOLATIONS[i], (voice,), (v1, v2)))
    return violations

def smooth_cost(v1: Voicing, v2: Voicing) -> float:
    score = 0.0
    for p1, p2 in zip(v1.upper(), v2.upper()):
        score += max(0, abs(interval.Interval(p1, p2).semitones) - 4) 
    score += max(0, abs(interval.Interval(v1.bass, v2.bass).semitones) - 7)
    
    return score

def doubling_cost(v: Voicing) -> float:
    return 0.0

type Rule = Callable[[Voicing, Voicing], list[Violation]]

RULES: list[Rule] = [parallel_perfects, voice_overlap, melodic_dissonance]

def check_rules(v1: Voicing, v2: Voicing) -> list[Violation]:
    return [viol for rule in RULES for viol in rule(v1, v2)]