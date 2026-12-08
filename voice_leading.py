import itertools
from music21 import interval, roman
from voicing import VOICES, Voicing, VoicedRN
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class Violation:
    message: str
    voices: tuple[str, ...]
    voicings: tuple[Voicing, ...]

    def __str__(self) -> str:
        return f"{self.message} between {' and '.join(self.voices)} {'/'.join(map(str, self.voicings))}"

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
        i = interval.Interval(p1, p2).simpleName
        if i == "A4" or i == "d5":
            violations.append(Violation("melodic tritone", (voice,), (v1, v2)))
        elif i == "A2":
            violations.append(Violation("melodic augmented 2nd", (voice,), (v1, v2)))
    return violations

def _need_lt_resolution(rn1: VoicedRN, rn2: VoicedRN) -> bool:
    """Return True if the roman numeral requires the leading tone to resolve up, False otherwise."""
    curr, next = rn1.info.rn, rn2.info.rn
    info = rn1.info
    k = info.local_key
    lt = k.getLeadingTone().name # type: ignore
    tonic = k.tonic.name # type: ignore
    if lt not in {p.name for p in curr.pitches}:
        return False
    if tonic not in {p.name for p in next.pitches}:
        return False
    if curr.figure.startswith('Cad') or curr.scaleDegree not in (5, 7) or curr.isAugmentedSixth():
        return False
    return True

def tendency_tone_resolution(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    """Check for resolution of tendency tones, including leading tones, chordal 7ths, b2 in neapolitan chords, and #4 and b6 in +6 chords."""
    v1, v2 = rn1.voicing, rn2.voicing
    info1, info2 = rn1.info, rn2.info
    rn = info1.rn
    k = info1.local_key
    tonic = k.tonic.name # type: ignore
    dominant = k.pitchFromDegree(5).name # type: ignore
    lt = k.getLeadingTone().name # type: ignore
    lt_resolution = _need_lt_resolution(rn1, rn2)
    seventh_res_letter = info1.root.transpose("M6").step
    rn2_letters = {p.step for p in info2.rn.pitches}
    
    violations = []
    for voice, p1, p2 in zip(VOICES, v1, v2):
        if p1 == p2:
            continue
        i = interval.Interval(p1, p2)
        if voice in ("soprano", "bass") and lt_resolution:
            if p1.name == lt and not (p2.name == tonic and p2 > p1):
                violations.append(Violation("leading tone not resolved up", (voice,), (v1, v2)))
        if rn.isSeventh() and not rn.isAugmentedSixth() and info1.root.name != info2.root.name and seventh_res_letter in rn2_letters:
            if p1.name == rn.seventh.name and i.generic.directed != -2: # type: ignore
                violations.append(Violation("chordal 7th not resolved down", (voice,), (v1, v2)))
        if rn.isNeapolitan():
            if p1.name == info1.root.name and not(p2.name in (lt, tonic) and p2 < p1):
                violations.append(Violation("b2 not resolved down to leading tone in bII6", (voice,), (v1, v2)))
        if rn.isAugmentedSixth():
            if p1.name == k.tonic.transpose("A4").name and not(p2.name == dominant and p2 > p1): # type: ignore
                violations.append(Violation("#4 not resolved up to 5 in augmented 6 chord", (voice,), (v1, v2)))
            elif p1.name == k.tonic.transpose("m6").name and not (p2.name == dominant and p2 < p1): # type: ignore
                violations.append(Violation("b6 not resolved down to 5 in augmented 6 chord", (voice,), (v1, v2)))

    return violations

def cadential_voicing(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    v1, v2 = rn1.voicing, rn2.voicing
    info1, info2 = rn1.info, rn2.info
    rn = info1.rn
    k = info1.local_key
    tonic = k.tonic.name # type: ignore
    dominant = k.pitchFromDegree(5).name # type: ignore
    lt = k.getLeadingTone().name # type: ignore
    
    violations = []
    return violations

def doubling_cost(rn: VoicedRN) -> float:
    cost = 0.0
    numer = rn.info.rn
    voicing = rn.voicing
    pitches = [p.name for p in voicing]
    doubled = {p for p in pitches if pitches.count(p) > 1}
    if len(doubled) == 0: # no doubling, such as in a 7th chord
        return 0.0
    if len(doubled) > 1: # penalize doubling more than one pitch
        return 10.0
    doubled_name = doubled.pop()

    # in root position major and minor triads, prefer to double the root, then the fifth, then the third
    if (numer.isMajorTriad() or numer.isMinorTriad()) and numer.inversion() == 0:
        if doubled_name == numer.third.name: # type: ignore
            cost += 5.5
        elif doubled_name == numer.fifth.name: # type: ignore
            cost += 1.5
    # in first inversion diminished triads, prefer to double the third
    elif numer.isDiminishedTriad() and numer.inversion() == 1:
        if doubled_name != numer.third.name: # type: ignore
            cost += 2.5
    return cost

def smooth_cost(rn1: VoicedRN, rn2: VoicedRN) -> float:
    v1, v2 = rn1.voicing, rn2.voicing
    cost = 0.0
    for p1, p2 in zip(v1.upper(), v2.upper()):
        i = interval.Interval(p1, p2)
        diatonic = i.generic.undirected
        if diatonic == 1 and i.semitones != 0: # 1.0 for augmented/diminished unison
            cost += 1.0
        else:
            cost += float((diatonic - 1)**2) # 1.0 for step, 4.0 for third, 9.0 for fourth etc. 
    cost += max(0.0, interval.Interval(v1.bass, v2.bass).generic.undirected - 5.0)
    return cost

def extra_cost(rn: VoicedRN) -> float:
    cost = 0.0
    # prefer not doubling in same octave
    if len({p.nameWithOctave for p in rn.voicing}) != 4:
        cost += 0.5

    # prefer complete chords
    if {p.name for p in rn.voicing} < {p.name for p in rn.info.rn.pitches}:
        cost += 2.5
    return cost

type Rule = Callable[[VoicedRN, VoicedRN], list[Violation]]
RULES: list[Rule] = [parallel_perfects, voice_overlap, melodic_dissonance, tendency_tone_resolution]

def check_rules(rn1: VoicedRN, rn2: VoicedRN) -> list[Violation]:
    return [viol for rule in RULES for viol in rule(rn1, rn2)]

def total_cost(prev: VoicedRN | None, curr: VoicedRN) -> float:
    cost = doubling_cost(curr) + extra_cost(curr)
    if prev is not None:
        cost += smooth_cost(prev, curr)
    return cost