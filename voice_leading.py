import itertools
from enum import Enum
from music21 import interval
from voicing import Voicing, VOICES
from dataclasses import dataclass

class ViolationType(Enum):
    PARALLEL_FIFTHS = "parallel 5ths"
    PARALLEL_OCTAVES = "parallel octaves"
    PARALLEL_UNISON = "parallel unison"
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


def _voice_pairs(current: Voicing, after: Voicing):
    """Yield (upper_name, lower_name, (u1, l1), (u2, l2)) for all 6 voice pairs."""
    c, a = tuple(current), tuple(after)
    for high, low in itertools.combinations(range(4), 2):
        yield VOICES[high], VOICES[low], (c[high], c[low]), (a[high], a[low])

def smooth_cost(current: Voicing, after: Voicing) -> float:
    score = 0.0
    for p1, p2 in zip(current.upper(), after.upper()):
        score += max(0, interval.Interval(p1, p2).semitones - 4) 
    score += max(0, interval.Interval(current.bass, after.bass).semitones - 7)
    
    return score

def doubling_cost(current: Voicing) -> float:
    return 0.0