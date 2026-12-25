"""code_watch: a number counts only when it is fresh, and a missing number is never a good one."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

import code_watch as watch
import system_gates

NOW = datetime(2027, 1, 20, 6, 0, tzinfo=timezone.utc)


class Gates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'robot.db')

    def rows(self, now=NOW):
        return {row['id']: row for row in watch.gates(self.db, now)}

    def test_nothing_is_measured_at_the_start(self):
        self.assertEqual(watch.gates(self.db, NOW), [])
        self.assertEqual({r['ok'] for r in system_gates.rows(self.db, NOW) if r['part'] == 'code_watch'}, {None})
        self.assertEqual(watch.evening_line(self.db, NOW), '')

    def test_limits_and_edges(self):
        for value, good in ((14.9, True), (15, False)):
            watch.record('C1', value, self.db, NOW + timedelta(seconds=value))
            self.assertIs(self.rows(NOW + timedelta(minutes=1))['C1']['ok'], good)
        watch.record('C2', 10, self.db, NOW)
        self.assertTrue(self.rows()['C2']['ok'])
        watch.record('C2', 61, self.db, NOW - timedelta(days=3))
        self.assertFalse(self.rows()['C2']['ok'])                       # the longest silence of the week decides
        self.assertTrue(self.rows(NOW + timedelta(days=5))['C2']['ok'])  # and leaves with its week

    def test_one_slow_run_decides_nothing_and_four_runs_are_too_few(self):
        for number, minutes in enumerate((3, 3.2, 3.4, 9)):
            watch.record('C3', minutes, self.db, NOW - timedelta(hours=number))
        self.assertNotIn('C3', self.rows())
        watch.record('C3', 3.1, self.db, NOW - timedelta(hours=9))
        self.assertTrue(self.rows()['C3']['ok'])
        self.assertNotIn('C3', self.rows(NOW + timedelta(days=4)))

    def test_fourteen_nights_without_a_gap(self):
        for back in range(14):
            watch.record('C4', 0, self.db, NOW - timedelta(days=back))
            watch.record('C4', 0, self.db, NOW - timedelta(days=back))   # a repeated night counts once
            self.assertIs(self.rows()['C4']['ok'], back == 13)
        watch.record('C4', 1, self.db, NOW - timedelta(days=5), name='tests.test_x')
        self.assertEqual((self.rows()['C4']['now'], self.rows()['C4']['ok']), ('5 rojulu 0', False))
        self.assertNotIn('C4', self.rows(NOW + timedelta(days=3)))

    def test_a_missing_night_breaks_the_row(self):
        for back in list(range(6)) + list(range(7, 16)):
            watch.record('C4', 0, self.db, NOW - timedelta(days=back))
        self.assertEqual(self.rows()['C4']['now'], '6 rojulu 0')

    def test_only_real_numbers_are_kept_and_the_list_stays_short(self):
        for bad in (None, '3', True, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                watch.record('C1', bad, self.db, NOW)
        with self.assertRaises(ValueError):
            watch.record('M1', 3, self.db, NOW)
        for number in range(25):
            watch.record('C1', 5, self.db, NOW + timedelta(minutes=number))
        self.assertEqual(len(watch._load(self.db)['C1']), watch.RULES['C1'][2])


if __name__ == '__main__':
    unittest.main()
