"""V4-Z-1: shop pictures of an Indian workbook show its own invented rows. No clock, no network, no browser."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class IndiaShots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import india_books
        import india_kit
        cls.temp = tempfile.TemporaryDirectory()
        india_kit.build(india_books.book('kirana', dt.date(2026, 12, 24)), cls.temp.name, 'shop', guide=False, csv_copies=False)
        cls.path = Path(cls.temp.name) / 'shop.xlsx'

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_every_workbook_is_known_by_its_tabs(self):
        import india_books
        import india_shots
        for spec in india_books.all_books():
            tabs = [t.name for t in spec['tabs']] + ['Start Here', 'Dashboard', 'Settings', 'Example', 'Instructions', 'Words']
            self.assertEqual(india_shots.book_of(tabs, 2026).key, spec['key'])
        self.assertIsNone(india_shots.book_of(['Dashboard', 'Settings', 'Bills'], 2026))

    def test_example_rows_are_rice_not_candles(self):
        import india_shots
        import sheet_check
        file = sheet_check.Book(self.path)
        rows = india_shots.example(file)
        self.assertEqual(rows['Stock', 'A2'], 'Sona Masoori rice')
        file.reset(rows)
        self.assertGreater(file.cell('Dashboard', 'A6'), 0)
        self.assertEqual([file.cell('Dashboard', c) for c in ('E10', 'E11')], [0, 0])

    def test_three_upright_pages(self):
        import india_shots
        pages = india_shots.pages(self.temp.name, {'xlsx': ['shop.xlsx']})
        self.assertEqual([p['title'] for p in pages], ['Dashboard tab', 'Day Book tab', 'Udhaar tab'])
        for page in pages:
            shot = page['picture'](550)
            self.assertLess(shot.width, shot.height)
        self.assertEqual(india_shots.pages(self.temp.name, {'xlsx': []}), [])


if __name__ == '__main__':
    unittest.main()
