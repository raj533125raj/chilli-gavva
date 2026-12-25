"""Job V2, path D: 20 letters and forms, each as a Word file and two PDFs of one page, with a filled example."""
import io
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import free_docs as fd
import sell_ready
from tests import zip_same

ASSETS = Path(__file__).resolve().parents[1] / 'site_assets' / 'templates'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


class Docs(unittest.TestCase):
    def test_twenty_with_whole_page_texts(self):
        items = fd.load()
        self.assertGreaterEqual(len(items), 20)
        self.assertEqual(len({i['slug'] for i in items}), len(items))
        for i in items:
            page = i['page']
            self.assertEqual([len(page[k]) for k in ('fill', 'mistakes', 'faq')], [3, 3, 3], i['slug'])
            self.assertTrue(i['kind'] in ('letter', 'form') and i['topic'] and i['words'])

    def test_word_files_are_fresh_valid_and_have_an_example(self):
        for i in fd.load():
            with self.subTest(i['slug']):
                raw = io.BytesIO()
                fd.write_word(i, raw)
                path = ASSETS / i['slug'] / (i['slug'] + '.docx')
                self.assertEqual(zip_same.differences(str(path), raw.getvalue()), [], 'run tools/make_v2_assets.py letters ' + i['slug'])
                with zipfile.ZipFile(raw) as z:
                    parts = {n: z.read(n) for n in z.namelist()}
                for name, data in parts.items():
                    ET.fromstring(data)
                body = ET.fromstring(parts['word/document.xml'])
                words = ' '.join(t.text or '' for t in body.iter(W + 't'))
                self.assertNotRegex(words, r'\*\*|[{}|]')
                self.assertEqual(sell_ready.check_money_text(words) or [], [])
                self.assertIn('not legal advice', words + parts.get('word/footer1.xml', b'').decode())
                self.assertIn('example', words)
                if i['kind'] == 'letter':
                    self.assertRegex(words, r'\[Your name\]')
                    self.assertNotIn('word/footer1.xml', parts)          # a letter you send says nothing about us
                    self.assertNotIn('Chilli', words)
                    example = words[words.index('This page is a filled example.'):]
                    self.assertNotRegex(example, r'\[')

    def test_pdfs_fit_on_one_page_and_print_well(self):
        with tempfile.TemporaryDirectory() as temp:
            for i in fd.load():
                for size in fd.SIZES:
                    for filled in (False, True):
                        self.assertGreaterEqual(fd.write_pdf(i, Path(temp) / 'x.pdf', size, filled), 0, i['slug'])
                        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b', (Path(temp) / 'x.pdf').read_bytes())), 1)
                    self.assertTrue(3000 < (ASSETS / i['slug'] / f"{i['slug']}-{size}.pdf").stat().st_size < 400_000)


if __name__ == '__main__':
    unittest.main()
