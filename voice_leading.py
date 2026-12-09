import itertools
from functools import cache
from music21 import interval, pitch
from voicing import VOICES, Voicing, VoicedRN, RNInfo
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class Violation:
    message: str
    voices: tuple[str, ...]
    voicings: tuple[Voicing, ...]

    def __str__(self) -> str:
        return f"{self.message} between {' and '.join(self.voices)} {'/'.join(map(str, self.voicings))}"

@dataclass(frozen=True)
class IntervalInfo:
    simple_name: str
    directed: int

@cache
def _interval_cache(p1_name: str, p2_name: str) -> IntervalInfo:
    i = interval.Interval(pitch.Pitch(p1_name), pitch.Pitch(p2_name))
    return IntervalInfo(i.simpleName, i.generic.directed)

def interval_info(p1: pitch.Pitch, p2: pitch.Pitch) -> IntervalInfo:
    return _interval_cache(p1.nameWithOctave, p2.nameWithOctave)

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
        i1 = interval_info(l1, u1).simple_name # P12 -> P5 and P8 -> P1
        i2 = interval_info(l2, u2).simple_name
        if i1 == i2:
            if i1 == "P5":
                violations.append(Violation("parallel 5ths", (high, low), (v1, v2)))
            elif i1 == "P1":
                violations.append(Violation("parallel octaves", (high, low), (v1, v2)))
    return violations

