"""Offline onset markers and optional whisper.cpp subtitles."""
import argparse
import array
import statistics
import subprocess
import tempfile
import wave
from pathlib import Path


def onsets(samples):
    # 20 ms windows at 16 kHz. Compare attacks with the preceding 200 ms.
    energy = [sum(x*x for x in samples[i:i+320])/320
              for i in range(0, len(samples), 320)]
    floor = max(100**2, max(energy, default=0)*0.01)
    last = -10
    for i, level in enumerate(energy):
        baseline = statistics.mean(energy[max(0, i-10):i] or [0])
        if i-last >= 10 and level > max(floor, 3*baseline):
            yield i/50
            last = i


def analyze(source, output, model=None, executable='whisper-cli'):
    source = Path(source).resolve(strict=True)
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp)/'audio.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(source),
                        '-map', '0:a:0', '-ac', '1', '-ar', '16000',
                        '-c:a', 'pcm_s16le', str(wav)], check=True)
        with wave.open(str(wav)) as stream:
            data = array.array('h', stream.readframes(stream.getnframes()))
        marks = ''.join(f'{second:.3f}\n' for second in onsets(data))
        (output/'Beats.csv').write_text('seconds\n'+marks)
        if model:
            subprocess.run([executable, '-m', str(Path(model).resolve(strict=True)),
                            '-f', str(wav), '-osrt', '-of', str(output/'Captions')], check=True)
            if not (output/'Captions.srt').is_file():
                raise RuntimeError('Missing subtitles')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output', help='New output folder')
    parser.add_argument('--model', help='Local whisper.cpp model')
    args = parser.parse_args()
    analyze(args.source, args.output, args.model)
