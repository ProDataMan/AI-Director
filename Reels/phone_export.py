"""Stage a single completed export. Never alter a Resolve master."""
from fractions import Fraction
import json
import subprocess
import sys
from pathlib import Path


def probe(path):
    data = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
        '-show_format','-of','json',str(path)]))
    video = next((s for s in data['streams'] if s['codec_type']=='video'
                  and not s.get('disposition',{}).get('attached_pic')),None)
    if not video or float(data['format'].get('duration',0)) <= 0:
        raise ValueError('Select a finished video with a duration')
    return video, any(s['codec_type']=='audio' for s in data['streams'])


def prepare(source, dest):
    source = source.resolve(strict=True)
    if source.suffix.lower() not in ('.mov','.mp4','.m4v') or not source.is_file():
        raise ValueError('Select a local MOV, MP4 or M4V')
    video, audio = probe(source)
    if video.get('color_transfer') in ('smpte2084','arib-std-b67'):
        raise ValueError('Export a Rec.709 SDR copy from Resolve for phone delivery')
    print('Preparing one phone copy with first audio track.' if audio else 'Preparing video. This export has no audio.')
    # Preserve already compatible delivery video without another lossy pass.
    rate = video.get('avg_frame_rate','0/0')
    copy = (video.get('codec_name')=='h264' and video.get('pix_fmt')=='yuv420p'
            and 0 < video.get('level',0) <= 52 and max(video['width'],video['height'])<=1920
            and rate!='0/0' and 0 < Fraction(rate)<=60 and not video.get('side_data_list'))
    codec = ['-c:v','copy'] if copy else [
        '-vf',"scale='min(1920,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,setsar=1",
        '-fpsmax','60','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p']
    subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-i',str(source),
        '-map',f"0:{video['index']}",'-map','0:a:0?','-map_metadata','-1','-map_chapters','-1',
        *codec,'-c:a','aac','-ac','2','-ar','48000','-b:a','192k','-movflags','+faststart',str(dest)],check=True)
    check, sound = probe(dest)
    if sound != audio or check['codec_name'] != 'h264' or dest.stat().st_size > 4*1024**3:
        raise ValueError('Check export audio and keep the phone copy within 4 GiB')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]),Path(sys.argv[2]))
