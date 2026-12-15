import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import guardrails
import product_council as council
from tests.test_cxbb_recovery import DRAFT


class CouncilRetryTests(unittest.TestCase):
    def test_exact_reasons_three_tries_and_durable_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            aid = guardrails.request_approval('public_draft', 'Resume', DRAFT, db_path=db)
            guardrails.decide(aid, True, db)
            calls, prompts = {'judge': 0, 'fixer': 0}, []
            def model(prompt, **kwargs):
                if 'Critic agent' in prompt:
                    return '{"weaknesses": [], "verdict": "OK"}'
                if "Buyer's Voice agent" in prompt:
                    return '{"conviction": 8}'
                if 'Fixer agent' in prompt:
                    prompts.append(prompt)
                    calls['fixer'] += 1
                    return DRAFT + f"\nFilled example attempt {calls['fixer']}: Review the first page."
                calls['judge'] += 1
                return json.dumps({'verdict': 'RETRY', 'reasons': [f'Exact concern {calls["judge"]}']})
            with patch('guardrails.is_killed', return_value=False), patch('rest_window.in_rest_window', return_value=False), \
                    patch('guardrails.can_call_llm', return_value=True), patch('cubes.is_kind_enabled', return_value=True):
                result = council.review_approved(aid, DRAFT, 'Resume', {'llm': model}, db)
                again = council.review_approved(aid, DRAFT, 'Resume', {'llm': model}, db)
            self.assertEqual(calls, {'judge': 4, 'fixer': 3})
            self.assertEqual(result['status'], 'rejected')
            self.assertEqual(again['status'], 'rejected')
            self.assertIn('Exact concern 4', result['reason'])
            for i, prompt in enumerate(prompts, 1):
                self.assertIn(f'Exact concern {i}', prompt)
            self.assertEqual(guardrails.get_approval(aid, db)['payload'], DRAFT)
            with council.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT tries FROM council_rebuild_tries').fetchone()[0], 3)

    def test_invalid_nonempty_fixer_answers_cannot_loop_forever(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            aid = guardrails.request_approval('public_draft', 'Resume', DRAFT, db_path=db)
            guardrails.decide(aid, True, db)
            with patch.object(council, 'run_council', return_value={'status': 'completed', 'verdict': 'RETRY', 'reasons': ['Need a filled example']}), \
                    patch.object(council, '_ask_stage', return_value='Invalid reply') as fixer:
                result = council.review_approved(aid, DRAFT, 'Resume', db_path=db)
            self.assertEqual(fixer.call_count, 3)
            self.assertEqual(result['status'], 'rejected')

    def test_ten_real_drafts_pass_full_council_without_lowering_rules(self):
        import buyer_use
        import draft_writer
        passed = 0
        with tempfile.TemporaryDirectory() as tmp, patch('guardrails.is_killed', return_value=False), \
                patch('rest_window.in_rest_window', return_value=False), patch('guardrails.can_call_llm', return_value=True), \
                patch('cubes.is_kind_enabled', return_value=True), patch.object(council, '_budget_mode', return_value='normal'):
            db = str(Path(tmp) / 'robot.db')
            for spec in draft_writer.PROVEN[:10]:
                draft = draft_writer.compose(spec, spec['angles'][0])
                draft = draft.replace('SEARCH TAGS:', buyer_use.draft_value(spec) + '\nSEARCH TAGS:')
                result = council.run_council(None, draft, spec['job'], {'llm': lambda *a, **kw: None},
                                            db, max_rounds=1)
                passed += result['verdict'] == 'PASS'
        self.assertGreaterEqual(passed, 7)

    def test_legacy_saved_candidate_counts_as_the_first_try(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / 'robot.db')
            aid = guardrails.request_approval('public_draft', 'Resume', DRAFT, db_path=db)
            guardrails.decide(aid, True, db)
            with council.connect(db) as conn:
                conn.execute('CREATE TABLE council_approved_reviews (approval_id INTEGER PRIMARY KEY, '
                             'original TEXT,candidate TEXT,status TEXT,reason TEXT,ts TEXT)')
                conn.execute('INSERT INTO council_approved_reviews VALUES(?,?,?,?,?,?)',
                             (aid, DRAFT, DRAFT + '\nFilled example: Plan the first update.', 'improved', 'Exact concern 1', ''))
            outcomes = [{'status': 'completed', 'verdict': 'RETRY', 'reasons': [f'Exact concern {i}']} for i in (2, 3, 4)]
            with patch.object(council, 'run_council', side_effect=outcomes), \
                    patch.object(council, '_ask_stage', return_value=DRAFT + '\nMore concrete setup instructions.') as fixer:
                result = council.review_approved(aid, DRAFT, 'Resume', db_path=db)
            self.assertEqual(result['status'], 'rejected')
            self.assertEqual(fixer.call_count, 2)
            with council.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT tries FROM council_rebuild_tries').fetchone()[0], 3)
