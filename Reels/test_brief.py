import json
from pathlib import Path
import tempfile
import unittest

from brief import attachment, parse
from director import media
from style_recipe import render
from test_dashboard import fixture
from test_finish import frames


class CreativeBrief(unittest.TestCase):
    def test_rules(self):
        plan = parse('Luxury travel. Start with slow-motion, put SEATTLE behind me, sync to music and finish with @trip.')
        self.assertEqual((plan['mode'],plan['title'],plan['motion'],plan['ending']),
                         ('depth','SEATTLE','slow','@trip'))
        self.assertTrue(plan['openingOnly'] and plan['sync'])
        self.assertEqual(parse('write "Seattle road" on a billboard')['mode'],'surface')
        self.assertEqual(parse('Pixelate, speed up')['effect'],'pixel')
        with self.assertRaises(ValueError):
            parse('x'*501)

    def test_attachment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = fixture(root)
            ref = src/'reference.bin'
            ref.write_bytes((src/'001.mov').read_bytes())
            words = 'Vivid, slow motion intro, title Seattle, fade, end with @trip'
            (src/'brief.json').write_text(json.dumps(dict(text=words)))
            self.assertEqual(attachment(src),dict(attached=True,brief=words))
            self.assertEqual(list(media(src)),['001.mov'])
            out = root/'result'
            cuts = render(src,out,ref,instructions=words)
            self.assertEqual(cuts[0]['frames'],24)
            self.assertEqual(frames(out/'Social.mp4'),sum(c['frames'] for c in cuts))
            self.assertIn('@trip',(out/'Pop.ass').read_text())
            self.assertIn('Seattle',(out/'Opening.ass').read_text())
            self.assertTrue((out/'Recipe.json').is_file())
