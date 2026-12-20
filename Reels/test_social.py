import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from director import execute
from reel import run
from social import options, export, LOOKS


class Social(unittest.TestCase):
    def test_settings(self):
        for look in LOOKS:
            self.assertEqual(options(dict(look=look))['look'],look)
        for bad in [None,dict(look=[]),dict(date='today'),dict(location='{bad}'),
                    dict(audio=True,motion='slow'),dict(hook=1),dict(unknown=True)]:
            with self.assertRaises(ValueError):
                options(bad)

    def test_deliveries(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            run('-f','lavfi','-i','color=black:s=180x320','-frames:v','1',str(folder/'a.jpg'))
            movie = folder/'b.mov'
            run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=2','-f','lavfi','-i','sine=duration=2',
                '-c:v','libx264','-c:a','aac',str(movie))
            before = movie.read_bytes()
            shots = [dict(file='a.jpg',seconds=.4),dict(file='b.mov',start=.5,seconds=.6)]
            result = execute(folder,folder,'render',dict(shots=shots,social=dict(look='adventure',
                format='story',hook=True,audio=True,date='2026-12-19',location='Seattle')))
            out = folder/result['id']
            self.assertEqual(result['coverShot'],2)
            self.assertEqual(json.loads((out/'shots.json').read_text()),shots)
            self.assertEqual(movie.read_bytes(),before)
            self.assertTrue((out/'Cover.jpg').is_file())
            def verify(dest,n):
                streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                    '-of','json',str(dest/'Social.mp4')]))['streams']
                v = streams[0]
                self.assertEqual((v['width'],v['height'],int(v['nb_frames'])),(1080,1920,n))
                self.assertEqual(v['codec_name'],'h264')
                return streams
            streams = verify(out,45)
            # Exclude lower-third text. A textured cover should visibly zoom in the hook.
            raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(out/'Social.mp4'),
                '-vf',"select='eq(n,0)+eq(n,14)',crop=900:900:90:180,scale=90:90",
                '-vsync','0','-pix_fmt','gray','-f','rawvideo','-'])
            self.assertEqual(len(raw),16200)
            self.assertGreater(sum(abs(a-b) for a,b in zip(raw[:8100],raw[8100:])),8100)
            self.assertEqual(streams[1]['codec_name'],'aac')
            self.assertAlmostEqual(float(streams[1]['duration']),1.5,delta=.05)
            for mode,count in [('slow',48),('ramp',30)]:
                dest = folder/mode
                dest.mkdir()
                for p in out.glob('shot-*.mp4'):
                    (dest/p.name).write_bytes(p.read_bytes())
                export(folder,dest,shots,options(dict(motion=mode)))
                self.assertEqual(len(verify(dest,count)),1)
