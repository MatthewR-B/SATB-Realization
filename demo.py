from score import to_score
from voice_leading import check_rules, VoicedRN
from voicing import generate_voicings, RNInfo
from music21 import roman

# Demonstrate voicings
voicings = generate_voicings(RNInfo.from_rn(roman.RomanNumeral("V", "CM")))
to_score(voicings, "4/4", "CM", [1]*len(voicings)).show()

# Demonstrate rule checking
rn1 = VoicedRN.from_names("CM", "I", ["E4","C4","G3","C3"])
rn2 = VoicedRN.from_names("FM", "IV", ["A4","F4","C4","F3"])
to_score([rn1,rn2], "4/4", "CM", [2,2]).show("musicxml")
print("\n".join(str(violation) for violation in check_rules(rn1, rn2)))
