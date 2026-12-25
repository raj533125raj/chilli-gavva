"""Job V2, path B: the free sheets. Results are checked a second way (plain Python), empty and full pages show no error."""
import copy
import datetime as dt
import io
import re
import unittest
import zipfile
from pathlib import Path

import free_sheets as fs
import free_sheets_calc as calc
from tests import zip_same

ASSETS = Path(__file__).resolve().parents[1] / 'site_assets' / 'templates'
DAY = dt.date(2027, 1, 20)


def serial(value):
    if isinstance(value, dt.date):
        return (value - dt.date(1899, 12, 30)).days
    return '' if value is None else value


def differences(sheet, book):
    """Every promised result of the example that is not what plain Python says."""
    tab, out = fs.Layout(sheet, True), []
    filled = [b['name'] for b in sheet['blocks'] if b['type'] == 'table' and len(b['sample']) > 1 and not b['right']]
    rows, fields = fs.sample_rows(sheet, filled[0]) if filled else [], fs.sample_fields(sheet)
    for label, fn in sheet['want'].items():
        wanted = fn(rows, fields)
        if label.startswith('col:'):
            letter, spot = tab._column(label[4:], None)
            pairs = [(f'{letter}{spot["top"] + i}', w) for i, w in enumerate(wanted)]
        else:
            pairs = [(tab.names[label].replace('$', ''), wanted)]
        for ref, w in pairs:
            got, w = book.cell('Example', ref), serial(w)
            same = abs(got - w) < 0.006 if isinstance(got, (int, float)) and isinstance(w, (int, float)) and not isinstance(got, bool) else (got or '') == (w or '')
            if not same:
                out.append(f"{sheet['slug']} {label} {ref}: sheet {got!r}, python {w!r}")
    return out


def full_copy(sheet):
    """The same sheet with every line of every table filled."""
    big = copy.deepcopy({k: v for k, v in sheet.items() if k not in ('want', 'page')})
    for block in big['blocks']:
        if block['type'] == 'table' and block['sample']:
            block['sample'] = [block['sample'][i % len(block['sample'])] for i in range(block['rows'])]
    return big


class Sheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = fs.load()

    def test_sixty_different_sheets_with_whole_texts(self):
        self.assertGreaterEqual(len(self.sheets), 60)
        for key in ('slug', 'title', 'phrase'):
            values = [s[key].lower() for s in self.sheets]
            self.assertEqual(len(values), len(set(values)), key)
        for s in self.sheets:
            with self.subTest(s['slug']):
                page = s['page']
                self.assertEqual([len(page[k]) for k in ('fill', 'how', 'mistakes', 'faq')], [3, 2, 3, 3])
                self.assertTrue(s['want'], 'no result is checked')
                self.assertLessEqual(len(s['tab']), 31)
                self.assertRegex(s['slug'], r'^[a-z0-9-]{4,40}$')
                words = ' '.join([page['line'], page['intro'], page['how'][0], *page['fill'], *page['mistakes'], *(x for q in page['faq'] for x in q)])
                self.assertNotRegex(words, r'[$€₹£]\s?\d|\b(guarantee|best ever|AI)\b')
                self.assertTrue(fs.shown_formula(s, page['how'][1])[1].startswith('='))

    def test_files_are_fresh_and_right(self):
        wrong = []
        for s in self.sheets:
            raw = io.BytesIO()
            fs.write(s, raw)
            target = ASSETS / s['slug'] / (s['slug'] + '.xlsx')
            self.assertEqual(zip_same.differences(str(target), raw.getvalue()), [], f"run tools/make_v2_assets.py sheets {s['slug']}")
            self.assertLess(target.stat().st_size, 60_000)
            book = calc.Calc(io.BytesIO(raw.getvalue()), DAY)
            _results, problems = book.calculate()
            self.assertEqual(problems, [], s['slug'])
            wrong += differences(s, book)
            with zipfile.ZipFile(raw) as z:
                sheet = z.read('xl/worksheets/sheet1.xml').decode()
                self.assertIn('fitToPage="1"', sheet)
                self.assertNotIn('vbaProject', ' '.join(z.namelist()))
                self.assertNotIn('http', re.sub(r'xmlns(:\w+)?="[^"]+"', '', sheet))
        self.assertEqual(wrong, [])

    def test_a_full_page_shows_no_error(self):
        for s in self.sheets:
            raw = io.BytesIO()
            fs.write(full_copy(s), raw)             # raises when a formula gives an error
            self.assertGreater(len(raw.getvalue()), 3000, s['slug'])

    def test_pictures_are_there_and_small(self):
        for s in self.sheets:
            picture = ASSETS / s['slug'] / 'picture.jpg'
            self.assertTrue(4000 < picture.stat().st_size < 100 * 1024, s['slug'])


if __name__ == '__main__':
    unittest.main()
