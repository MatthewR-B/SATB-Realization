from music21 import roman
from SATBRealization import *
from voicing import *
from voice_leading import *

key_str = "CM"
progression = ["I","vi","V7/V","V","I","iv","V7","I"]

satb = SATBRealization("4/4", key_str, (2,2))
# for c in progression:
#     rn = roman.RomanNumeral(c, key_str)
#     satb.chords.append(next(generate_voicings(rn)))

def smoothest_voicings(progression: list[str], key_str: str) -> list[Voicing]:
    voicings: list[Voicing] = []
    for i, c in enumerate(progression):
        rn = roman.RomanNumeral(c, key_str)
        gen = generate_voicings(rn)
        if i == 0:
            voicings.append(next(gen))
        else:
            voicings.append(min(gen, key=lambda v: (not v.is_complete(rn), smooth_score(voicings[i-1], v))))
    return voicings

for v in smoothest_voicings(progression, key_str):
    satb.chords.append(v)

satb.to_score().show()