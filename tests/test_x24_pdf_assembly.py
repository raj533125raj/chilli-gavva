"""Finished paid-page drawings stay exact when assembled into free samples."""
from pathlib import Path
import tempfile
import unittest

import pdf_design
import sample_pdf


class AssemblyTests(unittest.TestCase):
    def test_sample_pages_are_exact_and_only_new_page_gets_new_footer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            paid = pdf_design.Pdf('A4', style='A')
            for number in range(5):
                paid.new_page()
                paid.text(42, 750, 'Record page ' + str(number + 1), 20, bold=True)
                for y in range(80, 700, 22):
                    paid.line(42, y, 550, y)
            path = source / 'records-A4.pdf'
            paid.save(path, title='Paid records')
            before = path.read_bytes()
            pages = sample_pdf.pdf_pages(path)
            sample = root / 'sample.pdf'
            sample_pdf.make(source, sample, 'Full Record Pack')
            result = sample_pdf.pdf_pages(sample)
            self.assertEqual(result[:3], pages[:3])
            self.assertEqual(len(result), 4)
            self.assertTrue(any('Page 4 of 4' in op for op in result[3][1]))
            self.assertFalse(any('Record page 4' in op for _, ops in result for op in ops))
            self.assertEqual(path.read_bytes(), before)

    def test_authored_body_pages_keep_footers_after_front_matter_merge(self):
        from tests.test_x23_pdf_polish import SPEC
        import truth_check
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'records-A4.pdf'
            pdf_design.build_planner_pdf(path, SPEC, 'A4')
            pages = truth_check._pdf_pages(path)
            self.assertEqual(len(pages), 4)
            for number, page in enumerate(pages, 1):
                self.assertIn(f'Page {number} of 4', [item[-1] for item in page['items']])
