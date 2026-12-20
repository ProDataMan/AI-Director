import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction
from resolve_edit import subtitles
from phone_export import prepare, probe
from reel import run, build


class Return(unittest.TestCase):
    def test_launchers(self):
        import subprocess
        for name in ["Resolve.command","Return.command"]:
            subprocess.run(["bash","-n",name],check=True)

    def test_edit_and_return(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root/'My trip.mov'
            run('-f','lavfi','-i','testsrc2=s=180x320:r=30:d=3','-f','lavfi','-i','sine=duration=3',
                '-c:v','libx264','-c:a','aac',str(video))
            photo = root/'travel.jpg'
            run('-i',str(video),'-frames:v','1',str(photo))
            before = video.read_bytes()
            shots = [dict(file=video.name,start=start,seconds=.5) for start in [1,0,2.5,1]]
            shots.append(dict(file=photo.name,seconds=.5))
            out = root/'edit'
            build(root,out,shots)
            clean = ET.parse(out/'Sources.fcpxml')
            self.assertEqual(clean.findall('.//media-rep')[-1].get('src'),photo.as_uri())
            self.assertEqual(len(clean.findall('.//transition')),0)
            mix = ET.parse(out/'Dissolves.fcpxml')
            self.assertEqual([Fraction(n.get('offset')[:-1]) for n in mix.findall('.//transition')],
                             [Fraction(8,10),Fraction(18,10)])
            self.assertEqual(len(mix.findall('.//asset-clip')),5)
            table = out/'Cuts.csv'
            with table.open() as f:
                rows = list(csv.reader(f))
            self.assertIn('Incoming',rows[2][-2])
            self.assertIn('Outgoing',rows[4][-2])
            rows[2][-1] = 'Seattle, WA'
            with table.open('w',newline='') as f:
                csv.writer(f).writerows(rows)
            subtitles(table,out/'test.srt')
            self.assertIn('00:00:00,500 --> 00:00:01,000\nSeattle, WA',(out/'test.srt').read_text())
            self.assertEqual(json.loads((out/'shots.json').read_text()),shots)
            prepare(video,root/'phone.mp4')
            v, sound = probe(root/'phone.mp4')
            self.assertTrue(sound)
            self.assertEqual((v['codec_name'],v['nb_frames']),('h264','90'))
            self.assertEqual(video.read_bytes(),before)
            with self.assertRaises(ValueError):
                prepare(photo,root/'invalid.mp4')

    def test_silent_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = root/'master.mov'
            run('-f','lavfi','-i','testsrc2=s=320x180:r=30:d=1','-c:v','prores_ks',
                '-threads','1','-pix_fmt','yuv422p10le',str(movie))
            prepare(movie,root/'phone.mp4')
            v,sound = probe(root/'phone.mp4')
            self.assertFalse(sound)
            self.assertEqual(v['pix_fmt'],'yuv420p')

    def test_title_alpha(self):
        import subprocess
        from resolve_edit import title_layer
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            srt = root/'my titles.srt'
            srt.write_text('1\n00:00:00,200 --> 00:00:00,600\nRoad Trip\n')
            title_layer(srt,root/'output')
            movie = root/'output'/'Titles.mov'
            video, audio = probe(movie)
            self.assertFalse(audio)
            self.assertTrue(video['pix_fmt'].startswith('yuva'))
            for frame,visible in [(0,False),(9,True)]:
                mask = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(movie),
                    '-vf',f"select='eq(n,{frame})',alphaextract",'-frames:v','1',
                    '-pix_fmt','gray','-f','rawvideo','-'])
                self.assertEqual(len(mask),1080*1920)
                self.assertLess(min(mask),8)
                self.assertEqual(max(mask)>200,visible)
