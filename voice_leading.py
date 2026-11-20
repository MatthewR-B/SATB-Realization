from music21 import interval
from voicing import Voicing

def smooth_score(current: Voicing, after: Voicing) -> float:
    score = 0.0
    for p1, p2 in zip(current.upper(), after.upper()):
        score += max(0, interval.Interval(p1, p2).semitones - 4) 
    score += max(0, interval.Interval(current.bass, after.bass).semitones - 7)
    
    return score