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

    def test_ordinary_sentences_are_not_titles(self):
        # Regression: unquoted words after "show" used to become burned-in titles.
        for text in ('Show off the food, fade between shots', 'Luxury travel. Show the city at night',
                     'show me some speed ramps', 'Put more energy into it'):
            self.assertEqual(parse(text)['title'], '', text)
        self.assertEqual(parse('show me some speed ramps')['motion'], 'ramp')
        self.assertEqual(parse('write Good Morning on the wall')['title'], 'Good Morning')
        self.assertEqual(parse('title Seattle, fade')['title'], 'Seattle')
        self.assertEqual(parse('Text: Day one')['title'], 'Day one')
        self.assertEqual(parse('Show "Pike Place" in the opening')['title'], 'Pike Place')

    def test_negated_sync(self):
        # Regression: "do not sync" used to enable beat sync.
        for text in ('Do not sync, keep it silent', "don't sync to the beat", 'cut without syncing',
                     'no beat sync', 'no sync'):
            self.assertFalse(parse(text)['sync'], text)
        self.assertTrue(parse('sync to the beat')['sync'])
        self.assertTrue(parse('cut on beats')['sync'])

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
