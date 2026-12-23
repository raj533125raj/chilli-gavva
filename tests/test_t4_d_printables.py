"""T4-D: twelve free one-page PDFs in A4 and US Letter, each on a page with a picture, real help and one fitting pack."""
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch

import free_printables as fp
import site_extras
from tests.test_t4_a_extras import BASE, MODELS, Site


class Files(unittest.TestCase):
    def test_every_file_is_one_small_page_in_the_right_size(self):
        self.assertEqual(len(fp.PRINTABLES), 12)
        self.assertEqual({p for p, _n, _d in fp.FILES}, {p['slug'] for p in fp.PRINTABLES})
        for page, name, _draw in fp.FILES:
            for size, box in (('A4', (595, 842)), ('Letter', (612, 792))):
                path = site_extras.ASSETS / 'printables' / f'{name}-{size}.pdf'
                self.assertLess(path.stat().st_size, 60 * 1024, path)
                if shutil.which('pdfinfo'):
                    info = subprocess.run(['pdfinfo', str(path)], capture_output=True, text=True, timeout=30).stdout
                    self.assertRegex(info, r'Pages:\s+1\n')
                    found = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)', info)
                    self.assertEqual((round(float(found.group(1))), round(float(found.group(2)))), box)

    @unittest.skipUnless(shutil.which('pdftotext'), 'Poppler is needed to read the PDFs')
    def test_words_in_the_pdf_are_readable_and_private_free(self):
        import selltest_site
        for _page, name, _draw in fp.FILES:
            text = subprocess.run(['pdftotext', str(site_extras.ASSETS / 'printables' / f'{name}-A4.pdf'), '-'],
                                  capture_output=True, text=True, timeout=30).stdout
            self.assertIn('Free page from Chilli Gavva', text)
            self.assertGreater(len(text.split()), 12, name)
            selltest_site.public_check(text)

    def test_drawing_code_still_works_for_both_sizes(self):
        for _page, _name, draw in fp.FILES:
            for size in fp.SIZES:
                self.assertIsNotNone(draw(size))


class Pages(Site):
    def test_page_has_picture_downloads_help_and_one_pack(self):
        self.build()
        for item in fp.PRINTABLES:
            text = (self.site / 'printables' / item['slug'] / 'index.html').read_text()
            pdfs = re.findall(r'href="([^"]+\.pdf)" download', text)
            self.assertEqual(len(pdfs), 2 * len(fp.files_of(item['slug'])))
            for link in pdfs:
                self.assertTrue((self.site / link[len(BASE) + 1:]).is_file(), link)
            main = re.sub(r'<style.*?</style>', ' ', text[text.index('<main>'):text.index('</main>')], flags=re.S)
            self.assertGreaterEqual(len(re.sub(r'<[^>]+>', ' ', main).split()), 150, item['slug'])
            self.assertIn('How to print it', main)
            packs = set(re.findall(r'href="(https://example\.gumroad\.com/l/[^"]+)"', main))
            self.assertLessEqual(len(packs), 1)
            if item['topic']:
                self.assertIn('utm_medium=printable&amp;utm_campaign=' + item['slug'], packs.pop())
            self.assertLessEqual(len(item['title']), 60)
            self.assertLessEqual(len(item['desc']), 155)
        hub = (self.site / 'printables' / 'index.html').read_text()
        self.assertEqual(sum(f'{BASE}/printables/{p["slug"]}/"' in hub for p in fp.PRINTABLES), 12)

    def test_missing_pdf_leaves_only_that_page_out(self):
        real = site_extras.copy_asset
        with patch.object(site_extras, 'copy_asset', lambda ctx, name, target: '' if 'bill-list-A4' in name else real(ctx, name, target)):
            urls = self.build()
        self.assertNotIn(f'{BASE}/printables/bill-list/', urls)
        self.assertIn(f'{BASE}/printables/habit-grid/', urls)
        self.assertNotIn('bill-list/', (self.site / 'printables' / 'index.html').read_text())


if __name__ == '__main__':
    unittest.main()
