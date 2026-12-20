import tempfile
import unittest
from pathlib import Path
from resolve_fixture import make_fixture


class ResolveFixture(unittest.TestCase):
    def test_two_cameras(self):
        with tempfile.TemporaryDirectory() as directory:
            output = make_fixture(Path(directory))
            self.assertTrue((output/"CHECK.txt").is_file())
            self.assertTrue((output/"Dissolves.fcpxml").is_file())
            self.assertTrue((output/"Cuts.csv").is_file())
