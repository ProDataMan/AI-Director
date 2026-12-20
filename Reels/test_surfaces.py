import unittest
from surfaces import follow
from planes import expand


def sample(x=.1,light=85,confidence=.95):
    return dict(luma=[light]*256,candidates=[] if x is None else [
        dict(quad=[x,.1,x+.45,.12,x+.44,.36,x,.4],confidence=confidence)])


class SurfaceTests(unittest.TestCase):
    def test_motion_and_short_occlusion(self):
        samples = [sample(.1+i*.01) for i in range(12)]
        samples[4:6] = [sample(None),sample(None)]
        samples[7]['candidates'] += sample(.47)['candidates']
        frames = expand(follow(samples),12)
        for i,quad in enumerate(frames):
            self.assertAlmostEqual(quad[0],.1+i*.01)

    def test_reject_unreliable_geometry(self):
        for sequence in [[sample(None)], [sample(confidence=.2)], [sample(),sample(light=230)],
                         [sample()]+[sample(None)]*3+[sample()], [sample(),sample(.43)]]:
            with self.assertRaises(ValueError):
                follow(sequence)
