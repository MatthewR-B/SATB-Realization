from music21 import key, roman
from voicing import Voicing, RNInfo, VoicedRN, generate_voicings
from voice_leading import check_rules, doubling_cost, smooth_cost, extra_cost

def realize(progression: list[str], key_str: str) -> list[Voicing] | None:
    k = key.Key(key_str)
    infos = [RNInfo.from_rn(roman.RomanNumeral(rn_str, k)) for rn_str in progression]
    initial_candidates = [generate_voicings(info) for info in infos]
    if not all(initial_candidates): # make sure all chords have voicing candidates
        return None
    best_voicing, _ = _realize_helper(initial_candidates, [], (0.0, 0.0), (None, (float("inf"), float("inf"))))
    return None if best_voicing is None else [rn.voicing for rn in best_voicing]

# store a complete realization and its cost. cost is roughly (doubling_cost, smooth_cost + extra_cost), so it prioritizes correct doubling over smooth voice leading
type VoicingsCostPair = tuple[list[VoicedRN] | None, tuple[float,float]]

def _realize_helper(initial_candidates: list[list[VoicedRN]], voicings: list[VoicedRN], cost: tuple[float, float], best: VoicingsCostPair) -> VoicingsCostPair:
    i = len(voicings)
    if i == len(initial_candidates):
        return (voicings, cost) if cost < best[1] else best

    # consider all valid voicings for first chord. check hard rules against previous voicing for all others
    if i == 0:
        candidates = [(v, (doubling_cost(v), extra_cost(v))) for v in initial_candidates[i]]
    else:
        prev = voicings[-1]
        candidates = [(v, (doubling_cost(v), smooth_cost(prev,v) + extra_cost(v))) for v in initial_candidates[i] if not check_rules(prev, v)]
    candidates.sort(key = lambda v: v[1]) # sort by score to try best options first
    
    # recursively try adding each voicing candidate
    new_best = best
    for v, c in candidates:
        # bound search if cost of adding this voicing results in greater cost than best complete realization
        new_cost = (cost[0] + c[0], cost[1] + c[1])
        if new_cost >= new_best[1]:
            break
        result = _realize_helper(initial_candidates, voicings + [v], new_cost, new_best)
        if result[1] < new_best[1]:
            new_best = result
    return new_best