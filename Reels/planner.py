"""Portable, deterministic shot selection. No UI, filesystem or FFmpeg dependency."""
import math
from statistics import mean, pstdev


def score(frame):
    # 18 x 32 luminance samples, row-major. Favor detail and balanced exposure.
    edges = mean(abs(frame[i] - frame[i-1]) for i in range(len(frame)) if i % 18)
    return round(min(edges, 48) + min(pstdev(frame), 64) / 2 - abs(mean(frame)-128)/5, 2)


def recommend(candidates, limit=15):
    if type(limit) is not int or not 1 <= limit <= 25:
        raise ValueError("Limit must be 1 to 25")
    ranked = []
    for name, duration, samples in candidates:
        length = min(2, math.floor(duration*30)/30)
        if length < 1/30 or not samples:
            continue
        start, frame = max(samples, key=lambda pair: score(pair[1]))
        ranked.append((score(frame), name, start, length, frame))
    selected = []
    for quality, name, start, length, frame in sorted(ranked, key=lambda x: -x[0]):
        if any(mean(abs(a-b) for a,b in zip(frame, prev)) < 6 for _,prev in selected):
            continue
        selected.append((dict(file=name, start=start, seconds=length, effect="cut"), frame))
        if len(selected) == limit:
            break
    # Strongest shot opens. Preserve phone sequence for the rest.
    shots = [s for s,_ in selected]
    if shots:
        shots[0]["effect"] = "fade"
        shots[1:] = sorted(shots[1:], key=lambda s: s["file"])
    return shots
