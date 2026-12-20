import json
import tempfile
import unittest
from pathlib import Path
from test_dashboard import fixture
from test_finish import frames
from reel import run
from style_recipe import extract, render, schedule, validate


class Styles(unittest.TestCase):
    def test_plan(self):
        shots = [dict(seconds=1)]*2
        cues = [dict(still=False,motion=v,title='upper') for v in [2,22]]
        cuts = schedule(shots,cues,None,[27])
        self.assertEqual([(c['motion'],c['frames']) for c in cuts],[('ramp',27),('slow',60)])
        with self.assertRaises(ValueError):
            validate(dict(version=1,fps=30,segments=[dict(frames=-1,motion='invalid',effect='cut')]))

    def test_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = fixture(root)
            original = {p.name:p.read_bytes() for p in src.iterdir()}
            ref = root/'screen.mp4'
            run('-f','lavfi','-i','color=white:s=180x320:d=0.6:r=30','-f','lavfi','-i',
                'color=blue:s=180x320:d=0.5:r=30','-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0',str(ref))
            self.assertEqual(len(extract(ref)['segments']),2)
            out=root/'new'
            cuts = render(src,out,ref,title='Seattle')
            self.assertEqual(frames(out/'Social.mp4'),sum(c['frames'] for c in cuts))
            recipe = out/'Recipe.json'
            self.assertNotIn('screen',recipe.read_text())
            self.assertEqual(render(src,root/'repeat',recipe),cuts)
            self.assertEqual(original,{p.name:p.read_bytes() for p in src.iterdir()})
            cut = render(src,root/'auto',music=src/'001.mov')
            self.assertEqual(frames(root/'auto'/'Social.mp4'),sum(c['frames'] for c in cut))
