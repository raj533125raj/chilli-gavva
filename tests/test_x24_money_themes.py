"""Money companions keep the caller's theme on both paper sizes."""
import importlib
from pathlib import Path
import tempfile
import unittest

import money_sheets
import pdf_design


@unittest.skipUnless(money_sheets.HAS_PILLOW, 'Pillow required')
class MoneyThemeTests(unittest.TestCase):
    def test_every_money_builder_preserves_theme_through_preview_generation(self):
        for kind in ('debt_payoff', 'couples_budget', 'freelance_budget', 'sinking_funds',
                     'family_budget', 'freelance_set_aside', 'job_application'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                spec = {'theme': 'Ocean'}
                importlib.import_module('builder_' + kind).build(spec, tmp)
                self.assertEqual(spec, {'theme': 'Ocean'})
                for paper in ('A4', 'Letter'):
                    self.assertEqual(pdf_design.pdf_style(Path(tmp) / f'{kind}-{paper}.pdf'), 'ocean')
