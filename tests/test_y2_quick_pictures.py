"""Y2 endless list: a picture saved in a test run has the same pixels and nearly the same size as the real one."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import run_tests_chunked, test_lanes, test_net

ROOT = Path(__file__).resolve().parents[1]
DRAW = '''
import io, json, hashlib
from PIL import Image, ImageDraw, PngImagePlugin
asked = []
real = PngImagePlugin.ImageFile._save
PngImagePlugin.ImageFile._save = lambda im, fp, tile, *a: (asked.append(im.encoderconfig[0]), real(im, fp, tile, *a))
picture = Image.new("RGB", (600, 400), "white")
pen = ImageDraw.Draw(picture)
for n in range(60):
    pen.ellipse((n * 9, n * 5, n * 9 + 80, n * 5 + 60), fill=(n * 4, 200 - n, 90), outline="black")
data = io.BytesIO()
picture.save(data, "PNG", optimize=True, dpi=(300, 300))
again = Image.open(io.BytesIO(data.getvalue()))
again.load()
print(json.dumps([bool(asked[0]), len(data.getvalue()), hashlib.sha256(again.tobytes()).hexdigest(), [round(x) for x in again.info["dpi"]]]))
'''


class QuickPictures(unittest.TestCase):
    def drawn(self, more):
        with tempfile.TemporaryDirectory() as folder:
            env = test_net.install({**os.environ, 'PYTHONPATH': ''}, folder, more)
            return json.loads(subprocess.run([sys.executable, '-c', DRAW], env=env, capture_output=True, text=True, check=True).stdout)

    def test_same_pixels_and_nearly_the_same_size_without_the_slow_search(self):
        real, quick = self.drawn(''), self.drawn(test_net.QUICK)
        self.assertEqual((real[0], quick[0]), (True, False))
        self.assertEqual(real[2:], quick[2:])
        self.assertLess(quick[1], real[1] * 1.25)

    def test_a_push_saves_quickly_and_the_night_saves_the_real_way(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(test_net, 'install', side_effect=lambda env, _f, more: more):
            env = {'CHILLI_TEST_CACHE': 'x'}
            self.assertIn(test_net.QUICK, run_tests_chunked._watched(env, folder, str(ROOT), False))
            night = run_tests_chunked._watched(env, folder, str(ROOT), True)
            self.assertNotIn('_Y2Quick', night)
            self.assertIn(test_lanes.RECORDER, night)


if __name__ == '__main__':
    unittest.main()
