import tempfile
import unittest
import wave
from pathlib import Path
from audio_tools import analyze, onsets


class AudioTests(unittest.TestCase):
    def test_peaks(self):
        self.assertEqual(list(onsets([0]*16000)), [])
        self.assertEqual(list(onsets(([1500]*640+[0]*7360)*3)), [0, .5, 1])

    def test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/'test clip.wav'
            with wave.open(str(src), 'wb') as f:
                f.setparams((1, 2, 16000, 0, 'NONE', ''))
                f.writeframes(bytes(16000)+b'\x00\x20'*640)
            stub = root/'stub'
            stub.write_text('#!/bin/sh\nset -eu\ntest "$5" = -osrt && test -s "$4" && touch "$7.srt"\n')
            stub.chmod(0o700)
            dest = root/'results'
            analyze(src, dest, src, str(stub))
            self.assertEqual((dest/'Beats.csv').read_text(), 'seconds\n0.500\n')
            with self.assertRaises(FileExistsError):
                analyze(src, dest)
