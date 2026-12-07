from music21 import roman, key
from score import to_score
from voicing import generate_voicings
from voice_leading import Voicing, check_rules, doubling_cost, smooth_cost

key_str = "FM"
progression = ["I","vi","V7/V","V","I","iv","V7","I"]
# progression = ["I","ii","bIII","I","V7","I"]

def realize(progression: list[str], key_str: str) -> list[Voicing] | None:
    k = key.Key(key_str)
    initial_candidates = [generate_voicings(roman.RomanNumeral(rn_str, k)) for rn_str in progression]
    if not all(initial_candidates): # make sure all chords have voicing candidates
        return None
    return _realize_helper(initial_candidates, len(progression), [])

def _realize_helper(initial_candidates: list[list[Voicing]], n: int, voicings: list[Voicing]) -> list[Voicing] | None:
    i = len(voicings)
    if i == n:
        return voicings

    # consider all valid voicings for first chord. check hard rules against previous voicing for all others, then sort by soft rules.
    if i == 0:
        candidates = initial_candidates[i].copy()
        candidates.sort(key = doubling_cost)
    else:
        prev = voicings[-1]
        candidates = [v for v in initial_candidates[i] if not check_rules(prev, v)]
        candidates.sort(key = lambda v: (doubling_cost(v), smooth_cost(prev, v))) # prioritize correct doubling over smooth voice leading

    # recursively try adding each voicing candidate
    for v in candidates:
        realized = _realize_helper(initial_candidates, n, voicings + [v])
        if realized is not None:
            return realized
    
    # no valid voicings for this or no possible voicings for the rest of the progression), so backtrack
    return None

if __name__ == "__main__":
    voicings = realize(progression, key_str)
    if voicings is None:
        print("Could not find valid realization")
    else:
        score = to_score(voicings, "4/4", key_str, (2,2))
        score.show("musicxml")