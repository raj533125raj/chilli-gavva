"""V5-K-1: the phone pictures are drawn from the real answers, small, and show no account names or money."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import phone_pictures  # noqa: E402


class Pictures(unittest.TestCase):
    def test_the_folder_keeps_its_limits(self):
        files = list((ROOT / 'docs' / 'v5-pictures').glob('*'))
        self.assertTrue(8 <= len(files) <= 10)
        self.assertTrue(all(f.suffix == '.png' and f.stat().st_size < 400_000 for f in files))

    def test_words_in_a_picture(self):
        text = phone_pictures.clean('Next: ayyaka "✅ Ayyindi" nokkandi. https://github.com/someone/thing/settings/pages')
        self.assertIn('"Ayyindi"', text)
        self.assertNotIn('someone', text)

    def test_a_long_address_stays_inside(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(phone_pictures, 'OUT', Path(folder)):
            path = phone_pictures.screen('x.png', 'x', [('robot', 'https://example.com/' + 'a' * 90), ('keys', [['Start', 'x' * 80]])])
            with Image.open(path) as image:
                self.assertEqual(image.width, phone_pictures.WIDE)
                self.assertEqual(image.convert('RGB').getpixel((phone_pictures.WIDE - 5, 130)), ImageDraw.ImageColor.getrgb(phone_pictures.PAPER))


if __name__ == '__main__':
    unittest.main()
