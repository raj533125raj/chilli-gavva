"""memory_watch: a gate is green only with a fresh, measured result."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest

import memory_watch as watch
import system_gates

NOW = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)


class Gates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'agent_data.db')

    def test_nothing_measured_and_no_file_made(self):
        self.assertEqual(watch.gates(self.db, NOW), [])
        self.assertFalse(Path(self.db).exists())
        self.assertTrue(all(row['ok'] is None for row in system_gates.rows(self.db, NOW) if row['part'] == 'memory_watch'))

    def test_results_count_only_while_they_are_fresh(self):
        for gate, (name, days) in watch.GATES.items():
            watch.record(name, True, 'fine', self.db, NOW)
            at_limit = [r['id'] for r in watch.gates(self.db, NOW + dt.timedelta(days=days))]
            too_old = [r['id'] for r in watch.gates(self.db, NOW + dt.timedelta(days=days, minutes=1))]
            self.assertIn(gate, at_limit)
            self.assertNotIn(gate, too_old)
        self.assertEqual(watch.gates(self.db, NOW - dt.timedelta(days=1)), [])      # results from the future

    def test_a_bad_result_replaces_a_good_one(self):
        watch.record('newest_save_opens', True, 'avunu', self.db, NOW)
        watch.record('newest_save_opens', False, 'kaadu', self.db, NOW)
        self.assertEqual(watch.gates(self.db, NOW), [{'id': 'M2', 'now': 'kaadu', 'ok': False}])
        with self.assertRaises(ValueError):
            watch.record('git_growth', None, '?', self.db, NOW)


if __name__ == '__main__':
    unittest.main()
