"""A cover in a middle green or grey still gives pins that can be read: the accent colour becomes a little deeper."""
import colorsys
import unittest
from unittest import mock

import pin_ready


class PinColours(unittest.TestCase):
    def test_every_cover_colour_gives_readable_words(self):
        try:
            import mockups_v2 as mv
        except ImportError:
            self.skipTest('Pillow required')
        for hue in range(0, 360, 20):
            for light in (.25, .42, .5, .6, .75, .9):
                accent = tuple(int(255 * c) for c in colorsys.hls_to_rgb(hue / 360, light, .35))
                with mock.patch.object(mv, 'theme_from_cover', return_value=mv.theme_from_accent(accent)):
                    theme = pin_ready._theme('nowhere')
                self.assertGreaterEqual(pin_ready.contrast((255, 255, 255), theme['accent']), pin_ready.MIN_CONTRAST, accent)
                self.assertGreaterEqual(pin_ready.contrast(theme['accent'], theme['bg']), pin_ready.MIN_CONTRAST, accent)
                self.assertEqual(mv.contrast_text(theme['accent']), (255, 255, 255))


if __name__ == '__main__':
    unittest.main()