def voice_overlap(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check if two voicings have overlap between voices."""
    v1, v2 = rn1.voicing, rn2.voicing
    violations = []
    for high, low, (u1, l1), (u2, l2) in _voice_pairs(v1, v2):
        if u2 < l1 or l2 > u1:
            violations.append(Violation("voice overlap", (high, low), (v1, v2)))
    return violations

def melodic_dissonance(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check for melodic tritones and augmented seconds in upper voices."""
    v1, v2 = rn1.voicing, rn2.voicing
    violations = []
    for voice, p1, p2 in zip(VOICES, v1.upper(), v2.upper()):
        i = interval_info(p1, p2).simple_name
        if i == "A4" or i == "d5":
            violations.append(Violation("melodic tritone", (voice,), (v1, v2)))
        elif i == "A2":
            violations.append(Violation("melodic augmented 2nd", (voice,), (v1, v2)))
    return violations

@cache
def _need_lt_resolution(info1: RNInfo, info2: RNInfo) -> bool:
    """Return True if moving from info1 to info2 requires the leading tone to resolve up, False otherwise."""
    if info1.lt_name not in info1.pitch_names:
        return False
    if info1.tonic_name not in info2.pitch_names:
        return False
    if info1.is_cadential or info1.scale_degree not in (5, 7) or info1.is_aug6:
        return False
    return True

@cache
def _need_seventh_resolution(info1: RNInfo, info2: RNInfo) -> bool:
    """Return True if moving from info1 to info2 requires the chordal 7th to resolve down by step, False otherwise."""
    return (info1.is_seventh and not info1.is_aug6 and info1.root_name != info2.root_name and info1.seventh_res_step in info2.steps)

def tendency_tone_resolution(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check for resolution of tendency tones, including leading tones, chordal 7ths, b2 in neapolitan chords, and #4 and b6 in +6 chords."""
    v1, v2 = rn1.voicing, rn2.voicing
    info1, info2 = rn1.info, rn2.info
    lt_resolution = _need_lt_resolution(info1, info2)
    seventh_resolution = _need_seventh_resolution(info1, info2)

    violations = []
    for voice, p1, p2 in zip(VOICES, v1, v2):
        if p1 == p2:
            continue
        if voice in ("soprano", "bass") and lt_resolution:
            if p1.name == info1.lt_name and not (p2.name == info1.tonic_name and p2 > p1):
                violations.append(Violation("leading tone not resolved up", (voice,), (v1, v2)))
        if seventh_resolution and p1.name == info1.seventh_name:
            if interval_info(p1, p2).directed != -2:
                violations.append(Violation("chordal 7th not resolved down", (voice,), (v1, v2)))
        if info1.is_neapolitan:
            if p1.name == info1.root_name and not (p2.name in (info1.lt_name, info1.tonic_name) and p2 < p1):
                violations.append(Violation("b2 not resolved down to leading tone in bII6", (voice,), (v1, v2)))
        if info1.is_aug6:
            if p1.name == info1.sharp4_name and not (p2.name == info1.dominant_name and p2 > p1):
                violations.append(Violation("#4 not resolved up to 5 in augmented 6 chord", (voice,), (v1, v2)))
            elif p1.name == info1.flat6_name and not (p2.name == info1.dominant_name and p2 < p1):
                violations.append(Violation("b6 not resolved down to 5 in augmented 6 chord", (voice,), (v1, v2)))

    return violations

def cadential_voicing(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    v1, v2 = rn1.voicing, rn2.voicing
    info1, info2 = rn1.info, rn2.info
    violations = []
    if info1.is_cadential and info2.root_name == info2.dominant_name and (info2.is_major_triad or info2.is_dominant_seven):
        scale = info2.key_pitch_names
        for voice, p1, p2 in zip(VOICES, v1.upper(), v2.upper()):
            is_step_down = interval_info(p1,p2).directed == -2
            if info2.is_major_triad and p1.name == scale[4] and p1 != p2:
                violations.append(Violation("incorrect cadential 6/4 voicing: 8-8", (voice,), (v1, v2)))
            elif info2.is_dominant_seven and p1.name == scale[4] and not(p2.name == scale[3] and is_step_down):
                violations.append(Violation("incorrect cadential 6/4 voicing: 8-7", (voice,), (v1, v2)))
            elif p1.name == scale[2] and not (p2.name == scale[1] and is_step_down):
                violations.append(Violation("incorrect cadential 6/4 voicing: 6-5", (voice,), (v1, v2)))
            elif p1.name == scale[0] and not (p2.name == info2.lt_name and is_step_down):
                violations.append(Violation("incorrect cadential 6/4 voicing: 4-3", (voice,), (v1, v2)))
    return violations

def doubling_cost(rn: VoicedRN) -> float:
    cost = 0.0
    info = rn.info
    voicing = rn.voicing
    pitches = [p.name for p in voicing]
    doubled = {p for p in pitches if pitches.count(p) > 1}
    if len(doubled) == 0: # no doubling, such as in a 7th chord
        return 0.0
    if len(doubled) > 1: # penalize doubling more than one pitch
        return 10.0
    doubled_name = doubled.pop()

    # in root position major and minor triads, prefer to double the root, then the fifth, then the third
    if (info.is_major_triad or info.is_minor_triad) and info.inversion == 0:
        if doubled_name == info.third_name:
            cost += 5.5
        elif doubled_name == info.fifth_name:
            cost += 1.5
    # in first inversion diminished triads, prefer to double the third
    elif info.is_diminished_triad and info.inversion == 1:
        if doubled_name != info.third_name:
            cost += 2.5
    return cost

def smooth_cost(rn1: VoicedRN, rn2: VoicedRN) -> float:
    v1, v2 = rn1.voicing, rn2.voicing
    cost = 0.0
    for p1, p2 in zip(v1.upper(), v2.upper()):
        i = interval_info(p1, p2)
        diatonic = abs(i.directed)
        if diatonic == 1 and i.simple_name != "P1": # 1.0 for augmented/diminished unison
            cost += 1.0
        else:
            cost += float((diatonic - 1)**2) # 1.0 for step, 4.0 for third, 9.0 for fourth etc. 
    cost += max(0.0, abs(interval_info(v1.bass, v2.bass).directed) - 5.0)
    return cost

def extra_cost(rn: VoicedRN) -> float:
    cost = 0.0
    # prefer not doubling in same octave
    if len({p.nameWithOctave for p in rn.voicing}) != 4:
        cost += 0.5

    # prefer complete chords
    if {p.name for p in rn.voicing} < rn.info.pitch_names:
        cost += 2.5
    return cost

type Rule = Callable[[VoicedRN, VoicedRN], list[Violation]]
RULES: list[Rule] = [parallel_perfects, voice_overlap, melodic_dissonance, tendency_tone_resolution, cadential_voicing]

def check_rules(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    return [viol for rule in RULES for viol in rule(rn1, rn2)]

def total_cost(prev: VoicedRN | None, curr: VoicedRN) -> float:
    cost = doubling_cost(curr) + extra_cost(curr)
    if prev is not None:
        cost += smooth_cost(prev, curr)
    return cost