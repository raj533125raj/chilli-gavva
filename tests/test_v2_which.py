"""Job V2, endless list: the pages "Which one do I need?" (comparisons and question tools)."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gumroad_autolist as auto
import selltest_site
import site_extras
import site_finish
import template_pages as tp
import template_plan as plan
import which_pages as wp
from test_t4_a_extras import BASE, Site

ITEMS = wp.load()


def shown(text, value):
    digits = len(text.rstrip('%').split('.')[1]) if '.' in text else 0
    return f'{value:.{digits}%}' if text.endswith('%') else f'{value:,.{digits}f}'


class Texts(unittest.TestCase):
    def test_every_number_is_counted_again(self):
        for i in ITEMS:
            if i['kind'] == 'compare':
                there = ' '.join(c for row in i['example'][3] for c in row) + ' ' + i['mistake'][1]
                for text, value in i['check']:
                    self.assertEqual(shown(text, value), text, i['slug'])
                    self.assertIn(text, there, i['slug'])
                self.assertEqual({len(r) for r in i['example'][3]}, {len(i['example'][2])}, i['slug'])
                self.assertTrue(len(i['rows']) >= 4 and all(len(p) == 3 for p in i['pick']), i['slug'])

    def test_every_way_ends_at_an_answer_and_every_answer_has_a_way(self):
        for i in ITEMS:
            if i['kind'] == 'ask':
                ways = wp.roads(i)
                self.assertEqual(set(ways), set(i['results']), i['slug'])
                self.assertFalse(set(i['tree']) & set(i['results']), i['slug'])
                self.assertLessEqual(max(len(w) for v in ways.values() for w in v), 3, i['slug'])

    def test_links_name_real_pages(self):
        root = Path(wp.__file__).resolve().parent
        import answer_pages
        known = {'which/' + i['slug'] for i in ITEMS} | {'templates/' + i['slug'] for i in tp.everything()} | {'spreadsheet-help/' + a['slug'] for a in answer_pages.load()} | {'calendar-2027'}
        known |= {'blog/' + p.stem for p in (root / 'site_articles').glob('*.md')} | {'tools/' + s for f in ('free_tools.py', 'free_tools_more.py') for s in re.findall(r'slug="([a-z0-9-]+)"', (root / f).read_text())}
        for i in ITEMS:
            for name in list(i.get('links', ())) + [n for r in i.get('results', {}).values() for n in r[2]]:
                self.assertIn(name, known, i['slug'])

    def test_no_money_signs_and_no_promise(self):
        for i in ITEMS:
            text = json.dumps({k: v for k, v in i.items() if k != 'check'}, ensure_ascii=False)
            selltest_site.public_check(text)
            self.assertNotRegex(text, r'(?i)[$€£₹]|guarantee|get rich|robot|gumroad')
            self.assertEqual(len(i['faq']), 3)
        self.assertEqual(len({i['slug'] for i in ITEMS}), len(ITEMS))


class Pages(Site):
    def test_pages_are_complete_and_work_without_a_script(self):
        plan.all_online(self.db)
        with patch.object(site_extras, 'PARTS', (('template_pages', 'templates'), ('answer_pages', 'spreadsheet-help'), ('which_pages', 'which'))):
            urls = self.build()
        self.assertEqual(auto.get(site_extras.LEFT_OUT_KEY, {}, self.db), {})
        self.assertEqual(sum('/which/' in u for u in urls), len(ITEMS) + 1)
        titles = set()
        for i in ITEMS:
            page = (self.site / 'which' / i['slug'] / 'index.html').read_text()
            with self.subTest(i['slug']):
                self.assertEqual(site_finish.detail_problems(page, self.site, BASE), [])
                self.assertEqual(site_finish.script_problem(page), '')
                titles.add(re.search(r'<title>(.*?)</title>', page)[1])
                self.assertLess(len(page.encode()), 60 * 1024)
                self.assertLessEqual(page.count('rel="noopener" href="https://example.gumroad.com'), 1)
                for link in re.findall(r'href="' + re.escape(BASE) + r'/((?:templates|spreadsheet-help|which)/[^"#?]*)"', page):
                    self.assertTrue((self.site / link / 'index.html').is_file(), link)
                if i['kind'] == 'ask':
                    ways = json.loads(re.search(r'id="ways">(.*?)</script>', page)[1])
                    self.assertEqual(ways['start'][0], i['tree']['start'][0])
                    for name in i['results']:
                        self.assertIn(f'<div id="a-{name}">', page)
                    self.assertIn('id="ask" hidden', page)
        self.assertEqual(len(titles), len(ITEMS))
        for shelf in ('templates', 'spreadsheet-help'):
            self.assertIn(f'href="{BASE}/which/"', (self.site / shelf / 'index.html').read_text())


if __name__ == '__main__':
    unittest.main()
