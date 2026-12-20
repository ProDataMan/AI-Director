"""Local, opt-in derivatives of an approved phone edit. All cut math uses 30 fps."""
import argparse
import csv
import json
import re
import subprocess
import tempfile
from pathlib import Path

from audio_tools import analyze
from reel import run

STILLS = {'.jpg', '.jpeg', '.png'}
ENCODE = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p']
FIT = 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1'


def plan(shots, beats, lengths):
    result = []
    cursor = 0
    for i, shot in enumerate(shots):
        start = round(30*shot.get('start', 0))
        frames = round(30*shot['seconds'])
        if not 1 <= frames <= 1800 or start < 0 or shot.get('effect','cut') != 'cut':
            raise ValueError('Expected a phone cut with valid marks')
        if lengths[i] is not None and start+frames > lengths[i]+1:
            raise ValueError('Mark exceeds source duration')
        # Never lengthen the approved selection to reach a beat.
        if i+1 < len(shots):
            matches = [b-cursor for b in beats if max(9, frames-6) <= b-cursor <= frames]
            frames = max(matches, default=frames)
        lead = tail = 0
        if i and frames >= 12 and result[-1]['frames'] >= 12:
            if lengths[i] is None or start >= 6:
                lead = 6
            elif lengths[i-1] is None or result[-1]['start']+result[-1]['frames']+6 <= lengths[i-1]:
                result[-1]['tail'] = 6
        result.append(dict(file=shot['file'], start=start, frames=frames, offset=cursor,
                           lead=lead, tail=tail))
        cursor += frames
    return result


