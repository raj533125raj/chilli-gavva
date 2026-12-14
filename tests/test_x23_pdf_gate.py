from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import pdf_design
import pdf_print_check
import product_qa_deep
from tests.test_x23_pdf_polish import SPEC


class PrintGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        for size in ('A4', 'Letter'):
            pdf_design.build_planner_pdf(self.folder / (size + '.pdf'), SPEC, size)
        self.path = self.folder / 'A4.pdf'

    def kinds(self):
        return {p['kind'] for p in product_qa_deep.check_folder(str(self.folder))['problems']}

    def test_valid_pair_passes_actual_pack_gate(self):
        self.assertEqual(pdf_print_check.check(self.path), [])
        result = product_qa_deep.check_folder(str(self.folder))
        self.assertEqual(result['verdict'], 'ready', result)

    def test_embedded_font_reference_must_resolve_even_with_standard_font_name(self):
        data = re.sub(rb'/FontFile2 \d+ 0 R', b'/FontFile2 999999 0 R', self.path.read_bytes())
        self.path.write_bytes(data)
        self.assertIn('print_font_not_embedded', self.kinds())

    def test_missing_page_number_and_dangling_link_fail_gate(self):
        data = self.path.read_bytes().replace(b'(Page 2 of 4)', b'(Second page)')
        data = re.sub(rb'/Dest \[\d+ 0 R', b'/Dest [999999 0 R', data)
        self.path.write_bytes(data)
        kinds = self.kinds()
        self.assertIn('print_page_numbers', kinds)
        self.assertIn('print_navigation', kinds)

    def test_half_inch_margin_and_half_blank_inside_page_fail(self):
        pdf = pdf_design.Pdf('A4', 'Records', 'A')
        pdf.auto_notes = False
        for _ in range(2):
            pdf.new_page()
            pdf.text(20, 780, 'Records', 20, True)
        pdf.save(self.path, outlines=[('Cover', 0), ('Records', 1)])
        kinds = self.kinds()
        self.assertIn('print_safe_margin', kinds)
        self.assertIn('print_blank_half_page', kinds)

    def test_pair_required_even_when_filename_omits_planner(self):
        (self.folder / 'Letter.pdf').unlink()
        self.assertIn('missing_pdf_size', self.kinds())

    def test_size_cap_checked_in_gate_not_just_writer(self):
        with mock.patch.object(pdf_design, 'MAX_PDF_BYTES', 10):
            self.assertIn('print_size_limit', self.kinds())

    def test_gate_is_independent_of_optional_pdf_reader(self):
        with mock.patch.object(product_qa_deep, '_check_pdf_backend', return_value=([], {})):
            self.path.write_bytes(self.path.read_bytes().replace(b'(Page 2 of 4)', b'(Second page)'))
            problems, _ = product_qa_deep._check_pdf(str(self.path), self.path.name)
        self.assertIn('print_page_numbers', {p['kind'] for p in problems})

    def test_eight_real_printable_builders_pass_strict_contract(self):
        import format_registry
        try:
            import PIL
        except ImportError:
            self.skipTest('Pillow needed for real pack images')
        format_registry.discover_builders()
        for fmt in ('kids_chore_reward', 'study_planner', 'habit_tracker', 'baby_tracker',
                    'fitness_planner', 'teacher_planner', 'small_business_log', 'event_planner'):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                format_registry.get_builder(fmt)({}, tmp)
                paths = list(Path(tmp).glob('*.pdf'))
                self.assertGreaterEqual(len(paths), 2)
                for path in paths:
                    self.assertEqual(pdf_print_check.check(path), [], (fmt, path.name))


if __name__ == '__main__':
    unittest.main()
