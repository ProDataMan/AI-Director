"""Offline editing instructions. Return data only, never filter expressions."""
import json
import re


def attachment(folder):
    path = folder/'brief.json'
    text = ''
    if path.is_file() and not path.is_symlink() and path.stat().st_size<=65536:
        try:
            data = json.loads(path.read_text())
            if isinstance(data,dict) and isinstance(data.get('text'),str):
                text = data['text'][:500]
        except (ValueError,OSError):
            pass
    ref = folder/'reference.bin'
    return dict(brief=text,attached=ref.is_file() and not ref.is_symlink())


def parse(text):
    if not isinstance(text,str) or len(text)>500:
        raise ValueError('Use up to 500 characters')
    text = ' '.join(text.split())
    low = text.lower()
    def has(pattern):
        return bool(re.search(r'\b(?:'+pattern+r')\b',low))
    mode = 'depth' if has('behind (?:me|people|us|the person)') else (
        'surface' if has('billboard|perspective|road|wall|sign') else 'pop')
    title = re.search(r'(?:title|write|put|show|text)\s*[:=]?\s*["“]([^"”]{1,80})["”]',text,re.I)
    if not title:
        # Unquoted words after "put/write/show" are a title only when a placement
        # follows ("put SEATTLE behind me", "write HELLO on the wall"), so ordinary
        # sentences such as "show off the food" never become burned-in text.
        title = re.search(r'\b(?:put|write|show)\s+([\w -]{1,60}?)(?= behind | on )',text,re.I)
    if not title:
        title = re.search(r'\b(?:title|text)\s*[:=]?\s+([\w -]{1,60}?)(?= behind | on |[,.;]|$)',text,re.I)
    handle = re.search(r'(?<!\w)@[A-Za-z0-9_.]{1,30}',text)
    motion = 'normal' if has('normal speed|no slow motion') else (
        'slow' if has('slow[ -]?(?:mo|motion)') else 'fast' if has('time[ -]?lapse|speed up') else
        'ramp' if has('speed ramps?') else None)
    effect = next((v for p,v in [('hard cuts?|no transitions','cut'),(r'pixel\w*','pixel'),
        ('tiling|tiles?|grid','tiles'),('fades?|dissolves?','fade')] if has(p)),None)
    grade = 'cinematic' if has('luxury|cinematic|film') else 'vivid' if has('vivid|vibrant|energetic') else None
    return dict(version=1,title=title[1].strip() if title else '',mode=mode,
                ending=handle[0].rstrip('.') if handle else '',motion=motion,
                openingOnly=has('opening|intro|start|first|reveal'),effect=effect,grade=grade,
                sync=has('beat|beats|sync|synchronize|rhythm') and not has(
                    r"(?:no|not|don't|dont|without|never) (?:beat )?sync\w*|no beats?"),
                mute=has('mute|silent|no music'))


def apply(cuts,cues,plan,beats):
    cursor = 0
    for i,(cut,cue) in enumerate(zip(cuts,cues)):
        n = cut['sourceFrames']
        motion = plan['motion']
        if motion and not cue['still'] and (not plan['openingOnly'] or i==0):
            cut['motion'] = motion
            cut['frames'] = {'slow':2*n,'fast':(n+1)//2,'normal':n,'ramp':n}[motion]
        if beats and i<len(cuts)-1:
            target = cursor+cut['frames']
            close = [b for b in beats if abs(b-target)<=6 and (n+1)//2<=b-cursor<=2*n]
            if close:
                cut['frames'] = min(close,key=lambda b:abs(b-target))-cursor
        if plan['effect'] and cut['frames']>=9:
            cut['effect'] = plan['effect']
        cut['offset'] = cursor
        cursor += cut['frames']
