import unittest
from planes import expand


class Placement(unittest.TestCase):
    def test_interpolation(self):
        a = [.1,.1,.6,.1,.6,.4,.1,.4]
        b = [.3,.2,.8,.2,.8,.5,.3,.5]
        def sample(keys):
            return expand(dict(version=1,fps=30,keys=[dict(frame=n,quad=q) for n,q in keys]),4)
        track = sample([(0,a),(2,b)])
        self.assertAlmostEqual(track[1][0],.2)
        self.assertEqual(track[2:], [b,b])
        for keys in [[(1,a)],[(0,a),(0,b)],[(0,a),(4,b)],[(0,a[:6])],
                     [(0,a),(2,a[4:]+a[:4])],[(0,[float('nan')]+a[1:])]]:
            with self.assertRaises(ValueError):
                sample(keys)
