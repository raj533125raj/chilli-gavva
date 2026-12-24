"""U3-A-2 / A-3: at least 60 small calendar PDFs, right paper, right dates, and 13 useful pages on the site."""
import calendar
from concurrent.futures import ThreadPoolExecutor
import re
import shutil
import subprocess
import unittest

import calendar_pages as cp
import holidays_2027 as hol
import site_extras
from tests.test_t4_a_extras import BASE, Site

FOLDER = site_extras.ASSETS / cp.ROOT
PAPER = {'A4': (595, 842), 'Letter': (612, 792)}


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=30).stdout


class Files(unittest.TestCase):
    def test_all_files_are_there_and_small(self):
        made = cp.files()
        self.assertGreaterEqual(len(made), 60)
        self.assertEqual({p.stem for p in FOLDER.glob('*.pdf')}, set(made))
        self.assertLess(max(p.stat().st_size for p in FOLDER.glob('*.pdf')), 60 * 1024)

    @unittest.skipUnless(shutil.which('pdfinfo') and shutil.which('pdftotext'), 'Poppler is needed')
    def test_pages_paper_and_words(self):
        import selltest_site

        def one(item):
            name, (pages, _draw) = item
            info, text = run('pdfinfo', str(FOLDER / (name + '.pdf'))), run('pdftotext', '-layout', str(FOLDER / (name + '.pdf')), '-')
            return name, pages, info, text
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(one, cp.files().items()))
        for name, pages, info, text in rows:
            self.assertRegex(info, rf'Pages:\s+{pages}\n', name)
            found = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)', info)
            self.assertEqual(tuple(sorted((round(float(found[1])), round(float(found[2]))))), PAPER[name.rsplit('-', 1)[1]], name)
            self.assertIn('Free page from Chilli Gavva', text)
            selltest_site.public_check(text)
            if '-holidays-' in name:   # every official holiday stands on the page
                flat = ' '.join(text.split())
                for h in hol.holidays(name.split('-')[2]):
                    for word in h.name.replace('(', ' ').replace(')', ' ').split():
                        self.assertIn(word, flat, name)
            month = next((n for n, s in enumerate(cp.SLUGS, 1) if name.startswith(s)), 0)
            if month:                  # every day once, in the right column order
                numbers = [int(n) for n in re.findall(r'\b\d{1,2}\b', text.split('2027', 1)[1])]
                self.assertEqual(numbers, list(range(1, calendar.monthrange(2027, month)[1] + 1)), name)

    def test_numbers_can_be_read_from_one_metre(self):
        self.assertGreaterEqual(cp.WALL_PT * cp.CAP_MM, 4)
        for draw in (cp.draw_year('A4', 0), cp.draw_month('A4', 5, 0)):
            sizes = [float(m[1]) for op in draw.pages[0] for m in [re.search(r'/F2 ([\d.]+) Tf .*\(\d{1,2}\) Tj', op)] if m]
            self.assertGreaterEqual(len(sizes), 31)
            self.assertGreaterEqual(min(sizes) * cp.CAP_MM, 4)

    def test_no_holiday_name_leaves_its_box(self):
        for code in hol.COUNTRIES:
            first = cp.STARTS[cp.COUNTRY_STYLE[code][0]]
            for month in range(1, 13):
                pdf = cp.draw_month('Letter', month, first, False, code)
                col = (pdf.w - 2 * cp.M) / 7
                for op in pdf.pages[0]:
                    m = re.search(r'BT /F2 ([\d.]+) Tf ([\d.]+) ([\d.]+) Td \((.*)\) Tj', op)
                    if m and float(m[1]) <= 10.5 and float(m[3]) < pdf.h - 110:
                        x = (float(m[2]) - cp.M) % col
                        self.assertLessEqual(x + cp.pd.text_width(m[4].replace('\\', ''), float(m[1]), True), col, (code, month, m[4]))
                        self.assertGreaterEqual(float(m[1]), 7, (code, month, m[4]))


class Pages(Site):
    def test_thirteen_pages_with_downloads_own_words_and_one_pack(self):
        urls = self.build()
        own = [f'{BASE}/calendar-2027/'] + [f'{BASE}/calendar-2027/{s}/' for s in cp.SLUGS]
        for url in own:
            self.assertIn(url, urls)
        linked, titles = set(), set()
        for url in own:
            text = (self.site / url[len(BASE) + 1:] / 'index.html').read_text()
            main = text[text.index('<main>'):text.index('</main>')]
            pdfs = re.findall(r'href="([^"]+\.pdf)" download', text)
            for link in pdfs:
                self.assertTrue((self.site / link[len(BASE) + 1:]).is_file(), link)
            linked |= {p.rsplit('/', 1)[1][:-4] for p in pdfs}
            self.assertLess(main.index('download>'), main.index('<h2>') if '<h2>' in main else 10 ** 9, 'buttons come first')
            self.assertEqual(len(set(re.findall(r'href="(https://example\.gumroad\.com/l/[^"]+)"', main))), 1)
            titles.add(re.search(r'<title>(.*?)</title>', text)[1])
        self.assertEqual(linked, set(cp.files()), 'every PDF is linked somewhere')
        self.assertEqual(len(titles), 13)

    def test_every_month_has_its_own_120_to_200_words(self):
        seen = set()
        for month in range(1, 13):
            self.assertTrue(120 <= cp.own_words(month) <= 200, (month, cp.own_words(month)))
            sentences = set(re.split(r'(?<=[.?!])\s+', ' '.join(cp.TEXT[month][:2]) + ' ' + ' '.join(cp.TEXT[month][2])))
            self.assertFalse(sentences & seen)
            seen |= sentences

    def test_missing_file_leaves_only_that_month_out(self):
        from unittest.mock import patch
        real = site_extras.copy_asset
        with patch.object(site_extras, 'copy_asset', lambda ctx, name, target: '' if 'march-2027-notes-monday-A4' in name else real(ctx, name, target)):
            urls = self.build()
        self.assertNotIn(f'{BASE}/calendar-2027/march/', urls)
        self.assertIn(f'{BASE}/calendar-2027/april/', urls)
        self.assertIn(f'{BASE}/calendar-2027/', urls)


if __name__ == '__main__':
    unittest.main()
