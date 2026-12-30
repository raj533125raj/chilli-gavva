"""Y2: the remembered line widths of the Pins are the measured ones, for each font and size on its own."""
import unittest

import pin_ready


class Widths(unittest.TestCase):
    def test_every_font_and_size_keeps_its_own_width(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest('Pillow is needed')
        pin_ready._line_w.cache_clear()
        for _ in range(2):
            for weight in ('regular', 'bold'):
                for size in (20, 21, 60):
                    font = pin_ready.font(weight, size)
                    left, _, right, _ = font.getbbox('Calm weekly planner')
                    self.assertEqual(pin_ready._line_w('Calm weekly planner', font), int(right - left))
        self.assertEqual(pin_ready._line_w.cache_info().misses, 6)


if __name__ == '__main__':
    unittest.main()
