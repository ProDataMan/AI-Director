import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from reel import annotate


class Directions(unittest.TestCase):
    def test_phone_to_mac_reorder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"shots.json").write_text('[{"file":"001.mov"},{"file":"002.jpg"}]')
            cues = [{"shot":1,"suggestion":"Neon title"},{"shot":2,"suggestion":"Cut"},
                    {"shot":3,"suggestion":"Ignore"}, {"shot":1,"suggestion":"bad\x01"}]
            (root/"directions.json").write_text(json.dumps(cues))
            xml = ET.fromstring('<spine><asset-clip start="0s" offset="0s"/><asset-clip start="4s" offset="45/30s"/></spine>')
            annotate(xml, root,[{"file":"002.jpg"},{"file":"001.mov"}],root)
            self.assertIsNone(xml[0].find("marker"))
            self.assertEqual(xml[1].find("marker").get("start"),"4s")
            self.assertIn("0001.50s  Shot 02  Neon title",(root/"Directions.txt").read_text())
