import datetime as dt
import json
import os
import tempfile
import unittest
from unittest import mock

import brain_exam
import brain_reader as reader
import brain_trace
import claim_check
from tools import brain_reader_train as exam

NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)
FACTS = 'WHAT\'S INSIDE: resume page, cover letter page. FORMAT: docx. BUYER: job seekers'
DRAFT = """PRODUCT NAME: Resume Template for Job Seekers
BUYER: job seekers
WHAT'S INSIDE:
- Resume page
- Cover letter page
- Start here guide
LISTING DESCRIPTION: Replace the sample text with your own words. Employers will ring you by Friday. A short film shows you each section.
SEARCH TAGS: resume, letter
"""


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')
        self.two = mock.patch.object(reader, 'second_company', return_value=('Gemini', 'm'))

    def test_unseen_third_without_any_ai(self):
        rows = exam.load('unseen')
        self.assertEqual((len(exam.load()), len(rows), len(exam.load('street'))), (550, 200, 150))
        caught = [reader.promise(t, f) for t, f, risky, _ in rows if risky]
        stopped = [reader.promise(t, f) for t, f, risky, _ in rows if not risky]
        self.assertGreater(sum(caught) / len(caught), 0.2)              # the old word rules caught none of these
        self.assertLess(sum(stopped) / len(stopped), 0.03)

    def test_the_robots_own_sentences_pass(self):
        from tools import word_check
        for facts, _, lines in word_check.PACKS.values():
            for line in lines + word_check.ALWAYS:
                self.assertFalse(reader.promise(line.replace('{n5}', '5').replace('{n12}', '12').replace('{n2}', '2'), facts), line)

        ours = exam.own()
        self.assertGreater(len(ours), 1000)
        self.assertLess(sum(reader.promise(row[0]) for row in ours) / len(ours), 0.004)

    def test_another_company_decides(self):
        asked = []
        def ask(company, model, question, db):
            asked.append((company, question)); lines = question.split('SENTENCES:\n')[1].split('\n')
            return json.dumps({'not_fine': [n for n, line in enumerate(lines, 1) if 'film' in line]}), 1, ''
        with self.two:
            text, gone = reader.clean_draft(DRAFT, 7, self.db, ask)
        self.assertEqual(gone, ['Employers will ring you by Friday.', 'A short film shows you each section.'])
        self.assertIn('Replace the sample text', text); self.assertNotIn('Friday', text); self.assertIn('SEARCH TAGS: resume', text)
        self.assertEqual(asked[0][0], 'Gemini')
        self.assertIn('Cover letter page', asked[0][1])

    def test_an_answer_that_cannot_be_used_is_no_yes(self):
        for bad in (None, 'All fine!', '{"not_fine": "none"}', '{"not_fine": [99]}'):
            self.assertIsNone(reader.answer(bad, 3))
        self.assertEqual(reader.answer('Sure: {"not_fine": []}', 3), set())
        with self.two:
            out = reader.read(['Employers will ring you by Friday.'], FACTS, db_path=self.db, ask=lambda *a: ('All fine!', 1, ''))
        self.assertFalse(out[0][1])

    def test_no_second_company_leaves_facts_only(self):
        with mock.patch.object(reader, 'second_company', return_value=None):
            text, gone = reader.clean_draft(DRAFT, 7, self.db, ask=lambda *a: self.fail('asked'))
        self.assertTrue(gone)
        self.assertNotIn('Friday', text)
        self.assertIn('Inside: Resume page, Cover letter page', text)

    def test_the_writer_never_reads_itself(self):
        import brain_models
        brain_trace.note('writer', True, 7, company='Groq', model='g', db_path=self.db)
        self.assertEqual(reader.writer_of(7, self.db), 'Groq')
        with mock.patch.object(brain_models, 'configured', return_value=[('Groq', 'g')]):
            self.assertIsNone(reader.second_company('Groq', self.db))
        with mock.patch.object(brain_models, 'configured', return_value=[('Groq', 'g'), ('Gemini', 'm')]):
            self.assertEqual(reader.second_company('Groq', self.db), ('Gemini', 'm'))

    def test_claim_check_uses_the_build(self):
        facts = {'files': ['resume.docx'], 'buyer_files': ['resume.docx'], 'formats': ['docx'], 'sheets': {}, 'pages': {}, 'topic': 'resume', 'buyer': 'job seekers'}
        kept, removed = claim_check.check('Delete any section you do not need. Your boss will notice within a week.', facts, {})
        self.assertIn('Delete any section', kept)
        self.assertEqual(len(removed), 1)

    def test_gate_needs_real_answers(self):
        self.assertIsNone(reader.gate(self.db, NOW))
        solution = {t: risky for t, _, risky, _ in exam.load('unseen') + exam.load('open')}
        def ask(company, model, question, db):
            lines = question.split('SENTENCES:\n')[1].split('\n\nAnswer')[0].split('\n')
            return json.dumps({'not_fine': [n for n, line in enumerate(lines, 1) if solution[line.split('. ', 1)[1]]]}), 1, ''
        with self.two:
            self.assertEqual(reader.sit(self.db, NOW, ask), 0)            # the exam is OFF
            brain_exam.switch(True, self.db)
            for _ in range(80):
                reader.sit(self.db, NOW, ask)
        row = reader.gate(self.db, NOW)
        self.assertTrue(row['ok'], row)

    def test_no_line_of_our_own_recipes_is_stopped(self):
        import draft_writer
        lines = {part for spec in draft_writer.PROVEN for angle in spec['angles'] for line in reader.split(draft_writer.compose(spec, angle)) for part in line}
        self.assertGreater(len(lines), 2000)
        self.assertEqual([line for line in lines if reader.promise(line)], [])


if __name__ == '__main__':
    unittest.main()
