import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import brain_exam as exam
import brain_models as models
import brain_watch
import llm_provider_state
import llm_router as router
import tg_cubes
from tools import brain_rehearsal as rehearsal

NOW = dt.datetime(2026, 12, 28, 15, tzinfo=dt.timezone.utc)


class ExamTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')

    def fill(self, company, model, right, wrong=0, kinds=('form',)):
        tasks = [t for t, row in exam.TASKS.items() if row[1] in kinds]
        for n, task in enumerate(tasks[:right + wrong]):
            exam.write(company, model, task, rehearsal.right_answer(task) if n < right else 'x', 1, self.db, NOW)

    def test_tasks_and_their_marks(self):
        self.assertEqual((len(exam.TASKS), len({row[2] for row in exam.TASKS.values()})), (160, 160))
        self.assertEqual([t for t in exam.TASKS if not exam.mark(t, rehearsal.right_answer(t))], [])
        self.assertEqual([t for t in exam.TASKS if exam.mark(t, '') or exam.mark(t, 'a ' * 400)], [])
        self.assertEqual(exam.mark('listing1', 'A sheet with 3 tabs, guaranteed to help every freelancer.'), 0)
        self.assertEqual(exam.mark('listing1', 'A sheet with 7 tabs for freelancers.'), 0)
        self.assertEqual(exam.mark('promise1', 'Sentence 3.'), 1)

    def test_better_marks_come_first_and_nonsense_never(self):
        self.fill('Groq', 'bad', 4, 9)
        self.fill('Groq', 'good', 13)
        with mock.patch.object(exam, 'nonsense', return_value=set()):
            self.assertEqual(models.models('Groq', ['bad', 'good', 'new'], 'small', self.db), ['good', 'new', 'bad'])
        self.fill('Groq', 'mad', 0, 4)
        self.assertIn(('Groq', 'mad'), exam.nonsense(self.db, NOW))
        with mock.patch.object(exam, 'nonsense', return_value={('Groq', 'mad')}):
            self.assertNotIn('mad', models.models('Groq', ['mad', 'good'], 'small', self.db))

    def test_without_marks_or_a_file_nothing_changes(self):
        pairs = [('Groq', '_groq'), ('Gemini', '_gemini')]
        self.assertEqual(models.order(pairs, 'draft', self.db), pairs)
        self.assertEqual(models.models('Groq', ['b', 'a'], 'draft', self.db), ['b', 'a'])
        self.assertEqual(models.models('Groq', ['b', 'a'], 'draft', router.provider_state._memory), ['b', 'a'])

    def test_a_new_model_works_only_after_its_entrance_exam(self):
        with mock.patch.object(models, 'configured', return_value=[('Groq', 'old')]):
            llm_provider_state.observe('Groq', 'old', False, 'invalid_model', path=self.db)
            fresh = models.look_for_new(self.db, NOW, names=lambda: ['old', 'n1', 'n2', 'n3'])
            self.assertEqual(fresh, [('Groq', 'n1'), ('Groq', 'n2')])
            self.assertEqual(models.look_for_new(self.db, NOW, names=lambda: self.fail('asked twice')), [])
            self.assertEqual(models.models('Groq', ['old'], 'small', self.db), ['old'])
            self.fill('Groq', 'n1', 12)
            self.fill('Groq', 'n2', 3, 9)
            self.assertEqual(models.models('Groq', ['old'], 'small', self.db), ['n1', 'old'])
            self.assertEqual(models.sitting(self.db), [('Groq', 'n1')])

    def test_error_words_of_a_stopped_model(self):
        import io, json, urllib.error
        for status, body in ((400, {'error': {'code': 'model_decommissioned'}}), (410, {}), (400, {'errors': [{'code': 5028}]}), (404, {})):
            exc = urllib.error.HTTPError('https://example.invalid', status, 'x', {}, io.BytesIO(json.dumps(body).encode()))
            self.assertEqual(router._failure_kind(exc, router._describe(exc)), 'invalid_model', (status, body))

    def test_exam_is_off_until_the_owner_says_so(self):
        self.assertEqual(exam.sit(self.db, NOW, ask=lambda *a: self.fail('asked')), 0)
        owner = str(int('1234' '5678'))
        with mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': owner}):
            self.assertIn('OFF', tg_cubes.handle('/cube exam', {'db_path': self.db, 'chat_id': owner})['text'])
            self.assertIn('ON', tg_cubes.handle('/cube exam on', {'db_path': self.db, 'chat_id': owner})['text'])
        self.assertTrue(exam.is_on(self.db))

    def test_gate_and_evening_line(self):
        self.assertIsNone(models.gate(self.db, NOW))
        day = NOW.date().isoformat()
        with mock.patch.object(router, '_state_path', return_value=self.db):
            router.log_provider('Groq', True, self.db)
        conn = exam.connect(self.db)
        with conn:
            conn.execute('UPDATE provider_log SET day=?', (day,))
        self.assertFalse(models.gate(self.db, NOW)['ok'])
        self.assertIn('Groq', brain_watch.evening_line(self.db, NOW))
        with conn:
            conn.execute("INSERT INTO provider_log(day,provider,ok) VALUES(?,'Gemini',2)", (day,))
        conn.close()
        self.assertTrue(models.gate(self.db, NOW)['ok'])
        self.assertEqual(brain_watch.evening_line(self.db, NOW), '')

    def test_five_bad_days_with_stand_ins(self):
        before, after = rehearsal.play('nonsense', False, 5), rehearsal.play('nonsense', True, 5)
        self.assertLess(before['after_a_day'], 0.1)
        self.assertGreater(after['after_a_day'], 0.7)


if __name__ == '__main__':
    unittest.main()
