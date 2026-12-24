"""V4-B, V4-C: the Indian workbooks. No clock, no network; the browser is not needed."""
import datetime as dt
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

DAY = dt.date(2026, 12, 24)


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class IndiaKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import india_books
        import india_kit
        cls.kit, cls.books, cls.temp = india_kit, {}, tempfile.TemporaryDirectory()
        for spec in india_books.all_books()[:16]:
            book = india_kit.Book(spec, DAY)
            india_kit.build(book, cls.temp.name, book.key, guide=False, csv_copies=False)
            cls.books[book.key] = book

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def path(self, key):
        return Path(self.temp.name) / f'{key}.xlsx'

    def test_every_word_is_in_both_files_and_keeps_its_numbers(self):
        used = {w for book in self.books.values() for w in book.order}
        for code in ('hi', 'te'):
            words = self.kit.words(code)
            self.assertGreaterEqual(len(words), 400)
            self.assertEqual([w for w in used if not words.get(w)], [])
            for english, other in words.items():
                if english in ('Inter 1', 'Inter 2'):                 # said as a word in both languages (eleventh, twelfth; first, second year)
                    continue
                self.assertEqual(sorted(re.findall(r'\d+', english)), sorted(re.findall(r'\d+', other)), english)
                self.assertEqual(english.rstrip()[-1] == '?', other[-1] == '?', english)

    def test_menu_words_stay_different_in_every_language(self):
        """Two menu words with one translation would be counted together."""
        for book in self.books.values():
            for name, options in book.lists.items():
                for code, _ in self.kit.LANGUAGES:
                    shown = [self.kit.translate(w, code) or w for w in options]
                    self.assertEqual(len(set(shown)), len(shown), (book.key, name, code))

    def test_every_book_is_deep(self):
        from sheet_check import check_workbook
        from sheet_compatibility import check
        for key, book in self.books.items():
            with zipfile.ZipFile(self.path(key)) as archive:
                tabs = re.findall(r'<sheet name="([^"]+)"', archive.read('xl/workbook.xml').decode())
            self.assertGreaterEqual(len(tabs), 8, key)
            self.assertTrue({'Start Here', 'Dashboard', 'Settings', 'Example', 'Instructions', 'Words'} <= set(tabs), key)
            self.assertTrue(any(t.kind == 'log' and t.rows >= 300 for t in book.tabs), key)
            self.assertEqual(check(self.path(key)), [], key)
            if key in ('kirana', 'staff', 'milk'):
                self.assertEqual(check_workbook(self.path(key))['score'], 100, key)

    def test_old_rows_count_after_the_language_changed(self):
        book = self.books['parlour']
        english = self.kit.open_filled(self.path('parlour'), book, 'en')
        before = english.value('Dashboard', 'C6')
        english.type('Settings', 'B3', 'తెలుగు')              # the rows below still hold English menu words
        english.type('Dashboard', 'B3', 'డిసెంబర్')
        english.refresh()
        self.assertEqual(english.value('Dashboard', 'C6'), before)
        self.assertGreater(before, 0)

    def test_year_from_april_or_january(self):
        import sheet_picture
        opened = sheet_picture.Workbook(self.path('kirana'), DAY)
        opened.refresh()
        first = opened.book.epoch + dt.timedelta(days=opened.value('Settings', 'B15'))
        self.assertEqual((first.day, first.month, first.year), (1, 4, 2026))
        self.assertEqual(opened.value('Dashboard', 'B3'), 'December')
        opened.type('Settings', 'B5', 'January')
        opened.refresh()
        first = opened.book.epoch + dt.timedelta(days=opened.value('Settings', 'B15'))
        self.assertEqual((first.day, first.month, first.year), (1, 1, 2026))

    def test_rupees_dates_phones_and_paper(self):
        with zipfile.ZipFile(self.path('kirana')) as archive:
            styles, sheet = archive.read('xl/styles.xml').decode(), archive.read('xl/worksheets/sheet3.xml').decode()
        self.assertIn('dd-mm-yyyy', styles)
        self.assertIn('##\\,##\\,##0', styles)
        self.assertIn('paperSize="9"', sheet)
        import india_draw
        self.assertEqual([india_draw.indian(n) for n in (999, 1000, 1234567, 123456789, -250000)], ['999', '1,000', '12,34,567', '12,34,56,789', '-2,50,000'])

    def test_red_months_start_with_the_joining_date(self):
        book = self.books['tuition']
        opened = self.kit.open_filled(self.path('tuition'), book)
        self.assertEqual(opened.value('Fees By Month', 'B3'), '')      # joined in July, so June is empty and not red
        self.assertEqual(opened.value('Fees By Month', 'M3'), '')      # a month still to come
        self.assertGreater(opened.value('Fees By Month', 'C3'), 0)

    def test_headings_fit_in_two_lines(self):
        from money_sheets import _col
        for book in self.books.values():
            for tab in book.tabs:
                if tab.kind in ('log', 'list'):
                    for column in tab.columns:
                        width = self.kit._column_width(book, tab, column)
                        for code, _ in self.kit.LANGUAGES:
                            self.assertLessEqual(self.kit.lines_needed(self.kit.translate(column.name, code) or column.name, width), 2, (book.key, column.name, _col(0)))

    def test_a_slip_refuses_a_word_that_would_print_zero(self):
        with self.assertRaises(ValueError):
            self.kit.slip('Slip', '', 'Orders.Order No', 'Order', [('Phone', 'phone', 'Phone')])

    def test_same_day_same_bytes(self):
        with tempfile.TemporaryDirectory() as other:
            self.kit.build(self.kit.Book(self.books['taxi'].spec, DAY), other, 'taxi', guide=False, csv_copies=False)
            self.assertEqual((Path(other) / 'taxi.xlsx').read_bytes(), self.path('taxi').read_bytes())


if __name__ == '__main__':
    unittest.main()
