"""Extract anonymous editing cues and render a separate, retimed vertical cut."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import subprocess
import tempfile

import audio_tools
import brief
import finish
from creative_plan import analyze
from director import execute
from reel import effects, run


def difference(a,b):
    return sum(abs(x-y) for x,y in zip(a,b))/len(a)


def extract(path):
    # Bound memory and sample time, including for long screen recordings.
    data = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),
        '-an','-vf','fps=10,scale=36:64,format=gray','-frames:v','1200',
        '-f','rawvideo','-'],timeout=150)
    images = [data[i:i+2304] for i in range(0,len(data),2304)]
    if len(images)<4:
        raise ValueError('Use at least 0.4 seconds of reference video')
    delta = [0]+[difference(a,b) for a,b in zip(images,images[1:])]
    light = [statistics.mean(f) for f in images]
    edges = [(0,'cut')]
    for i in range(1,len(images)-1):
        if i-edges[-1][0]<3:
            continue
        if light[i]<26 and min(light[max(0,i-3)],light[min(len(images)-1,i+3)])>55:
            edges.append((i,'fade'))
        elif delta[i]>max(35,3*statistics.median(delta[max(0,i-5):i])) and delta[i]>=delta[i+1]:
            edges.append((i,'cut'))
    segments = []
    for (start,effect),(end,_) in zip(edges,edges[1:]+[(len(images),'cut')]):
        if end-start<3:
            continue
        mid = images[(start+end)//2]
        left = b''.join(mid[i:i+18] for i in range(0,len(mid),36))
        right = b''.join(mid[i+18:i+36] for i in range(0,len(mid),36))
        tiled = statistics.pstdev(mid)>20 and difference(left,right)<9 and difference(mid[:1152],mid[1152:])<9
        changes = delta[start+1:end]
        avg = statistics.mean(changes)
        motion = 'ramp' if max(changes)>max(8,avg*2.5) else 'slow' if 0.3<avg<3 else 'normal'
        segments.append(dict(frames=3*(end-start),effect='tiles' if tiled else effect,motion=motion))
    return dict(version=1,fps=30,segments=segments)


def validate(recipe):
    if not isinstance(recipe,dict) or recipe.get('version')!=1 or recipe.get('fps')!=30:
        raise ValueError('Expected a 30 fps version 1 recipe')
    rows = recipe.get('segments')
    if not isinstance(rows,list) or not 1<=len(rows)<=400:
        raise ValueError('Invalid segment count')
    clean = []
    for row in rows:
        if (not isinstance(row,dict) or type(row.get('frames'))!=int or not 1<=row['frames']<=3600
            or row.get('effect') not in ('cut','fade','tiles','pixel')
            or row.get('motion') not in ('normal','ramp','slow')):
            raise ValueError('Invalid style cue')
        clean.append({k:row[k] for k in ('frames','effect','motion')})
    return dict(version=1,fps=30,segments=clean)


def schedule(shots,cues,recipe,beats):
    cuts = []
    cursor = 0
    for i,(shot,cue) in enumerate(zip(shots,cues)):
        n = round(shot['seconds']*30)
        if recipe:
            rows = recipe['segments']
            row = rows[i%len(rows)]
            effect,motion = row['effect'],row['motion']
            length = row['frames']
        else:
            motion = 'slow' if cue['motion']>=16 else 'ramp'
            effect = ('fade','pixel','cut')[i%3]
            length = n*2 if motion=='slow' else n
        if cue['still'] or n<12:
            motion = 'normal'
            if not recipe:
                length = n
        low,high = max(1,(n+1)//2),n*2
        if motion=='slow':
            low = min(high,round(1.5*n))
        length = max(low,min(high,length))
        target = cursor+length
        if i+1<len(shots):
            nearby = [b for b in beats if abs(b-target)<=6 and low<=b-cursor<=high]
            if nearby:
                length = min(nearby,key=lambda b:abs(b-target))-cursor
        cuts.append(dict(offset=cursor,frames=length,sourceFrames=n,motion=motion,
                         effect=effect if length>=9 else 'cut',titleBand=cue['title']))
        cursor += length
    return cuts


def render(folder,out,reference=None,music=None,title='',mode='pop',instructions=''):
    plan = brief.parse(instructions)
    title = title or plan['title']
    if plan['mute']:
        music = None
    if plan['sync'] and not music and not plan['mute']:
        raise ValueError('Select a soundtrack to synchronize beats')
    if mode not in ('pop','depth','surface') or len(title)>80:
        raise ValueError('Check title and placement')
    shots = execute(folder,out,'handoff',{}).get('shots',[])
    if not shots or any(s['effect']!='cut' for s in shots):
        raise ValueError('Choose an approved phone sequence')
    out.mkdir(parents=True,exist_ok=False)
    recipe = None
    if reference:
        if reference.suffix.lower()=='.json':
            if reference.stat().st_size>131072:
                raise ValueError('Recipe exceeds 128 KiB')
            recipe = validate(json.loads(reference.read_text()))
        else:
            recipe = validate(extract(reference))
        (out/'Recipe.json').write_text(json.dumps(recipe,indent=2))
    beats = []
    if music:
        audio_tools.analyze(music,out/'audio')
        with (out/'audio'/'Beats.csv').open() as f:
            beats = [round(float(r['seconds'])*30) for r in csv.DictReader(f)]
    cues = [analyze(folder/s['file'],s['start'],s['seconds']) for s in shots]
    cuts = schedule(shots,cues,recipe,beats)
    if instructions:
        brief.apply(cuts,cues,plan,beats)
        (out/'Direction.json').write_text(json.dumps(dict(plan,mode=mode,title=title),indent=2))
    total = sum(c['frames'] for c in cuts)
    (out/'StyleEdit.json').write_text(json.dumps(dict(fps=30,cuts=cuts,beats=beats),indent=2))
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        parts = []
        for i,(s,c) in enumerate(zip(shots,cuts)):
            n,m = c['sourceFrames'],c['frames']
            src = folder/s['file']
            args = ['-loop','1','-framerate','30'] if cues[i]['still'] else ['-ss',str(s['start'])]
            curve = f'N-0.48*{n}/(2*PI)*sin(2*PI*N/{n})' if c['motion']=='ramp' else 'N'
            vf = (f"fps=30,trim=end_frame={n},settb=AVTB,setpts='({curve})*{m}/{n}/(30*TB)',"
                  f"tpad=stop_mode=clone:stop_duration=1,fps=30,trim=end_frame={m},{finish.FIT},"
                  +effects[c['effect']])
            if plan['grade']=='cinematic':
                vf += ',eq=contrast=1.08:saturation=0.87'
            elif plan['grade']=='vivid':
                vf += ',eq=contrast=1.04:saturation=1.18'
            run('-filter_complex_threads','1','-filter_threads','1',*args,'-i',str(src),'-an',
                '-vf',vf,'-frames:v',str(m),*finish.ENCODE,'-bf','0',str(work/f'{i}.mp4'))
            parts.append(f"file '{i}.mp4'")
        (work/'list.txt').write_text('\n'.join(parts)+'\n')
        sound = ['-i',str(music),'-map','0:v','-map','1:a:0','-af','apad','-c:a','aac'] if music else ['-an']
        run('-f','concat','-safe','1','-i',str(work/'list.txt'),*sound,
            '-c:v','copy','-t',str(total/30),str(out/'Montage.mp4'))
    result = out/'Montage.mp4'
    if title and mode!='pop':
        finish.depth_montage(out,cuts,title,surface=mode=='surface')
        if (out/'DepthMontage.mp4').is_file():
            result = out/'DepthMontage.mp4'
    if title and result.name=='Montage.mp4':
        ms = min(3000,total*1000//30)
        words = ' '.join(title.split())
        sub = out/'Title.srt'
        sub.write_text(f'1\n00:00:00,000 --> 00:00:{ms//1000:02},{ms%1000:03}\n{words}\n')
        finish.captions(sub,out)
        ass = out/'Pop.ass'
        y = {'upper':405,'middle':925,'lower':1380}[cuts[0]['titleBand']]
        ass.write_text(ass.read_text().replace(r'{\fad',r'{\an5\pos(540,'+str(y)+r')\fad'))
        finish.burn(result,out)
        result = out/'Captioned.mp4'
    if plan['ending']:
        sub = out/'Ending.srt'
        def stamp(ms):
            return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
        end = total*1000//30
        sub.write_text(f"1\n{stamp(max(end//2,end-1800))} --> {stamp(end)}\n{plan['ending']}\n")
        if result.name=='Captioned.mp4':
            result = result.rename(out/'Opening.mp4')
            (out/'Pop.ass').rename(out/'Opening.ass')
        finish.captions(sub,out)
        finish.burn(result,out)
        result = out/'Captioned.mp4'
    count = int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=nb_frames','-of','csv=p=0',str(result)]))
    if count!=total:
        raise ValueError('Unexpected frame count. Check media and approved ranges.')
    run('-ss',str(min(0.5,(total-1)/30)),'-i',str(result),'-frames:v','1',str(out/'Cover.jpg'))
    result.rename(out/'Social.mp4')
    return cuts


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('project',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--reference',type=Path)
    cli.add_argument('--music',type=Path)
    cli.add_argument('--title',default='')
    cli.add_argument('--mode',choices=['pop','depth','surface'],default='pop')
    a = cli.parse_args()
    render(a.project.resolve(),a.output.resolve(),a.reference,a.music,a.title,a.mode)
