from realize import realize
from score import to_score

def run_realization(key_str: str, time_signature: str, progression: list[str], rhythm: list[float]):
    voicings = realize(progression, key_str)
    if voicings is None:
        print("Could not find valid realization")
    else:
        score = to_score(voicings, time_signature, key_str, rhythm)
        score.show("musicxml")

if __name__ == "__main__":
    run_realization("AM", "4/4", ["I","IV","V","I"], [2]*4)
    # run_realization("B-m", "3/4", ["i","iio6","Cad64","V7","i"], [2,1,2,1,3])
    # run_realization("EbM", "6/8", ["I","vi","V7/V","V","I","iv","V7","I"], [1.5]*8)
    # run_realization("Abm", "4/4", ["i","bII","Cad64","V7","i"], [2,2,2,2,4])