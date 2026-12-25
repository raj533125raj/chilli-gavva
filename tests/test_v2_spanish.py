"""Job V2, endless list: the Spanish editions give the same numbers as the English sheets, and their pages say that they are in Spanish."""
import datetime as dt
import io
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import es_pages
import free_sheets as fs
import free_sheets_calc as calc
import gumroad_autolist as auto
import site_extras
import site_finish
import template_plan as plan
from test_t4_a_extras import BASE, Site
from tests import zip_same

ITEMS = es_pages.load()
ASSETS = site_extras.ASSETS / 'es'


def counted(source):
    book = calc.Calc(source, dt.date(2027, 1, 20))
    return book, book.calculate()[1]


class Sheets(unittest.TestCase):
    def test_every_formula_gives_the_number_of_the_english_file(self):
        for i in ITEMS:
            english, spanish = fs.get(i['source']), es_pages.translate(i)
            raw = io.BytesIO()
            fs.write(spanish, raw)
            file = ASSETS / i['slug'] / (i['slug'] + '.xlsx')
            self.assertEqual(zip_same.differences(str(file), raw.getvalue()), [], 'run python3 tools/make_v2_assets.py spanish ' + i['slug'])
            one, wrong_one = counted(site_extras.ASSETS / 'templates' / i['source'] / (i['source'] + '.xlsx'))
            two, wrong_two = counted(file)
            self.assertEqual((wrong_one, wrong_two), ([], []), i['slug'])
            same = 0
            for (name, a), (nombre, b) in zip(fs.layouts(english), fs.layouts(spanish)):
                self.assertEqual(len(a.pending), len(b.pending))
                for x, y in zip(a.pending, b.pending):
                    first, second = (book.cell(tab, fs.col_name(p[0][1]) + str(p[0][0])) for book, tab, p in ((one, name, x), (two, nombre, y)))
                    self.assertEqual(second, es_pages._say(i['words'], first, False), (i['slug'], nombre, y[0]))
                    same += 1
            self.assertGreater(same, 10)

    def test_no_english_word_stays_in_the_file(self):
        for i in ITEMS:
            for name, tab in fs.layouts(es_pages.translate(i)):
                said = ' '.join(str(v) for v, _f, _s in tab.cells.values() if isinstance(v, str)).replace('@example.com', '')      # the address kept free for samples
                self.assertNotRegex(said, r'\b(the|and|with|from|total of|date|name|price|days|month|example)\b', i['slug'])

    def test_a_missing_word_stops_the_work(self):
        with self.assertRaises(es_pages.Missing):
            es_pages.translate(dict(ITEMS[0], words={}))


class Pages(Site):
    def test_pages_are_spanish_complete_and_paired(self):
        plan.all_online(self.db)
        with patch.object(site_extras, 'PARTS', (('template_pages', 'templates'), ('es_pages', 'es'))):
            urls = self.build()
        self.assertEqual(auto.get(site_extras.LEFT_OUT_KEY, {}, self.db), {})
        self.assertEqual(sum('/es/' in u for u in urls), len(ITEMS) + 1)
        titles = set()
        for i in ITEMS:
            path = self.site / 'es' / i['slug'] / 'index.html'
            page = path.read_text()
            with self.subTest(i['slug']):
                self.assertIn('<html lang="es">', page)
                self.assertIn('>Preguntas</h2>', page)
                self.assertNotRegex(page, r'>(Questions|What next\?|How to fill it in)</h2>')
                self.assertEqual(site_finish.detail_problems(page, self.site, BASE), [])
                titles.add(re.search(r'<title>(.*?)</title>', page)[1])
                self.assertLess(page.find(' download>'), page.find('class="shot"'))
                self.assertLessEqual(page.count('rel="noopener" href="https://example.gumroad.com'), 1)
                self.assertLess(len(page.encode()) + (path.parent / 'picture.jpg').stat().st_size, 200 * 1024)
                english = (self.site / 'templates' / i['source'] / 'index.html').read_text()
                for text in (page, english):
                    self.assertIn(f'hreflang="es" href="{BASE}/es/{i["slug"]}/"', text)
                    self.assertIn(f'hreflang="en" href="{BASE}/templates/{i["source"]}/"', text)
        self.assertEqual(len(titles), len(ITEMS))
        self.assertIn(f'href="{BASE}/es/"', (self.site / 'templates' / 'index.html').read_text())      # the big shelf leads to it
        self.assertIn('en inglés', (self.site / 'es' / 'index.html').read_text())


if __name__ == '__main__':
    unittest.main()
