"""Conservative rectangle association for short, continuous shots."""
import json
import math
from pathlib import Path
import subprocess

from planes import expand, validate


def candidates(sample):
    for item in sample['candidates']:
        try:
            q = validate(item['quad'])
        except ValueError:
            continue
        w = max(q[::2])-min(q[::2])
        h = max(q[1::2])-min(q[1::2])
        p = list(zip(q[::2],q[1::2]))
        area = sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1]))/2
        if item['confidence']>=.55 and .035<=area<=.74 and w>=.22 and h>=.07:
            yield q, area, item['confidence']


def distance(a,b):
    return max(math.hypot(a[i]-b[i],a[i+1]-b[i+1]) for i in range(0,8,2))


def follow(samples, target=None):
    keys = []
    previous = None
    for n,sample in enumerate(samples):
        if previous is not None:
            change = sum(abs(a-b) for a,b in zip(previous,sample['luma']))/256
            if change>55:
                raise ValueError(f'Possible scene cut at frame {n}')
        previous = sample['luma']
        options = list(candidates(sample))
        if not keys:
            if not options:
                raise ValueError('No clear surface at the start')
            if target is None:
                quad,area,_ = max(options,key=lambda x:x[1]*x[2])
            else:
                if type(target) is not int or not 0<=target<len(options):
                    raise ValueError('Unknown target')
                quad,area,_ = options[target]
        else:
            gap = n-keys[-1]['frame']
            predicted = keys[-1]['quad']
            stable = False
            if len(keys)>=3 and keys[-3]['frame']==n-gap-2:
                a,b,c = [k['quad'] for k in keys[-3:]]
                stable = distance([2*y-x for x,y in zip(a,b)],c)<.012
                if stable:
                    predicted = [z+gap*(z-x)/2 for x,z in zip(a,c)]
            matches = []
            for q,size,confidence in options:
                delta = distance(q,keys[-1]['quad'])
                if delta<=min(.05*gap,.105) and .70<=size/area<=1.40:
                    error = distance(q,predicted)
                    if not stable or error<=.035:
                        matches.append((error+.01*(1-confidence),q,size))
            if not matches:
                if gap>(5 if stable else 2):
                    raise ValueError(f'Surface lost at frame {n}')
                continue
            matches.sort()
            if len(matches)>1 and matches[1][0]-matches[0][0]<.008 and distance(matches[0][1],matches[1][1])>.025:
                raise ValueError(f'Ambiguous surfaces at frame {n}')
            _,quad,area = matches[0]
        keys.append(dict(frame=n,quad=quad))
    if not keys or keys[-1]['frame']!=len(samples)-1 or len(keys)<.8*len(samples):
        raise ValueError('Insufficient continuous surface coverage')
    recipe = dict(version=1,fps=30,keys=keys)
    expand(recipe,len(samples))
    return recipe


def detect(frames,out,pick=False):
    samples = json.loads(subprocess.check_output(['swift',str(Path(__file__).with_name('Surfaces.swift')),str(frames)]))
    report = dict(frames=len(samples))
    if pick:
        from surface_picker import choose
        index,recipe = choose(frames,samples)
        report['selected'] = index+1
    try:
        if not pick:
            recipe = follow(samples)
        report.update(mode='surface',observations=len(recipe['keys']))
    except ValueError as exc:
        recipe = None
        report.update(mode='stationary',reason=str(exc))
        print('Using stationary depth placement.',exc)
    (out/'Tracking.json').write_text(json.dumps(report,indent=2))
    return recipe
