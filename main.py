from realize import realize
from score import to_score

if __name__ == "__main__":
    key_str = "Bm"
    # progression = ["I","vi","V7/V","V","I","iv","V7","I"]
    # progression = ["I","ii","bIII","I","V7","I"]
    progression = ["i","V7/V","V","i"]
    
    voicings = realize(progression, key_str)
    if voicings is None:
        print("Could not find valid realization")
    else:
        score = to_score(voicings, "4/4", key_str, (2,2))
        score.write("musicxml", fp="realization.xml")
        score.show("musicxml")