"""Resolve import variants and cut notes. Keep the existing clean timeline intact."""
import copy
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def seconds(element, name):
    return Fraction(element.get(name)[:-1])


def time(value):
    return f'{value.numerator}/{value.denominator}s'


def save(root, path):
    header = b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
    path.write_bytes(header+ET.tostring(root, encoding='utf-8'))


def prepare(root, sources, output):
    tree = copy.deepcopy(root)
    tree.find('.//project').set('name',output.name+' · Sources')
    resources = tree.find('resources')
    spine = tree.find('.//spine')
    clips = list(spine.findall('asset-clip'))
    assets = {a.get('id'):a for a in resources.findall('asset')}
    rows = []
    for i,(clip,(path,start,effect,count)) in enumerate(zip(clips,sources),1):
        asset = assets[clip.get('ref')]
        length = seconds(clip,'duration')
        at = seconds(clip,'offset')
        still = path.suffix.lower() in ('.jpg','.jpeg','.png')
        if still:
            info = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
                '-show_entries','stream=width,height','-of','json',str(path)]))['streams'][0]
            fmt = 'photo'+str(i)
            ET.SubElement(resources,'format',id=fmt,width=str(info['width']),height=str(info['height']))
            asset.attrib.update(name=path.name,format=fmt,duration='0s')
            asset.find('media-rep').set('src',path.as_uri())
            # Keep markers after adjustments in the asset-clip content model.
            clip.insert(0,ET.Element('adjust-conform',type='fill'))
            head = tail = None
        else:
            head = seconds(clip,'start')
            speed = {'slow':Fraction(1,2),'fast':Fraction(4)}.get(effect,1)
            tail = max(Fraction(0),seconds(asset,'duration')-head-length*speed)
        rows.append(dict(shot=i, file=path.name, at=at, duration=length, head=head,
                         tail=tail, effect=effect, transition='First shot'))
    save(tree,output/'Sources.fcpxml')
    tree.find('.//project').set('name',output.name+' · Dissolves')
    half = Fraction(6,30)
    transitions = 0
    for i in range(1,len(rows)):
        a,b = rows[i-1:i+1]
        if a['effect']!='cut' or b['effect']!='cut':
            reason = 'Preserve existing effect'
        elif min(a['duration'],b['duration']) < 2*half:
            reason = 'Shot shorter than 12 frames'
        elif a['tail'] is not None and a['tail'] < half:
            reason = 'Outgoing tail under 6 frames'
        elif b['head'] is not None and b['head'] < half:
            reason = 'Incoming lead under 6 frames'
        else:
            if not transitions:
                ET.SubElement(resources,'effect',id='dissolve',name='Cross Dissolve',
                    uid='.../Transitions.localized/Dissolves.localized/Cross Dissolve.localized/Cross Dissolve.motr')
            node = ET.Element('transition',name='Cross Dissolve',offset=time(b['at']-half),duration=time(2*half))
            ET.SubElement(node,'filter-video',ref='dissolve',name='Cross Dissolve')
            spine.insert(i+transitions,node)
            transitions += 1
            reason = '12-frame centered dissolve'
        b['transition'] = reason
    if transitions:
        save(tree,output/'Dissolves.fcpxml')
    with (output/'Cuts.csv').open('w',newline='',encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Shot','Source','Timeline seconds','Duration seconds','Lead seconds','Tail seconds',
                         'Preview effect','Transition into shot','Caption'])
        for row in rows:
            name = row['file']
            if name.lstrip().startswith(('=','+','-','@')) or name.startswith(('\t','\r','\n')):
                name = "'"+name
            writer.writerow([row['shot'],name,*['Still' if row[k] is None else f"{float(row[k]):.6f}"
                for k in ('at','duration','head','tail')],row['effect'],row['transition'],''])
    (output/'Resolve.txt').write_text(
        'Set up a 1080 by 1920, 30 fps timeline. Import one FCPXML variant into Resolve.\n'
        'Sources links full videos and still images. Reel uses rendered stills with full video sources.\n'
        'Preview uses baked effects and silent video. Do not move the media folders.\n'
        f'{transitions} centered dissolves planned. See Cuts.csv for timing and fallback cuts.\n'
        + ('Try Dissolves.fcpxml separately. Check both sides for unwanted frames.\n' if transitions else '')
        + 'If transitions are ignored, use the report to apply a 12-frame cross dissolve manually.\n'
        'Review camera audio and any private footage. Export one Rec.709 MP4 with H.264 and AAC.\n'
        'Run Return.command and choose the completed file to send a copy to iPhone.\n',encoding='utf-8')


def stamp(value):
    ms = round(value*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def subtitles(path, dest):
    # Use timeline boundaries from the XML, not spreadsheet-rounded times.
    clips = ET.parse(path.with_name('Sources.fcpxml')).findall('.//spine/asset-clip')
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows)!=len(clips):
        raise ValueError('Keep all Cuts.csv rows')
    entries = []
    for index,(row,clip) in enumerate(zip(rows,clips),1):
        if row.get('Shot')!=str(index):
            raise ValueError('Keep the original shot order')
        text = ' '.join((row.get('Caption') or '').split())
        if text:
            start = seconds(clip,'offset')
            end = start+seconds(clip,'duration')
            entries.append(f'{len(entries)+1}\n{stamp(start)} --> {stamp(end)}\n{text}\n')
    if not entries:
        raise ValueError('Add text in the Caption column and save Cuts.csv as UTF-8')
    with dest.open('x',encoding='utf-8') as stream:
        stream.write('\n'.join(entries)+'\n')


def title_layer(srt, dest):
    """Bake estimated word highlights on transparent frames for a separate video track."""
    import re
    from finish import captions
    ends = re.findall(r'-->\s*(\d+):(\d\d):(\d\d)[,.](\d{3})',srt.read_text(encoding='utf-8-sig'))
    duration = max((3600*int(h)+60*int(m)+int(s)+int(ms)/1000 for h,m,s,ms in ends),default=0)
    if not 0 < duration <= 300:
        raise ValueError('Choose a timeline-relative SRT ending within five minutes')
    dest.mkdir()
    captions(srt,dest)
    subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-filter_threads','2',
        '-f','lavfi','-i','color=black@0:s=1080x1920:r=30,format=rgba',
        '-vf','ass=Pop.ass:alpha=1','-t',str(duration),'-an','-c:v','prores_ks',
        '-profile:v','4','-pix_fmt','yuva444p10le','-threads','3','Titles.mov'],cwd=dest,check=True)


if __name__ == '__main__':
    import sys
    from uuid import uuid4
    if sys.argv[1]=='layer':
        output = Path.home()/'Movies'/'AI Director'/('Title-'+uuid4().hex)
        output.parent.mkdir(parents=True,exist_ok=True)
        title_layer(Path(sys.argv[2]),output)
        print(output)
    elif sys.argv[1]=='captions':
        path = Path(sys.argv[2])
        subtitles(path,path.with_name('Titles-'+uuid4().hex[:8]+'.srt'))
        print(path.parent)
    else:
        from director import execute
        folder = Path(sys.argv[2]).resolve(strict=True)
        out = Path.home()/'Movies'/'AI Director'
        plan = execute(folder,out,'handoff',{})
        if not plan['available']:
            raise ValueError('Choose the received folder containing shots.json')
        print(out/execute(folder,out,'render',plan)['id'])
