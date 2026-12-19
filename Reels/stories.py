"""Model-independent ranking boundary. Candidates contain no filesystem paths."""
from typing import Protocol
from planner import recommend, score


class LabelProvider(Protocol):
    def labels(self, filename: str) -> list[str]:
        """Return normalized tags for one asset. Default operation is offline."""
        ...


class LocalLabels:
    def __init__(self, tags):
        self.tags = tags

    def labels(self, filename):
        tags = self.tags.get(filename, [])
        return [tag.lower() for tag in tags if isinstance(tag, str)] if isinstance(tags,list) else []


def stories(candidates, provider: LabelProvider, limit=25):
    # Reuse the same deduplicated sources and samples for all three treatments.
    pool = recommend(candidates, limit)
    samples = {name: (duration, frames) for name, duration, frames in candidates}
    metrics = {}
    for shot in pool:
        name = shot["file"]
        duration, frames = samples[name]
        changes = [sum(abs(a-b) for a,b in zip(x,y))/len(x)
                   for (_,x),(_,y) in zip(frames,frames[1:])]
        tags = " ".join(provider.labels(name))
        food = any(word in tags for word in ("food","meal","sushi","restaurant","cuisine","dessert","pizza","drink"))
        metrics[name] = (max(changes,default=0), max(score(f) for _,f in frames), food)
    def metric(shot):
        return metrics[shot["file"]]
    calm = sorted(pool,key=lambda s: metric(s)[1] - metric(s)[0]*0.5,reverse=True)
    energy = sorted(pool,key=lambda s: metric(s)[:2],reverse=True)
    travel = sorted(pool,key=lambda s:s["file"])
    tagged = [s for s in travel if metric(s)[2]]
    if tagged:
        travel.remove(tagged[0])
        travel.insert(0,tagged[0])
    results = []
    for title, ordered, rationale in [
        ("Cinematic",calm,"Detailed frames with less change between samples. Longer holds and slow motion."),
        ("High energy",energy,"Largest changes between sampled frames first. Short cuts and pixel transitions."),
        ("Food & travel",travel,"Food tag opens the sequence, then filename order." if tagged else
         "No matching food tags. Following filename order.")]:
        cuts = []
        remaining = 900
        for i, item in enumerate(ordered):
            if remaining <= 0:
                break
            shot = item.copy()
            duration = samples[shot["file"]][0]
            if title == "Cinematic":
                effect = "fade" if i == 0 else ("slow" if duration > 2 else "cut")
                target = 90
            elif title == "High energy":
                effect = "pixel" if i % 3 == 0 else "cut"
                target = 36
            else:
                effect = "tiles" if i % 5 == 2 else "cut"
                target = 75 if metric(item)[2] else 60
            still = shot["file"].lower().endswith((".png",".jpeg",".jpg"))
            speed = 0.5 if effect == "slow" else 1
            frames = min(target,remaining, target if still else int(duration*30/speed))
            if frames <= 0:
                continue
            start = 0 if still else min(shot["start"], max(0,duration-frames*speed/30))
            shot.update(start=start, seconds=frames/30, effect=effect)
            cuts.append(shot)
            remaining -= frames
        results.append(dict(title=title,reason=rationale,shots=cuts))
    return results
