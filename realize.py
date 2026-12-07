from music21 import key, roman
from voicing import Voicing, RNInfo, VoicedRN, generate_voicings
from voice_leading import check_rules, doubling_cost, smooth_cost, extra_cost

def realize(progression: list[str], key_str: str) -> list[Voicing] | None:
    k = key.Key(key_str)
    infos = [RNInfo.from_rn(roman.RomanNumeral(rn_str, k)) for rn_str in progression]
    initial_candidates = [generate_voicings(info) for info in infos]
    if not all(initial_candidates): # make sure all chords have voicing candidates
        return None
    result = _realize_helper(initial_candidates, len(progression), [])
    return None if result is None else [rn.voicing for rn in result]

def _realize_helper(initial_candidates: list[list[VoicedRN]], n: int, voicings: list[VoicedRN]) -> list[VoicedRN] | None:
    i = len(voicings)
    if i == n:
        return voicings

    # consider all valid voicings for first chord. check hard rules against previous voicing for all others, then sort by soft rules.
    if i == 0:
        candidates = initial_candidates[i].copy()
        candidates.sort(key = lambda v: (doubling_cost(v), extra_cost(v)))
    else:
        prev = voicings[-1]
        candidates = [v for v in initial_candidates[i] if not check_rules(prev, v)]
        # prioritize correct doubling over smooth voice leading, and smooth voice leading over complete chords and avoiding unison
        candidates.sort(key = lambda v: (doubling_cost(v), smooth_cost(prev, v) + extra_cost(v)))

    # recursively try adding each voicing candidate
    for v in candidates:
        realized = _realize_helper(initial_candidates, n, voicings + [v])
        if realized is not None:
            return realized
    
    # no valid voicings for this or no possible voicings for the rest of the progression, so backtrack
    return None