"""Y5 list: every message of the Doctor can be read without computer words, and "24 hours later" really comes."""
import datetime as dt
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import doctor
import guardrails
import workforce

HARD = re.compile(r'\b(json|sqlite|api|workflow|dispatch\w*|diagnosis|exception|error|traceback|queue\w*|router|parse|backoff|deferred|429)\b', re.I)
NOW = dt.datetime(2026, 12, 30, 6, tzinfo=dt.timezone.utc)


class Words(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'x.db')
        guardrails.connect(self.db).close()
        workforce.connect(self.db).close()

    def case(self, category='timeout', status='resolved', task=None):
        facts = {'agent': 'Writer', 'step': 'draft', 'error_class': 'TimeoutError', 'error_message': 'made up: urlopen error [Errno 60]', 'last_5_actions': [], 'task_id': task}
        return doctor.record_case(facts, category, 'Network or service request timed out.', 'Backoff and retry scheduled', status, db_path=self.db)

    def plain(self, text):
        self.assertIsNone(HARD.search(text), text)
        self.assertLessEqual(len(text.splitlines()), 5, text)
        self.assertEqual(text.count('Next:'), 1, text)
        self.assertTrue(text.splitlines()[-1].startswith('Next:'), text)

    def test_every_answer_is_plain(self):
        self.plain(doctor.format_last_cases(db_path=self.db))
        for category in doctor.PLAYBOOK:
            self.assertIn(category, doctor.PLAIN)
            for status in doctor.DONE:
                self.case(category, status)
                self.plain(doctor.format_last_cases(db_path=self.db))
        said = []
        with mock.patch('notify._telegram_configured', return_value=(True, 't', '1')), mock.patch('telegram_inbox.send_text', lambda _t, _c, text, *_more: said.append(text) or True), \
                mock.patch('message_diet.dispatch', lambda text, send, *_a, **_k: send(text)), mock.patch('autofix.dispatch_fix'):
            doctor.send_doctor_card(1, {'agent': 'Writer', 'step': 'draft', 'error_message': 'made up error'}, 'code_error', 'x', self.db)
            for action in ('retry', 'skip', 'autofix'):
                doctor.handle_callback('t', '1', f'doc:{action}:1', db_path=self.db)
        self.assertEqual(len(said), 4)
        for text in said:
            self.plain(text)

    def test_a_task_that_waits_a_day_comes_back(self):
        with workforce.connect(self.db) as conn:
            for number, kind in enumerate(['draft'] * 7 + ['plan'], 1):
                conn.execute("INSERT INTO tasks(id,ts,kind,payload,status,attempts) VALUES(?,?,?,'{}','failed',3)", (number, (NOW - dt.timedelta(days=2)).isoformat(), kind))
            conn.execute("INSERT INTO tasks(id,ts,kind,payload,status,finished_ts) VALUES(9,?,'draft','{}','deferred',?)", ((NOW - dt.timedelta(days=40)).isoformat(),) * 2)
        case = self.case('quota', 'skipped', 1)
        with mock.patch('notify.send'):
            doctor.handle_callback('', '', f'doc:skip:{case}', db_path=self.db)
        with workforce.connect(self.db) as conn:
            conn.execute("UPDATE tasks SET status='deferred', finished_ts=? WHERE id<9", (NOW.isoformat(),))
        self.assertEqual(doctor.wake_deferred(self.db, NOW + dt.timedelta(hours=23)), 0)
        self.assertEqual(doctor.wake_deferred(self.db, NOW + dt.timedelta(hours=25)), 5)       # not a flood in one run
        self.assertEqual(doctor.wake_deferred(self.db, NOW + dt.timedelta(hours=25)), 2)
        self.assertEqual(doctor.wake_deferred(self.db, NOW + dt.timedelta(hours=25)), 0)
        with workforce.connect(self.db) as conn:
            self.assertEqual(tuple(conn.execute('SELECT status,attempts FROM tasks WHERE id=1').fetchone()), ('queued', 0))
            self.assertEqual([row[0] for row in conn.execute("SELECT id FROM tasks WHERE status='deferred'")], [8, 9])   # an old plan, an old task


if __name__ == '__main__':
    unittest.main()
