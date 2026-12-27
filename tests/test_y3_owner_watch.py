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


if __name__ == '__main__':
    unittest.main()
