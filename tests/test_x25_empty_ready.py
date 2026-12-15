import tempfile
from pathlib import Path
import unittest

import draft_writer
import product_builder as pb
import product_pipeline as pipeline
import sell_ready


class EmptyReadyRegressionTests(unittest.TestCase):
    def test_rules_writer_outputs_reach_real_upload_gate_without_editing_the_draft(self):
        topics = ('[Budget Sheets Agent] shared bills budget for couples',
                  '[Freelancer Trackers Agent] invoice follow up tracker for freelancers',
                  '[ADHD Planners Agent] printable energy-based daily planner for ADHD adults',
                  '[Budget Sheets Agent] family monthly budget spreadsheet for families')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, topic in enumerate(topics, 1):
                with self.subTest(topic=topic):
                    draft, why = draft_writer.write_rules_draft(topic, str(root / f'{i}.db'), root / f'unused-{i}')
                    self.assertTrue(draft, why)
                    spec, why = pb.fallback_spec(pb.niche_for_draft(topic, draft), draft)
                    self.assertIsNone(why)
                    self.assertFalse(spec['short_name'].endswith(('-pdf', '-xlsx', '-spreadsheet')))
                    folder = pb.build_product(spec, i, tmp)
                    pack = pipeline.prepare_upload(folder, tmp)
                    report = sell_ready.evaluate_pack(pack)
                    self.assertEqual(report['status'], sell_ready.STATUS_SELLABLE, report)
