"""Job V2, path E: 80 answers, every formula reaches the result that was worked out by hand, and every page is complete."""
import datetime as dt
import html
import io
import re
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import answer_pages as ap
import free_sheets
import free_sheets_calc as calc
import gumroad_autolist as auto
import site_extras
import site_finish
import template_plan as plan
from test_t4_a_extras import BASE, Site
from tests import zip_same

ROWS = ap.load()
FILES = Path(ap.__file__).resolve().parent / 'site_assets' / ap.MAIN / 'files'


class Formulas(unittest.TestCase):
    def test_every_formula_gives_the_result_on_the_page(self):
        wrong = [p for a in ROWS for p in ap.problems(a)]
        self.assertEqual(wrong, [])
        count = sum(bool(f) for a in ROWS for t in ap.cells(a).values() for _v, f, _k, _e in t.values())
        self.assertGreaterEqual(count, 300)

    def test_a_wrong_result_is_noticed(self):
        a = dict(ap.get('running-total'))
        a['rows'] = [r[:-1] + ((r[-1] + 1),) for r in a['rows']]
        self.assertEqual(len(ap.problems(a)), 4)

    def test_what_we_offer_to_copy_stands_in_the_table(self):
        for a in ROWS:
            for ref, formula in ap.formulas(a):
                self.assertTrue(formula and formula.startswith('='), (a['slug'], ref))
                self.assertNotRegex(formula, r'\$\d')

    def test_texts(self):
        self.assertGreaterEqual(len(ROWS), 80)
        self.assertEqual(len({a['slug'] for a in ROWS}), len(ROWS))
        self.assertEqual({a['topic'] for a in ROWS}, {t[0] for t in ap.TOPICS})
        self.assertFalse({a['slug'] for a in ROWS} & {t[0] for t in ap.TOPICS})
        sheets = {s['slug'] for s in free_sheets.load()}
        for a in ROWS:
            with self.subTest(a['slug']):
                self.assertLessEqual(len(a['first']), 155)
                self.assertEqual(len(a['steps']), 3)
                self.assertTrue(all(a['error']) and len(a['differ']) > 20)
                self.assertTrue(not a['sheet'] or a['sheet'] in sheets)

    def test_sample_files_are_fresh_and_hold_the_same_cells(self):
        ns = calc.sc.NS
        for a in ROWS:
            with self.subTest(a['slug']):
                raw = io.BytesIO()
                ap.write_sample(a, raw)
                self.assertEqual(zip_same.differences(str(FILES / (a['slug'] + '.xlsx')), raw.getvalue()), [], 'run tools/make_v2_assets.py answers')
                with zipfile.ZipFile(raw) as z:
                    parts = {n: ET.fromstring(z.read(n)) for n in z.namelist()}
                # Excel is strict about the order of the parts of a tab
                order = 'sheetPr sheetViews sheetFormatPr cols sheetData sheetProtection autoFilter mergeCells conditionalFormatting dataValidations printOptions pageMargins pageSetup headerFooter drawing'.split()
                tags = [e.tag.split('}')[1] for e in parts['xl/worksheets/sheet1.xml']]
                self.assertEqual(tags, sorted(tags, key=order.index))
                names = [n.get('name') for n in parts['xl/workbook.xml'].iter(ns + 'definedName')]
                self.assertEqual(len(names), len(set(names)) + (len(parts['xl/workbook.xml'].findall(ns + 'sheets/' + ns + 'sheet')) - 1))
                styles = len(parts['xl/styles.xml'].find(ns + 'cellXfs'))
                self.assertEqual(int(parts['xl/styles.xml'].find(ns + 'cellXfs').get('count')), styles)
                self.assertTrue(all(int(c.get('s', 0)) < styles for c in parts['xl/worksheets/sheet1.xml'].iter(ns + 'c')))

    def test_charts_and_ticks_are_written_the_way_excel_wants(self):
        seen = 0
        for path in list(FILES.glob('*.xlsx')) + list((FILES.parents[1] / 'templates').glob('*/*.xlsx')):
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    if name.startswith('xl/charts/chart'):
                        for area in ET.fromstring(z.read(name)).iter('{http://schemas.openxmlformats.org/drawingml/2006/chart}f'):
                            seen += 1
                            self.assertRegex(area.text, r"^('[^'!]+'|\w+)!\$[A-Z]+\$\d+:\$[A-Z]+\$\d+$", path.name)
        self.assertGreater(seen, 5)
        raw = io.BytesIO()
        ap.write_sample(dict(ap.get('drop-down-list'), cols=(('Done', 't'),), rows=[(True,), (False,)], menus=(), right=None), raw)
        with zipfile.ZipFile(raw) as z:
            self.assertEqual(z.read('xl/worksheets/sheet1.xml').decode().count(' t="b"><v>'), 2)

    def test_settings_in_the_sample_files(self):
        def raw(slug, name='xl/worksheets/sheet1.xml'):
            with zipfile.ZipFile(FILES / (slug + '.xlsx')) as z:
                return z.read(name).decode()
        self.assertIn('Print_Titles', raw('repeat-header-row', 'xl/workbook.xml'))
        self.assertIn('gridLines="1"', raw('print-gridlines'))
        self.assertIn('state="frozen"', raw('freeze-rows'))
        self.assertIn('<autoFilter', raw('filter-blanks'))
        self.assertIn('<sheetProtection', raw('lock-cells'))
        self.assertIn('locked="0"', raw('lock-cells', 'xl/styles.xml'))
        self.assertIn('INDIRECT(A2)', raw('dependent-drop-down'))
        self.assertIn('pieChart', raw('pie-chart', 'xl/charts/chart1.xml'))
        self.assertIn('_xlfn.XLOOKUP(', raw('xlookup-or-vlookup'))


class Pages(Site):
    def test_every_page_is_complete(self):
        plan.all_online(self.db)
        with patch.object(site_extras, 'PARTS', (('answer_pages', ap.MAIN),)):
            urls = self.build()
        self.assertEqual(auto.get(site_extras.LEFT_OUT_KEY, {}, self.db), {})
        self.assertEqual(len(urls), len(ROWS) + 9)
        titles = set()
        for a in ROWS:
            page = (self.site / ap.MAIN / a['slug'] / 'index.html').read_text()
            with self.subTest(a['slug']):
                self.assertEqual(site_finish.detail_problems(page, self.site, BASE), [])
                titles.add(re.search(r'<title>(.*?)</title>', page)[1])
                main = page[page.find('<main'):]
                lead = html.unescape(main[main.find('class="lead">') + 13:main.find('</p>', main.find('class="lead">'))])
                self.assertEqual(lead, a['first'] + ' ' + a['second'])
                self.assertEqual(main.count(' download>'), 1)
                self.assertLessEqual(main.count('rel="noopener" href="https://example.gumroad.com'), 1)
                self.assertLess(len(page), 60_000)
                words = len(re.sub(r'<[^>]+>', ' ', main[:main.find('More short answers')]).split())
                self.assertGreater(words, 170)
        self.assertEqual(len(titles), len(ROWS))
        for topic in ap.TOPICS:
            page = (self.site / ap.MAIN / topic[0] / 'index.html').read_text()
            self.assertEqual(site_finish.detail_problems(page, self.site, BASE), [])
            page = page[page.find('Choose your question'):page.find('Other topics')]
            for a in ROWS:
                self.assertEqual(f'/{ap.MAIN}/{a["slug"]}/"' in page, a['topic'] == topic[0], (a['slug'], topic[0]))


if __name__ == '__main__':
    unittest.main()
