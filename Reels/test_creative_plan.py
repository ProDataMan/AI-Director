import unittest
from creative_plan import decisions


class Direction(unittest.TestCase):
    def test_interpretations(self):
        cues = [dict(motion=m,brightness=b,still=i==0,title='upper')
                for i,(m,b) in enumerate([(0,80),(30,160),(5,160),(60,180)])]
        shots = [dict(seconds=s) for s in [2,2,8,.3]]
        plans = {look:decisions(shots,cues,look) for look in ['food','cinematic','adventure']}
        self.assertEqual(plans['food'][0]['effect'],'tiles')
        self.assertEqual(plans['adventure'][1]['effect'],'pixel')
        self.assertEqual(plans['cinematic'][2]['effect'],'fade')
        self.assertEqual([p['suggestedSpeed'] for p in plans['food']],
                         ['normal','slow motion','time-lapse','normal'])
        self.assertTrue(all(plan[-1]['effect']=='cut' for plan in plans.values()))
        self.assertEqual([s['seconds'] for s in shots],[2,2,8,.3])
