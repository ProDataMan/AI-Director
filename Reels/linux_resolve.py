"""Full-length SDR editing copies for Linux systems with limited camera codec support."""
import json
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from director import execute
from phone_export import probe


def convert(folder,base):
    folder = folder.resolve(strict=True)
    approved = execute(folder,base,'handoff',{})
    if not approved['available']:
        raise ValueError('Select a phone project containing shots.json')
    target = base/('Intermediate-'+uuid.uuid4().hex)
    shots = approved['shots']
    with tempfile.TemporaryDirectory(dir=base) as scratch:
        stage = Path(scratch)/'sources'
        stage.mkdir()
        for index,shot in enumerate(shots,1):
            src = folder/shot['file']
            ext = src.suffix.lower()
            if ext in ('.jpg','.jpeg','.png'):
                dest = stage/f'{index:03}{ext}'
                shutil.copyfile(src,dest)
            else:
                video,audio = probe(src)
                if video.get('color_transfer') in ('smpte2084','arib-std-b67'):
                    raise ValueError('Use a color-managed HDR workflow or supply SDR')
                dest = stage/f'{index:03}.mov'
                subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-map','0:v:0',
                    '-map','0:a?','-map_metadata','-1','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2',
                    '-c:v','dnxhd','-profile:v','dnxhr_sq','-pix_fmt','yuv422p','-threads','2',
                    '-c:a','pcm_s24le',str(dest)],check=True)
                result,sound = probe(dest)
                if audio!=sound or abs(float(result['duration'])-float(video['duration']))>.1:
                    raise ValueError('Check source timing and audio')
            shot['file'] = dest.name
        (stage/'shots.json').write_text(json.dumps(shots))
        notes = folder/'directions.json'
        if notes.is_file() and not notes.is_symlink() and notes.stat().st_size<=65536:
            shutil.copyfile(notes,stage/notes.name)
        stage.rename(target)
    return target
