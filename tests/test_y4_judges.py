import json
import os
import tempfile
import unittest
from pathlib import Path

import brain_gate
import brain_judges as judges
import draft_writer
import guardrails

EXAM = json.loads((Path(__file__).parents[1] / 'tools' / 'brain_judge_exam.json').read_text())['drafts']


class JudgesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')

    def test_rules_alone_on_the_unseen_half(self):
        rows = [r for r in EXAM if r['part'] == 'unseen']
        right = [(not judges.rules(r['text'], r['topic'])) == r['good'] for r in rows]
        self.assertGreater(sum(right) / len(rows), 0.62)                       # the old rules: 51 of 100
        good = [r for r, ok in zip(rows, right) if r['good'] and not ok]
        self.assertLessEqual(len(good), 2)

    def test_an_answer_needs_its_proof_in_the_draft(self):
        text = EXAM[0]['text']
        line = judges.items(text)[0]
        self.assertEqual(judges.answer(json.dumps({'weakness': 'thin', 'proof': line}), text)[0], 'thin')
        self.assertEqual(judges.answer(json.dumps({'weakness': 'none', 'proof': line}), text)[0], '')
        for bad in ('PASS', '{"weakness": "ugly", "proof": "x"}', '{"weakness": "thin", "proof": "words that are nowhere in it at all"}', '{"weakness": "none", "proof": ""}'):
            self.assertIsNone(judges.answer(bad, text), bad)

    def test_question_holds_six_names_and_the_older_draft(self):
        asked = judges.question(EXAM[0]['text'], ['PRODUCT NAME: Older one'])
        for name in judges.KINDS:
            self.assertIn(name, asked)
        self.assertIn('Older one', asked)

    def test_no_ai_answer_is_no_yes_by_an_ai(self):
        good = next(r for r in EXAM if r['good'] and not judges.rules(r['text'], r['topic']))
        self.assertEqual(judges.judge(good['text'], ask=lambda q: 'PASS')['by'], 'nobody')

    def test_proven_recipes_have_all_proofs(self):
        spec = next(s for s in draft_writer.PROVEN if s['kind'] == 'sheets')
        text = draft_writer.compose(spec, spec['angles'][0])
        got = brain_gate.decide(text, spec['job'], None, self.db)
        self.assertEqual(got['verdict'], 'PASS', got['missing'])
        self.assertEqual(len(got['proof']), 6)
        self.assertTrue(all(seen for _, seen in got['proof']))
        self.assertEqual(brain_gate.decide('', '', None, self.db)['verdict'], 'NEEDS WORK')
        self.assertEqual(brain_gate.decide(text.replace('LISTING DESCRIPTION: ', 'LISTING DESCRIPTION: Your boss will notice within a week. '), spec['job'], None, self.db)['missing'][0][0], 'honest words')

    def test_ready_made_way_is_off_and_never_for_ai_text(self):
        spec = next(s for s in draft_writer.PROVEN if s['kind'] == 'sheets')
        text, check = draft_writer.compose(spec, spec['angles'][0]), {'fallback': True, 'passed': True, 'verdict': 'pass', 'score': 85}
        rows = {mode: guardrails.get_approval(guardrails.request_approval('public_draft', f'Draft: x (v1, {mode})', text, db_path=self.db), self.db) for mode in ('rules', 'llm')}
        ask = lambda mode, c=check: brain_gate.ready_made(rows[mode], c, text, spec['job'], self.db)
        self.assertEqual(ask('rules'), '')
        brain_gate.switch(True, self.db)
        guardrails.connect(self.db).execute("DELETE FROM approvals WHERE id=?", (rows['llm']['id'],)).connection.commit()
        self.assertIn('PASS (rules; AI down)', ask('rules'))
        self.assertEqual(ask('llm'), '')
        self.assertEqual(ask('rules', dict(check, score=60)), '')
        self.assertEqual(ask('rules', dict(check, fallback=False)), '')

    def test_gate_counts_real_answers_only(self):
        from unittest import mock
        import brain_exam
        import brain_reader
        truth = {r['text'][:300]: r for r in EXAM}
        def ask(company, model, asked, db):
            text = asked.split('DRAFT:\n', 1)[1]
            row = truth[text[:300]]
            return json.dumps({'weakness': row['weakness'] or 'none', 'proof': judges.items(row['text'])[0]}), 1, ''
        self.assertIsNone(judges.gate(self.db))
        with mock.patch.object(brain_reader, 'second_company', return_value=('Gemini', 'm')):
            self.assertEqual(judges.sit(self.db, None, ask), 0)
            brain_exam.switch(True, self.db)
            for _ in range(20):
                judges.sit(self.db, None, ask)
        self.assertTrue(judges.gate(self.db)['ok'], judges.gate(self.db))

    def test_the_writer_hears_the_last_gate_and_the_same_text_is_not_asked_twice(self):
        import brain_board
        import product_council
        from unittest import mock
        spec = next(s for s in draft_writer.PROVEN if s['kind'] == 'sheets')
        text = draft_writer.compose(spec, spec['angles'][0])
        for number, better in enumerate((None, text.replace('Read the Instructions tab first.', 'Read the Instructions tab first and look at the example rows.'))):
            db = os.path.join(self.tmp.name, f'council{number}.db')
            aid, asked = guardrails.request_approval('public_draft', 'Draft: x (v1, llm)', text, db_path=db), []
            def llm(prompt, **kwargs):
                stage = next(n for n in ('Critic agent', "Buyer's Voice", 'Fixer agent', 'Judge agent') if n in prompt)
                asked.append((stage, prompt))
                return {'Critic agent': '{"weaknesses": [], "verdict": "OK"}', "Buyer's Voice": '{"conviction": 8, "answer": "saves an evening"}', 'Fixer agent': better or text,
                        'Judge agent': json.dumps({'verdict': 'PASS' if any(s == 'Fixer agent' for s, _ in asked) else 'RETRY', 'reasons': ['Example is thin']})}[stage]
            with mock.patch('guardrails.is_killed', return_value=False), mock.patch('rest_window.in_rest_window', return_value=False), mock.patch('guardrails.can_call_llm', return_value=True), \
                    mock.patch('cubes.is_kind_enabled', return_value=True):
                got = product_council.run_council(aid, text, topic=spec['job'], ctx={'llm': llm}, db_path=db)
            fixer = [p for s, p in asked if s == 'Fixer agent']
            self.assertIn('- Example is thin', fixer[0])
            self.assertEqual(sum(s == 'Judge agent' for s, _ in asked), 2 if better else 1)
            self.assertEqual(got['verdict'], 'PASS' if better else 'NEEDS YOU')
            if better:
                self.assertIn('answer', [row[3] for row in brain_board.talk(aid, db)])

    def test_a_no_never_carries_praise(self):
        import checker
        spec = next(s for s in draft_writer.PROVEN if s['kind'] == 'sheets')
        text = draft_writer.compose(spec, spec['angles'][0])
        got = checker.check_draft(text, spec['job'], ctx={'llm': lambda *a, **k: '{"score": 60, "verdict": "revise", "issues": []}'}, db_path=self.db)
        self.assertEqual(got['verdict'], 'revise')
        self.assertFalse(set(got['reasons']) & set(checker.PRAISE), got['reasons'])


if __name__ == '__main__':
    unittest.main()
