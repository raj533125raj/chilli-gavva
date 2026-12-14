"""A real tablet canvas has strict font, bounds and per-page tab checks."""
from pathlib import Path
import re
import tempfile
import unittest

import builder_digital_planner as tablet
import pdf_design
import pdf_print_check


@unittest.skipUnless(tablet.HAS_PILLOW, 'Pillow required')
class TabletContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.pages = tablet.Planner(tablet.normalize_spec({'title': 'Tablet Records'}), True, 'light').build()
        cls.original = cls.root / 'tablet.pdf'
        tablet.write_pdf(cls.original, cls.pages, 'Tablet Records')
        cls.data = cls.original.read_bytes()

    def kinds(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return {p['kind'] for p in pdf_print_check.check(path)}

    def test_real_tablet_uses_its_actual_canvas_and_navigation(self):
        self.assertEqual(pdf_print_check.check(self.original), [])

    def test_bad_and_external_tabs_still_fail(self):
        bad = re.sub(rb'/Dest \[\d+ 0 R', b'/Dest [999999 0 R', self.data, count=1)
        self.assertIn('print_navigation', self.kinds('bad-target.pdf', bad))
        external = self.data.replace(b'/Subtype /Link /Rect', b'/Subtype /Link /A << /S /URI >> /Rect', 1)
        self.assertIn('print_navigation', self.kinds('external.pdf', external))

    def test_embedded_font_reference_must_resolve(self):
        data = re.sub(rb'/FontFile2 \d+ 0 R', b'/FontFile2 999999 0 R', self.data, count=1)
        self.assertIn('print_font_not_embedded', self.kinds('bad-font.pdf', data))

    def test_resizing_paper_cannot_bypass_navigation(self):
        pdf = pdf_design.Pdf('A4')
        pdf.w, pdf.h = tablet.PAGE_W, tablet.PAGE_H
        for _ in range(2):
            pdf.new_page()
            pdf.text(42, 750, 'Records without tabs', 20, bold=True)
            for y in range(80, 700, 22):
                pdf.line(42, y, 1100, y)
        path = self.root / 'resized.pdf'
        pdf.save(path)
        self.assertIn('print_navigation', {p['kind'] for p in pdf_print_check.check(path)})

    def test_text_outside_tablet_safe_inset_is_rejected(self):
        self.pages[0].text(1, 200, 'Outside tablet safe inset', 11)
        path = self.root / 'clipped.pdf'
        tablet.write_pdf(path, self.pages, 'Clipped tablet')
        self.assertIn('print_safe_margin', {p['kind'] for p in pdf_print_check.check(path)})
