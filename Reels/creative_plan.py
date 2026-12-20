"""Deterministic scene cues from tiny grayscale samples of approved ranges."""
import subprocess


def analyze(path,start,seconds):
    still = path.suffix.lower() in ('.jpg','.png','.jpeg')
    # Sample at most six vertical crops. Never scan the unselected lead or tail.
    seek = [] if still else ['-ss',str(start),'-t',str(seconds)]
    filters = 'scale=36:64:force_original_aspect_ratio=increase,crop=36:64,format=gray'
    if not still:
        filters = f'fps={6/seconds}:round=up,'+filters
    raw = subprocess.check_output(['ffmpeg','-v','error','-nostdin',*seek,'-i',str(path),
        '-an','-vf',filters,'-frames:v','6','-f','rawvideo','-'],timeout=90)
    frames = [raw[i:i+2304] for i in range(0,len(raw),2304)]
    if not frames:
        raise ValueError('No samples in the approved range')
    def difference(a,b):
        return sum(abs(x-y) for x,y in zip(a,b))/len(a)
    motion = sum(difference(a,b) for a,b in zip(frames,frames[1:]))/max(1,len(frames)-1)
    def texture(y):
        return sum(difference(f[y*36:(y+10)*36],f[(y+1)*36:(y+11)*36])+
                   difference(f[y*36:(y+10)*36],f[y*36+1:(y+10)*36+1]) for f in frames)
    band = min([('upper',9),('middle',26),('lower',41)],key=lambda p:texture(p[1]))
    return dict(motion=round(motion,2),brightness=round(sum(map(sum,frames))/len(raw)),
                title=band[0],still=still)


def decisions(shots,cues,look):
    result = []
    for i,(shot,cue) in enumerate(zip(shots,cues)):
        seconds = shot['seconds']
        change = abs(cue['brightness']-cues[i-1]['brightness']) if i else 0
        active = cue['motion']>=16
        speed = 'normal'
        if not cue['still']:
            if active and seconds>=1:
                speed = 'slow motion'
            elif seconds>=6 and 1<=cue['motion']<16:
                speed = 'time-lapse'
        effect = 'cut'
        if seconds>=.6:
            if look=='adventure' and (active or change>=40):
                effect = 'pixel'
            elif look=='food' and cue['still'] and seconds>=1:
                effect = 'tiles'
            elif change>=40 or (look=='cinematic' and not active) or (not i and look=='travel'):
                effect = 'fade'
        result.append(dict(**cue,effect=effect,suggestedSpeed=speed))
    return result
