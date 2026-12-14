"""Explicit generic contents survive routing; dedicated legacy routing stays."""
import tempfile
from pathlib import Path
import unittest

import draft_writer
import product_builder as pb


class DraftContractTests(unittest.TestCase):
    def test_numbered_rules_contents_keep_the_selected_builder(self):
        topics = (
            ('[Budget Sheets Agent] Google Sheets shared budget for couples who split bills', 'sheets'),
            ('[ADHD Planners Agent] printable energy-based daily planner for ADHD adults', 'planner'),
        )
        for topic, kind in topics:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                text, why = draft_writer.write_rules_draft(topic, str(Path(tmp) / 'robot.db'), Path(tmp) / 'products')
                self.assertTrue(text, why)
                self.assertEqual(pb.draft_format(topic, text), kind)
                niche = pb.niche_for_draft(topic, text)
                spec, why = pb.fallback_spec(niche, text)
                self.assertIsNone(why)
                self.assertEqual(spec['kind'], kind)
                parts = spec['sheets'] if kind == 'sheets' else spec['pages']
                for part in parts:
                    self.assertIn(part.get('name') or part['title'], text)

    def test_generic_line_without_custom_contents_still_upgrades(self):
        self.assertEqual(pb.draft_format('[Budget Sheets Agent] true family monthly budget spreadsheet',
                                         'FORMAT: sheets\n'), 'family_budget')
        self.assertEqual(pb.draft_format('[ADHD Planners Agent] printable energy-based daily planner',
                                         'FORMAT: planner\n'), 'adhd_planner')
