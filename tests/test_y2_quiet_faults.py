"""Y2 endless list: a fault that hides a lost message, a lost stop or a lost receipt is written into the run log (kind only, no text)."""
import io
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import chat_brain
import daily_receipts
import doctor
import gumroad_autolist as auto
import gumroad_sales
import guardrails
import publisher
import topic_pool
import workforce

LOCKED = sqlite3.OperationalError('private words')


class QuietFaults(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'robot.db')

    def heard(self, action, *words):
        out = io.StringIO()
        with redirect_stdout(out):
            answer = action()
        for word in (*words, 'Error'):
            self.assertIn(word, out.getvalue())
        self.assertNotIn('private words', out.getvalue())
        return answer

    def test_the_owner_hears_when_the_publish_stop_was_not_saved(self):
        with mock.patch.object(publisher, 'set_global_stop', side_effect=LOCKED):
            for action, paused in (('pause', True), ('resume', False)):
                answer = self.heard(lambda: chat_brain.execute_action(action, '', self.db), 'publish stop')
                self.assertIn('⚠️', answer)
                self.assertEqual(answer.count('Next:'), 1)
                self.assertIs(guardrails.is_paused(self.db), paused)       # the pause itself still counts

    def test_a_lost_sale_message_and_a_lost_listing_message_are_noted_and_wait(self):
        broken = mock.Mock(side_effect=LOCKED)
        with auto.connect(self.db) as conn:
            gumroad_sales.schema(conn)
            conn.execute("INSERT INTO gumroad_notices(event_key,text,sent) VALUES('k','text',0)")
            columns = [row[1] for row in conn.execute('PRAGMA table_info(gumroad_sales)')]
            sale = {key: value for key, value in dict(sale_id='s', aid=1, active=1, notified=0, day='2026-12-24', ts='2026-12-24', ledger_id=1).items() if key in columns}
            conn.execute(f"INSERT INTO gumroad_sales({','.join(sale)}) VALUES({','.join('?' * len(sale))})", list(sale.values()))
        self.assertEqual(self.heard(lambda: auto.flush_notices(self.db, broken), 'Listing message'), 0)
        self.assertEqual(self.heard(lambda: gumroad_sales.deliver(self.db, {1: {'title': 'One'}}, broken), 'Sale message', '1'), 0)
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT sent FROM gumroad_notices').fetchone()[0], 0)
            self.assertEqual(conn.execute('SELECT notified FROM gumroad_sales').fetchone()[0], 0)

    def test_a_receipt_that_was_not_saved_is_noted(self):
        with mock.patch.object(daily_receipts.os, 'fsync', side_effect=OSError('private words')):
            self.assertIs(self.heard(lambda: daily_receipts.confirm_message('2026-12-24', 'a' * 64, self.db, {}), 'receipt'), False)

    def test_the_doctor_says_when_a_task_was_not_marked(self):
        with mock.patch.object(doctor, 'connect', side_effect=LOCKED):
            for action in (doctor._backoff_task, doctor._defer_task_24h, doctor._mark_needs_owner):
                self.heard(lambda: action(7, self.db), 'task 7')

    def test_helpers_that_could_not_start_are_noted(self):
        with mock.patch.object(workforce, 'connect', side_effect=LOCKED):
            self.assertIs(self.heard(lambda: workforce._alert_ai_down(self.db), 'AI-down'), False)
        with mock.patch.object(topic_pool, 'pick_topics', return_value=['a', 'b']), mock.patch.object(workforce, 'enqueue', side_effect=LOCKED):
            self.assertEqual(self.heard(lambda: topic_pool.seed_if_idle(self.db, force=True), '0 of 2'), [])


if __name__ == '__main__':
    unittest.main()
