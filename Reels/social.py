"""Optional delivery copies from the rendered cut. No changes to the original timeline."""
import datetime
import json
import statistics
import subprocess
import tempfile
from pathlib import Path

from planner import score

# saturation, contrast, warmth, opening duration in frames
LOOKS = {'travel': (1.12, 1.04, .025, 24), 'food': (1.17, 1.03, .045, 30),
         'adventure': (1.08, 1.10, -.02, 15), 'cinematic': (.87, 1.09, -.035, 36)}
FORMATS = {'reel': 17, 'story': 21}


def options(value):
    if not isinstance(value, dict):
        raise ValueError('Expected social settings')
    opts = dict(look='travel', format='reel', hook=False, motion='normal',
                location='', date='', audio=False, correct=True)
    if value.keys() - opts.keys():
        raise ValueError('Unknown social setting')
    opts.update(value)
    for name, choices in [('look', LOOKS), ('format', FORMATS), ('motion', ('normal','ramp','slow'))]:
        if not isinstance(opts[name], str) or opts[name] not in choices:
            raise ValueError('Invalid '+name)
    if any(type(opts[k]) is not bool for k in ('hook','audio','correct')):
        raise ValueError('Use true or false for switches')
    if opts['audio'] and opts['motion'] != 'normal':
        raise ValueError('Choose normal speed for original audio')
    label = opts['location']
    if not isinstance(label,str) or len(label)>32 or not label.isprintable() or set(label) & set('{}\\'):
        raise ValueError('Enter a short plain text location')
    date = opts['date']
    if not isinstance(date,str) or (date and datetime.date.fromisoformat(date).isoformat() != date):
        raise ValueError('Use YYYY-MM-DD')
    return opts


def ff(root, *args):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-filter_threads','2',*map(str,args)],
                   cwd=root,check=True)


def overlay(root, settings):
    text = '   ·   '.join(s for s in (settings['location'].strip(), settings['date']) if s)
    if not text:
        return ''
    filters = subprocess.check_output(['ffmpeg','-hide_banner','-filters'])
    if b' ass ' not in filters:
        raise ValueError('Animated labels need FFmpeg with libass. Clear location and date to continue.')
    size = min(64, 1450//len(text))
    (root/'Label.ass').write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Place,Arial,{size},&H00FFFFFF,&H00FFFFFF,&H00241A12,&H70000000,-1,0,0,0,100,100,1,0,1,4,2,5,65,65,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:03.00,Place,,0,0,0,,""" +
        r'{\move(540,1460,540,1370,0,440)\fad(140,350)}'+text+'\n',encoding='utf-8')
    return ',ass=Label.ass'


def inspect(path):
    count = int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=nb_frames','-of','csv=p=0',str(path)]))
    indices = sorted({min(count-1,int(count*f)) for f in (.22,.5,.78)})
    select = '+'.join(f'eq(n,{i})' for i in indices)
    raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),
        '-vf',f"select='{select}',scale=18:32",'-vsync','0','-pix_fmt','gray','-f','rawvideo','-'])
    if len(raw)!=576*len(indices):
        raise ValueError('Cannot sample rendered shot')
    frames = [raw[i:i+576] for i in range(0,len(raw),576)]
    best = max(range(len(indices)),key=lambda i:score(frames[i]))
    return count, indices[best], score(frames[best]), statistics.mean(raw)


def export(folder, root, shots, settings):
    root = root.resolve()
    label = overlay(root,settings)
    sat, contrast, warmth, hook = LOOKS[settings['look']]
    paths = [root/f'shot-{i+1:03}.mp4' for i in range(len(shots))]
    stats = [inspect(path) for path in paths]
    best = max(range(len(paths)),key=lambda i:stats[i][2])
    grades = []
    for _,_,_,light in stats:
        adjust = max(-.065,min(.065,(120-light)/680)) if settings['correct'] else 0
        grades.append(f'eq=brightness={adjust}:saturation={sat}:contrast={contrast},colorbalance=rm={warmth}:bm={-warmth}')
    ff(root,'-i',paths[best],'-vf',f"select='eq(n,{stats[best][1]})',"+grades[best],
       '-frames:v',1,'-q:v',2,'Cover.jpg')
    video = ['-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-bf','0',
             '-crf',FORMATS[settings['format']],'-video_track_timescale','15360']
    total = 0
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        parts = []
        def add(source, vf, count, audio=None):
            nonlocal total
            part = Path(tmp)/f'p{len(parts)}.mp4'
            ff(root,*source,'-vf',vf,'-frames:v',count,'-an',*video,part)
            if int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                    '-show_entries','stream=nb_frames','-of','csv=p=0',str(part)])) != count:
                raise ValueError('Unexpected social clip length')
            if settings['audio']:
                wav = part.with_suffix('.wav')
                inputs = audio or ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
                ff(root,*inputs,'-vn','-af',f'aresample=48000,apad,atrim=end_sample={count*1600}',
                   '-ac',2,'-ar',48000,wav)
            total += count
            parts.append(part)
        if settings['hook']:
            add(['-loop','1','-framerate','30','-i','Cover.jpg'],
                "zoompan=z='min(1+on*0.002,1.09)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,setsar=1",hook)
        for path, shot, stat, grade in zip(paths,shots,stats,grades):
            count = stat[0]
            origin = (folder/shot['file']).resolve()
            movie = origin.suffix.lower() in ('.mov','.mp4','.m4v')
            sound = None
            if movie and settings['audio']:
                if shot.get('effect') in ('slow','fast'):
                    raise ValueError('Remove shot speed effects before including camera audio')
                if subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
                        '-show_entries','stream=index','-of','csv=p=0',str(origin)]).strip():
                    sound = ['-ss',str(shot.get('start',0)),'-i',origin,'-map','0:a:0']
            if movie and shot.get('effect','cut') == 'cut':
                if settings['motion']=='slow':
                    grade += ',setpts=2*PTS'
                    count *= 2
                elif settings['motion']=='ramp' and count>=12:
                    # Smoothly accelerate at the edges and hold the middle. Endpoints stay fixed.
                    grade += f",setpts='PTS-0.45*{count}/(30*2*PI*TB)*sin(2*PI*N/{count})'"
            add(['-i',path],grade+',tpad=stop_mode=clone:stop_duration=1,fps=30,setsar=1',count,sound)
        def playlist(ext):
            file = Path(tmp)/('parts'+ext+'.txt')
            file.write_text(''.join(f"file '{p.stem}{ext}'\n" for p in parts))
            return ['-f','concat','-safe','1','-i',file]
        sound = playlist('.wav')+['-map','0:v','-map','1:a','-c:a','aac','-b:a','192k'] if settings['audio'] else ['-an']
        encoding = ['-vf',label[1:],*video] if label else ['-c:v','copy']
        ff(root,*playlist('.mp4'),*sound,*encoding,'-movflags','+faststart','Social.mp4')
    report = dict(settings=settings,frames=total,coverShot=best+1,coverFrame=stats[best][1])
    (root/'Social.json').write_text(json.dumps(report,indent=2))
    return report
