"""The four phone gates: silent until measured, silent again when the measurement is old."""
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import owner_watch
import system_gates

NOW = dt.datetime(2026, 12, 28, 6, 0, tzinfo=dt.timezone.utc)


class OwnerWatch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = os.path.join(folder.name, 'a.db')

    def test_nothing_measured_is_never_green(self):
        self.assertEqual(owner_watch.gates(self.db, NOW), [])
        mine = [r for r in system_gates.rows(self.db, NOW) if r['part'] == 'owner_watch']
        self.assertEqual([r['ok'] for r in mine], [None] * 4)

    def test_a_result_counts_while_fresh_and_disappears_when_old(self):
        owner_watch.record('O2', '4', True, self.db, NOW)
        self.assertEqual(owner_watch.gates(self.db, NOW + dt.timedelta(hours=47)), [{'id': 'O2', 'now': '4', 'ok': True}])
        self.assertEqual(owner_watch.gates(self.db, NOW + dt.timedelta(hours=49)), [])
        self.assertEqual(owner_watch.gates(self.db, NOW - dt.timedelta(hours=1)), [])      # a clock from the future proves nothing
        with self.assertRaises(ValueError):
            owner_watch.record('O2', '4', None, self.db, NOW)

    def test_broken_saved_text_is_not_measured(self):
        import telegram_inbox
        for text in ('no json', '[1]', '{"O1": 5}', '{"O1": {"ok": true, "at": "x"}}', '{"O1": {"ok": true}}'):
            telegram_inbox.set_state(owner_watch.KEY, text, self.db)
            self.assertEqual(owner_watch.gates(self.db, NOW), [])

    def test_once_a_day_and_one_failure_hides_no_other(self):
        calls = []

        def broken(db, now):
            calls.append('O1')
            raise OSError('x')

        def fine(db, now):
            calls.append('O2')
            return '3', True
        with mock.patch.dict(owner_watch.MEASURES, {'O1': broken, 'O2': fine}, clear=True):
            owner_watch.run(self.db, NOW)
            owner_watch.run(self.db, NOW + dt.timedelta(minutes=20))
        self.assertEqual(calls, ['O1', 'O2', 'O1'])                                        # the failed one is tried again
        self.assertEqual([r['id'] for r in owner_watch.gates(self.db, NOW)], ['O2'])

    def test_evening_line_only_when_green_turned_red_and_only_once(self):
        owner_watch.record('O2', '9', False, self.db, NOW)
        self.assertEqual(owner_watch.evening_line(self.db, NOW), '')
        owner_watch.record('O2', '4', True, self.db, NOW)
        owner_watch.mark_reported(self.db, NOW)
        owner_watch.record('O2', '9', False, self.db, NOW)
        self.assertIn('(9)', owner_watch.evening_line(self.db, NOW))
        owner_watch.mark_reported(self.db, NOW)
        self.assertEqual(owner_watch.evening_line(self.db, NOW), '')

    def test_o1_counts_every_answer_and_one_wrong_answer_is_red(self):
        import json
        import telegram_inbox
        import telegram_selfcheck
        self.assertIsNone(owner_watch.answers(self.db, NOW))
        for right, ok in ((601, True), (600, False)):
            telegram_inbox.set_state(telegram_selfcheck.KEY, json.dumps({'asked': 601, 'right': right, 'at': NOW.isoformat()}), self.db)
            self.assertEqual(owner_watch.answers(self.db, NOW), (f'{right}/601', ok))
        self.assertIsNone(owner_watch.answers(self.db, NOW + dt.timedelta(days=3)))

    def test_o2_needs_a_whole_week_and_takes_the_fullest_day(self):
        import message_diet

        def sends(day, count):
            with message_diet.connect(self.db) as conn:
                conn.executemany("INSERT INTO message_sends(day,hash,kind) VALUES(?,?,'urgent')", [(day, f'{day}-{n}') for n in range(count)])
        sends('2026-12-27', 6)
        self.assertIsNone(owner_watch.messages(self.db, NOW))              # one day is no week
        sends('2026-12-21', 2)
        self.assertEqual(owner_watch.messages(self.db, NOW), ('roju ekkuva ante 6', True))
        sends('2026-12-28', 9)                                            # today is not over
        self.assertEqual(owner_watch.messages(self.db, NOW)[1], True)
        sends('2026-12-24', 7)
        self.assertEqual(owner_watch.messages(self.db, NOW), ('roju ekkuva ante 7', False))


class SelfCheckGuard(unittest.TestCase):
    def test_reading_the_own_name_is_allowed_and_every_way_out_stays_shut(self):
        import telegram_selfcheck
        guard = telegram_selfcheck.audit_guard('/tmp/box')
        guard('socket.gethostname', ())
        for event in ('socket.connect', 'socket.getaddrinfo', 'socket.__new__', 'subprocess.Popen', 'os.system'):
            with self.assertRaises(PermissionError):
                guard(event, ())


if __name__ == '__main__':
    unittest.main()
