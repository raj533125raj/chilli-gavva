"""V4-E: the free files for India and their pages. No clock, no network, no browser."""
import json
import re
import unittest
import zipfile

import india_packs
import india_pages as pages
import site_extras
from tests.test_t4_a_extras import BASE, Site
from tests import zip_same

STORE = site_extras.ASSETS / 'india'


class FreeFiles(unittest.TestCase):
    def test_small_workbooks_and_three_calendars(self):
        known = pages.facts()
        self.assertEqual(set(known) - {'calendar', 'exam'}, set(pages.PAGES))
        self.assertEqual(len(known['calendar']['files']), 3)
        for row in known.values():
            for name in row['files']:
                self.assertLess((STORE / name).stat().st_size, 900_000 if name.startswith('free-exam') else 300_000, name)

    def test_free_workbooks_say_so_and_have_three_languages(self):
        for key in pages.PAGES:
            with zipfile.ZipFile(STORE / pages.facts()[key]['files'][0]) as book:
                text = ''.join(book.read(n).decode('utf-8') for n in book.namelist() if n.endswith('.xml'))
            for piece in ('Free edition: 30 rows', 'मुफ़्त फ़ाइल', 'ఉచిత ఫైల్'):
                self.assertIn(piece, text, key)

    def test_free_workbooks_are_drawn_from_the_words_of_today(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest('needs Pillow')
        import tempfile
        from pathlib import Path

        import india_free
        import india_kit
        with tempfile.TemporaryDirectory() as temp:
            for key in india_free.BOOKS:
                name = india_free.name_of(key)
                india_kit.build(india_free.book(key), temp, name[:-5], guide=False, csv_copies=False)
                self.assertEqual(zip_same.differences(str(Path(temp) / name), str(STORE / name)), [], f'run python india_free.py {key}')


class Pages(Site):
    def test_every_page_has_a_free_file_three_languages_and_help(self):
        urls = [u for u in self.build() if '/india/' in u]
        self.assertEqual(len(urls), 18)
        for url in urls[1:]:
            text = (self.site / url[len(BASE) + 1:] / 'index.html').read_text(encoding='utf-8')
            links = re.findall(r'href="([^"]+)" download', text)
            self.assertTrue(links, url)
            for link in links:
                self.assertTrue((self.site / link[len(BASE) + 1:]).is_file(), link)
            self.assertIn('lang="te"', text)
            self.assertIn('lang="hi"', text)
            self.assertNotIn('The full workbook</h2>', text)              # nothing in the shop yet: no button that leads nowhere
            self.assertNotRegex(text, r'₹|Rs\.? ?\d')
        for slug, title, desc, *_ in list(pages.PAGES.values()) + [pages.CALENDAR, pages.EXAM]:
            self.assertLessEqual(len(title), 60)
            self.assertLessEqual(len(desc), 155)

    def test_the_shop_button_comes_only_with_the_right_product(self):
        row = india_packs.PACKS['kirana']
        model = {'title': f'{row[1]} {row[2]} Tracker', 'url': 'u'}
        self.assertIs(pages.product_of([{'title': 'Shop Stock Tracker'}, model], 'kirana'), model)
        self.assertIsNone(pages.product_of([{'title': 'Shop Stock Tracker'}], 'kirana'))
        self.assertIsNone(pages.product_of([model], 'tailor'))


if __name__ == '__main__':
    unittest.main()