def source_length(path):
    if path.suffix.lower() in STILLS:
        return None
    return int(30*float(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=duration','-of','csv=p=0',str(path)])))


def inputs(path, start=0):
    opts = ['-loop','1','-framerate','30'] if path.suffix.lower() in STILLS else ['-ss',str(start/30)]
    return opts+['-threads','2','-i',str(path)]


def montage(folder, out, music=None, tiles=False, depth_title=None):
    shots = json.loads((folder/'shots.json').read_text())
    if not 1 <= len(shots) <= 25:
        raise ValueError('Expected 1–25 shots')
    paths = [(folder/s['file']).resolve(strict=True) for s in shots]
    if any(p.parent != folder.resolve() or not p.is_file() for p in paths):
        raise ValueError('Sources must be in the project folder')
    beats = []
    if music:
        analyze(music, out/'audio')
        with (out/'audio'/'Beats.csv').open() as stream:
            beats = [round(float(row['seconds'])*30) for row in csv.DictReader(stream)]
    cuts = plan(shots, beats, [source_length(p) for p in paths])
    (out/'Edit.json').write_text(json.dumps(dict(fps=30, cuts=cuts),indent=2))
    args, graph = [], []
    for i,(path,c) in enumerate(zip(paths,cuts)):
        args.extend(inputs(path, max(0,c['start']-c['lead'])))
        n = c['frames']+c['lead']+c['tail']
        graph.append(f'[{i}:v]fps=30,trim=end_frame={n},setpts=PTS-STARTPTS,{FIT},format=yuv444p,fps=30,settb=AVTB[v{i}]')
        if not i:
            prev = '[v0]'
            continue
        overlap = c['lead']+cuts[i-1]['tail']
        if overlap:
            style = ('fade','smoothleft','pixelize')[(i-1)%3]
            join = f"xfade=transition={style}:duration=0.2:offset={(c['offset']-c['lead'])/30}"
        else:
            join = 'concat=n=2:v=1:a=0,fps=30,settb=AVTB'
        graph.append(f'{prev}[v{i}]{join}[o{i}]')
        prev = f'[o{i}]'
    total = cuts[-1]['offset']+cuts[-1]['frames']
    audio = ['-an']
    if music:
        args.extend(['-i',str(music)])
        audio = ['-map',f'{len(paths)}:a:0','-af','apad','-c:a','aac']
    run('-filter_complex_threads','1',*args,'-filter_complex',';'.join(graph),
        '-map',prev,*audio,'-t',str(total/30),*ENCODE,str(out/'Montage.mp4'))
    if depth_title:
        depth_montage(out, cuts, depth_title)
    if tiles:
        stills = [p for p in paths if p.suffix.lower() in STILLS][:4]
        if len(stills) < 2:
            raise ValueError('Collage needs at least two photos')
        args, graph = [], []
        for i,path in enumerate(stills):
            args.extend(inputs(path))
            graph.append(f'[{i}:v]scale=540:960:force_original_aspect_ratio=increase,crop=540:960,setsar=1,fade=in:s={i*5}:n=8[t{i}]')
        layout = ['0_0','540_0','0_960','540_960'][:len(stills)]
        graph.append(''.join(f'[t{i}]' for i in range(len(stills)))+
            f"xstack=inputs={len(stills)}:layout={'|'.join(layout)}:fill=black,pad=1080:1920:0:0")
        run('-filter_complex_threads','1',*args,'-filter_complex',';'.join(graph),
            '-frames:v','90',*ENCODE,str(out/'Collage.mp4'))


def depth_montage(out, cuts, title, surface=False):
    """Choose a person-containing shot from the rendered vertical montage."""
    source = out/'Montage.mp4'
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        samples = work/'samples'
        samples.mkdir()
        eligible = [c for c in cuts if c['frames'] >= 30]
        for i,c in enumerate(eligible):
            run('-ss',str((c['offset']+c['frames']//2)/30),'-i',str(source),
                '-frames:v','1','-vf','scale=270:480',str(samples/f'{i:03d}.png'))
        if not eligible:
            (out/'Depth.json').write_text(json.dumps({'status':'no eligible shots'}))
            return
        scores = json.loads(subprocess.check_output(['swift',
            str(Path(__file__).with_name('PersonScore.swift')),str(samples)],text=True))
        candidates = [(scores.get(f'{i:03d}.png',0),i) for i in range(len(eligible))]
        score,i = max(candidates)
        if score < 0.02 and not surface:
            (out/'Depth.json').write_text(json.dumps({'status':'no detected person'}))
            return
        c = eligible[i]
        # Avoid the transition edges; retain original timeline length.
        start = c['offset']+6
        count = min(90,c['frames']-12)
        layer = work/'portrait'
        layer.mkdir()
        portrait(source,layer,title,start/30,count/30,not surface,behind_only=True,auto_surface=surface)
        for name in ('Placement.json','Tracking.json'):
            if (layer/name).exists():
                (out/name).write_bytes((layer/name).read_bytes())
        total = cuts[-1]['offset']+cuts[-1]['frames']
        graph, parts = [], []
        if start:
            graph.append(f'[0:v]trim=end_frame={start},setpts=PTS-STARTPTS[a]')
            parts.append('[a]')
        graph.append(f'[1:v]fps=30,{FIT},trim=end_frame={count},setpts=PTS-STARTPTS[b]')
        parts.append('[b]')
        if start+count < total:
            graph.append(f'[0:v]trim=start_frame={start+count},setpts=PTS-STARTPTS[c]')
            parts.append('[c]')
        graph.append(''.join(parts)+f'concat=n={len(parts)}:v=1:a=0[v]')
        run('-i',str(source),'-i',str(layer/'Behind.mp4'),'-filter_complex_threads','1',
            '-filter_complex',';'.join(graph),'-map','[v]','-map','0:a:0?',
            '-c:a','copy',*ENCODE,str(out/'DepthMontage.mp4'))
        (out/'Depth.json').write_text(json.dumps(dict(status='rendered',title=title,
            start_frame=start,frames=count,person_fraction=score),indent=2))


def portrait(source, out, title, start, seconds, stationary=False, behind_only=False, quad=None, track=None, auto_surface=False, pick_surface=False, style="plain"):
    if style not in ('plain','graffiti','road','billboard'):
        raise ValueError('Unknown lettering style')
    if style in ('road','billboard') and any(not line.strip() for line in title.split('|')):
        raise ValueError('Give each title a value')
    if style=='billboard' and not (pick_surface or track or quad):
        raise ValueError('Choose a specific surface before covering existing lettering')
    if style=='road' and not (pick_surface or auto_surface or track or quad):
        quad = '0.32,0.49,0.68,0.49,0.97,0.94,0.03,0.94'
    if not 0 < seconds <= 15 or start < 0:
        raise ValueError('Choose up to 15 seconds')
    with tempfile.TemporaryDirectory() as tmp:
        frames, layers = Path(tmp)/'frames', Path(tmp)/'layers'
        frames.mkdir()
        run('-ss',str(start),'-i',str(source),'-t',str(seconds),'-vf',
            "fps=30,scale='min(1920,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
            str(frames/'%06d.png'))
        if auto_surface or pick_surface:
            from surfaces import detect
            recipe = detect(frames,out,pick_surface)
            if recipe:
                track = Path(tmp)/'auto.json'
                track.write_text(json.dumps(recipe))
            else:
                stationary = True
        mode = ['stationary'] if stationary else []
        if track is not None or quad is not None:
            from planes import expand
            if track is not None and quad is not None:
                raise ValueError('Choose either a fixed quad or a track')
            recipe = (json.loads(Path(track).read_text()) if track is not None else
                      dict(version=1,fps=30,keys=[dict(frame=0,quad=list(map(float,quad.split(','))))]))
            corners = expand(recipe,len(list(frames.glob('*.png'))))
            path = Path(tmp)/'corners.json'
            path.write_text(json.dumps(corners))
            (out/'Placement.json').write_text(json.dumps(recipe,indent=2))
            mode = ['track:'+str(path)]
        if style!='plain':
            mode = (mode or ['stationary']) + [style]
            (out/'Lettering.json').write_text(json.dumps(dict(style=style,title=title,start=start,seconds=seconds),indent=2))
        subprocess.run(['swift',str(Path(__file__).with_name('Portrait.swift')),str(frames),str(layers),title]+mode,check=True)
        for kind in (['Behind'] if behind_only else ['Subject','Behind','Vertical']):
            alpha = kind == 'Subject'
            codec = ['-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le'] if alpha else ENCODE
            name = kind+('.mov' if alpha else '.mp4')
            run('-framerate','30','-i',str(layers/(kind+'-%06d.png')),'-ss',str(start),'-i',str(source),
                '-map','0:v','-map','1:a:0?','-t',str(seconds),*codec,'-c:a','aac',str(out/name))


def clock(cs):
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'


def captions(source, out):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Pop,Arial,68,&H00FFFFFF,&H00FFFFFF,&H00131313,&H70000000,-1,0,0,0,100,100,0,0,1,5,3,2,85,100,360,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for block in re.split(r'\n\s*\n',source.read_text(encoding='utf-8-sig').strip()):
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        matches = re.findall(r'(\d+):(\d\d):(\d\d)[,.](\d{3})',lines[0] if lines else '')
        if len(matches) != 2:
            raise ValueError('Invalid subtitle times')
        start, end = [360000*int(h)+6000*int(m)+100*int(s)+int(ms)//10 for h,m,s,ms in matches]
        clean = re.sub(r'<[^>]*>|[{}\\]', '', ' '.join(lines[1:]))
        words = clean.split()
        if not words or end-start < len(words):
            raise ValueError('Empty or too short subtitle')
        for i in range(len(words)):
            a = start + i*(end-start)//len(words)
            b = start + (i+1)*(end-start)//len(words)
            first = i//5*5
            group = words[first:first+5]
            group[i-first] = r'{\c&H00E9FF&\fscx110\fscy110}'+words[i]+r'{\rPop}'
            events.append(f'Dialogue: 0,{clock(a)},{clock(b)},Pop,,0,0,0,,'
                          +r'{\fad(25,0)}'+' '.join(group))
    (out/'Pop.ass').write_text(header+'\n'.join(events)+'\n',encoding='utf-8')


def burn(video, dest):
    # A fixed relative subtitle path keeps user filenames out of filter syntax.
    subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(video.resolve(strict=True)),
                    '-vf','ass=Pop.ass','-map','0:v:0','-map','0:a:0?',*ENCODE,
                    '-c:a','aac','Captioned.mp4'],cwd=dest,check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode',required=True)
    for mode in ['montage','portrait','captions']:
        cmd = commands.add_parser(mode)
        cmd.add_argument('source',type=Path)
        cmd.add_argument('output',type=Path,help='new folder')
        if mode == 'montage':
            cmd.add_argument('--music',type=Path)
            cmd.add_argument('--tiles',action='store_true')
            cmd.add_argument('--depth-title',help='Automatically place a stationary title behind a detected person (Mac)')
        if mode == "captions":
            cmd.add_argument("--video",type=Path)
        if mode == 'portrait':
            cmd.add_argument('--style',choices=['plain','road','graffiti','billboard'],default='plain')
            cmd.add_argument('--title',default='ROAD TRIP')
            cmd.add_argument('--stationary',action='store_true',help='Keep the title fixed while people occlude it')
            placement = cmd.add_mutually_exclusive_group()
            placement.add_argument('--pick-surface',action='store_true',help='Review detected targets locally before rendering')
            placement.add_argument('--auto-surface',action='store_true',help='Follow a visible rectangular surface, with stationary fallback')
            placement.add_argument('--track',type=Path,help='Version 1 corner keyframe JSON')
            placement.add_argument('--quad',help='Normalized TL,TR,BR,BL x,y pairs in top-left coordinates')
            cmd.add_argument('--start',type=float,default=0)
            cmd.add_argument('--seconds',type=float,default=3)
    args = parser.parse_args()
    src = args.source.resolve(strict=True)
    dest = args.output.resolve()
    dest.mkdir()
    if args.mode == 'portrait':
        portrait(src,dest,args.title,args.start,args.seconds,args.stationary,quad=args.quad,track=args.track,auto_surface=args.auto_surface,pick_surface=args.pick_surface,style=args.style)
    elif args.mode == 'captions':
        captions(src,dest)
        if args.video:
            burn(args.video,dest)
    else:
        montage(src,dest,args.music,args.tiles,args.depth_title)


if __name__ == '__main__':
    main()
