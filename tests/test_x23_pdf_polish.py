from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import pdf_design as pd
import pdf_fonts
import truth_check


SPEC = {'name': 'Weekly Records', 'niche': 'Budget Sheets Agent',
        'listing': {'title': 'Weekly Records', 'buyer': 'people recording their week'},
        'instructions': ['Pick a paper size.', 'Write your own records.'],
        'pages': [{'title': 'Weekly Record', 'sections': [{'heading': 'Entries', 'type': 'lines', 'count': 20}]},
                  {'title': 'Review Notes', 'sections': [{'heading': 'Notes', 'type': 'lines', 'count': 20}]}]}


class PDFPolishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_embedded_fonts_real_metrics_clickable_contents_and_both_sizes(self):
        for size in ('A4', 'Letter'):
            path = Path(self.tmp.name) / (size + '.pdf')
            pd.build_planner_pdf(path, SPEC, size)
            data = path.read_bytes()
            self.assertEqual(data.count(b'/FontFile2 '), 2)
            self.assertIn(b'/BaseFont /Inter-Regular', data)
            self.assertIn(b'/BaseFont /Inter-Bold', data)
            self.assertIn(b'/Outlines ', data)
            self.assertIn(b'/Subtype /Link', data)
            self.assertLess(path.stat().st_size, pd.MAX_PDF_BYTES)
            for n, page in enumerate(truth_check._pdf_pages(path), 1):
                self.assertTrue(any(t == f'Page {n} of 4' for _, _, _, _, t in page['items']))
                self.assertLessEqual(page['low'], pd.BOTTOM + 30)
                for font, points, x, y, text in page['items']:
                    self.assertGreaterEqual(x, 36)
                    self.assertGreaterEqual(y, 36)
                    self.assertLessEqual(x + pd.text_width(text, points, font == 'F2'), pd.PAGE_SIZES[size][0] - 36 + 1)
            for bold in (False, True):
                widths = pdf_fonts.face(bold)['widths']
                expected = sum(widths[b - 32] for b in b'Record') * 11 / 1000
                self.assertAlmostEqual(pd.text_width('Record', 11, bold), expected)

    @unittest.skipUnless(shutil.which('pdftoppm'), 'pdftoppm not installed')
    def test_poppler_renders_both_papers_and_embedded_fonts_in_grayscale(self):
        for size in ('A4', 'Letter'):
            path = Path(self.tmp.name) / (size + '.pdf')
            pd.build_planner_pdf(path, SPEC, size)
            prefix = str(Path(self.tmp.name) / ('render-' + size))
            result = subprocess.run(['pdftoppm', '-f', '1', '-l', '4', '-r', '40', '-gray', '-png', str(path), prefix],
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('Error', result.stderr)
            files = list(Path(self.tmp.name).glob('render-' + size + '-*.png'))
            self.assertEqual(len(files), 4)
            self.assertTrue(all(p.stat().st_size > 2000 for p in files))

    def test_size_cap_refuses_output_before_writing(self):
        path = Path(self.tmp.name) / 'oversized.pdf'
        with mock.patch.object(pd, 'MAX_PDF_BYTES', 50):
            with self.assertRaisesRegex(ValueError, 'file size cap'):
                pd.build_planner_pdf(path, SPEC, 'A4')
        self.assertFalse(path.exists())

    def test_direct_builder_cover_gets_actual_heading_bookmarks_and_links(self):
        pdf = pd.Pdf('A4', 'Test records', 'A')
        pdf.new_page()
        colors = {'accent': '#304050', 'soft': '#eeeeee', 'ink': '#202020', 'line': '#808080', 'muted': '#505050'}
        pd.simple_cover(pdf, 'Weekly Records', 'Print and write', ['Weekly Record', 'Review Notes'], colors)
        for title in ('Weekly Record', 'Review Notes'):
            pdf.new_page()
            pdf.text(42, 750, title, 20, bold=True)
            for y in range(100, 700, 22):
                pdf.line(42, y, 550, y)
        path = Path(self.tmp.name) / 'direct.pdf'
        pdf.save(path)
        data = path.read_bytes()
        self.assertIn(b'/Title (Weekly Record)', data)
        self.assertGreaterEqual(data.count(b'/Subtype /Link'), 2)


if __name__ == '__main__':
    unittest.main()
