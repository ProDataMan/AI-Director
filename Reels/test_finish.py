import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from finish import burn, plan, montage, captions, run


def frames(path):
    return int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=nb_frames','-of','csv=p=0',str(path)]))


class FinishTests(unittest.TestCase):
    def test_handles(self):
        shots = [dict(file='x',seconds=1,start=s) for s in (0,1,0,0)]
        cuts = plan(shots,[28,61],[30,72,30,30])
        self.assertEqual([c['frames'] for c in cuts],[28,30,30,30])
        self.assertEqual([c['lead'] for c in cuts],[0,6,0,0])
        self.assertEqual([c['tail'] for c in cuts],[0,6,0,0])
        self.assertEqual(shots[0]['seconds'],1)

    def test_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/'video.mov'
            run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=2','-c:v','libx264',str(src))
            before = src.read_bytes()
            out = root/'out'
            out.mkdir()
            shots = [dict(file=src.name,seconds=.5,start=s) for s in (1.5,0,0,1,1)]
            (root/'shots.json').write_text(json.dumps(shots))
            montage(root,out)
            self.assertEqual(frames(out/'Montage.mp4'),75)
            self.assertEqual(before,src.read_bytes())

    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root/'out'
            out.mkdir()
            shots = []
            for color in ['red','blue']:
                run('-f','lavfi','-i','color='+color+':s=180x320','-frames:v','1',
                    '-threads','1',str(root/(color+'.jpg')))
                shots.append(dict(file=color+'.jpg',seconds=.5))
            run('-f','lavfi','-i','sine=duration=1',str(root/'audio.wav'))
            planfile = root/'shots.json'
            planfile.write_text(json.dumps(shots))
            montage(root,out,root/'audio.wav',True)
            self.assertEqual(frames(out/'Montage.mp4'),30)
            self.assertEqual(frames(out/'Collage.mp4'),90)
            self.assertEqual(json.loads(planfile.read_text()),shots)
            srt = root/'speech.srt'
            srt.write_text('1\n00:00:00,000 --> 00:00:01,000\nHello world\n')
            captions(srt,out)
            ass = (out/'Pop.ass').read_text()
            self.assertEqual(ass.count('Dialogue:'),2)
            self.assertIn('0:00:00.50,0:00:01.00',ass)
            burn(out/'Montage.mp4',out)
            self.assertEqual(frames(out/'Captioned.mp4'),30)

    def test_portrait_container_roundtrip(self):
        # CI runs actual Vision separately on macOS. Here stand in for only the PNG generation.
        from unittest.mock import patch
        from finish import portrait
        import shutil
        real = subprocess.run

        def render(args, **kwargs):
            if args[0] != 'swift':
                return real(args, **kwargs)
            dest = Path(args[3])
            dest.mkdir()
            for path in Path(args[2]).glob('*.png'):
                for name in ['Subject','Behind','Vertical']:
                    shutil.copyfile(path,dest/(name+'-'+path.name))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'source.mov'
            run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=1',
                '-f','lavfi','-i','sine=duration=1','-c:v','libx264','-c:a','aac',str(source))
            with patch('subprocess.run',side_effect=render):
                portrait(source,root,'Travel',.2,.5)
            for name in ['Subject.mov','Behind.mp4','Vertical.mp4']:
                self.assertEqual(frames(root/name),15)
                streams = subprocess.check_output(['ffprobe','-v','error','-show_streams',
                    '-of','json',str(root/name)])
                self.assertEqual(json.loads(streams)['streams'][1]['codec_type'],'audio')
                if name == 'Subject.mov':
                    self.assertTrue(json.loads(streams)['streams'][0]['pix_fmt'].startswith('yuva'))

class Lettering(unittest.TestCase):
    def test_requires_target_for_cover(self):
        from finish import portrait
        with self.assertRaisesRegex(ValueError,'specific surface'):
            portrait(None,None,'HELLO',0,1,auto_surface=True,style='billboard')
        with self.assertRaisesRegex(ValueError,'each title'):
            portrait(None,None,'ONE||TWO',0,1,style='road')
