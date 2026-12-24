import test_cache  # a pack another test already built is only copied
import tempfile
from pathlib import Path
import unittest

import buyer_use
import draft_writer
import product_builder as pb
import product_council as council
import qa_checklist
import truth_check
from tools import sell_proof


class BuyerUseTests(unittest.TestCase):
    def test_built_readme_workbook_and_pdf_have_concrete_start_here(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, kind in enumerate(('sheets', 'planner', 'family_budget', 'debt_payoff', 'freelance_set_aside', 'job_application'), 1):
                with self.subTest(kind=kind):
                    folder = Path(tmp) / test_cache.build_product(sell_proof.spec_for(kind), i, tmp)
                    readme = (folder / 'README.md').read_text()
                    for phrase in ('Start here', 'Who it is for', 'Three-step workflow', 'Filled example', '1.', '2.', '3.'):
                        self.assertIn(phrase, readme)
                    if kind == 'planner':
                        text = ' '.join(truth_check.facts(str(folder))['texts'])
                        self.assertIn('Start here', text)
                        self.assertIn('Filled example:', text)
                    if kind == 'sheets':
                        import sheet_check
                        book = sheet_check.Book(next(folder.glob('*.xlsx')))
                        values = str([cell['value'] for (sheet, _), cell in book.cells.items() if sheet == 'Instructions'])
                        self.assertIn('Filled example', values)

    def test_ten_real_drafts_pass_existing_council_thresholds_with_actual_guide_value(self):
        passed = 0
        evidence = []
        for spec in draft_writer.PROVEN[:10]:
            draft = draft_writer.compose(spec, spec['angles'][0])
            # This is the exact proposed reserved writer integration; the source
            # writer stays untouched until its owner applies the handoff.
            draft = draft.replace('SEARCH TAGS:', buyer_use.draft_value(spec) + '\nSEARCH TAGS:')
            critic = council.critic_fallback(draft)
            buyer = council.buyer_fallback(draft)
            qa = qa_checklist.score(draft)['score']
            verdict = council.judge_fallback(draft, '', qa, buyer['conviction'], critic['weaknesses'])
            evidence.append((spec['job'], qa, buyer['conviction'], verdict['verdict']))
            passed += verdict['verdict'] == 'PASS' and critic['verdict'] == 'OK'
        self.assertGreaterEqual(passed, 7, evidence)
        self.assertEqual(council.judge_fallback('bad', '', 69, 10, [])['verdict'], 'RETRY')
        self.assertEqual(council.judge_fallback('bad', '', 100, 5, [])['verdict'], 'RETRY')

    def test_no_amounts_or_unsupported_automation_in_example(self):
        text = buyer_use.markdown(sell_proof.spec_for('sheets'))
        self.assertIn('[amount]', text)
        self.assertNotIn('automated', text)
        self.assertNotIn('450', text)
