"""V4-B-2: a workbook shows the same numbers in every language, and no heading stays English. No clock, no network."""
import datetime as dt
import re
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

DAY = dt.date(2026, 12, 24)
FREE = re.compile(r'WhatsApp|Google Sheets|UPI|SNF|PG|Review > Unprotect Sheet|Settings|Dashboard|Example')


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class IndiaLanguages(unittest.TestCase):
    def test_three_languages_same_numbers_and_no_english_left(self):
        import india_books
        import india_kit
        self.kit = india_kit
        for key in ('tuition', 'staff', 'wedding', 'taxi'):
            book, first = india_kit.Book(india_books.spec_of(key), DAY), None
            temp = tempfile.TemporaryDirectory()
            self.addCleanup(temp.cleanup)
            india_kit.build(book, temp.name, key, guide=False, csv_copies=False)
            typed = {str(v) for t in book.tabs if t.kind in ('log', 'list') for row in self.kit.samples(book, t) for v in row.values() if isinstance(v, str)} | {book.spec.get('shop')}
            for code in ('en', 'hi', 'te'):
                opened = self.kit.open_filled(Path(temp.name) / f'{key}.xlsx', book, code)
                values, problems = opened.book.calculate()
                self.assertEqual(problems, [], (key, code))
                numbers = {ref: round(v, 6) for ref, v in values.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
                first = first or numbers
                self.assertEqual(numbers, first, (key, code))
                if code != 'en':
                    left = []
                    for (sheet, ref), value in values.items():
                        if isinstance(value, str) and value not in typed:
                            for name in sorted((t.name for t in book.tabs), key=len, reverse=True):
                                value = value.replace(name, '')
                            if re.search('[A-Za-z]{3}', FREE.sub('', value)):
                                left.append((sheet, ref, value))
                    self.assertEqual(left, [], (key, code))


if __name__ == '__main__':
    unittest.main()
