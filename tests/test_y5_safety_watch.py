"""Y5: the four safety gates count only what was measured, and only while it is fresh."""
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import safety_watch
import system_gates

NOW = dt.datetime(2026, 12, 29, 12, tzinfo=dt.timezone.utc)


def ledger(folder, rows):
    Path(folder, 'robot-failure-state.json').write_text(json.dumps({'run_history': [
        {'id': str(number), 'stamp': (NOW - dt.timedelta(days=age)).timestamp(), 'ok': ok, 'fallback': False}
        for number, (age, ok) in enumerate(rows)]}))


class Gates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.db = folder.name, str(Path(folder.name) / 'x.db')
        patched = mock.patch.dict(os.environ, {'RUNNER_TEMP': folder.name})
        patched.start()
        self.addCleanup(patched.stop)

    def gate(self, key, now=NOW):
        return next((row for row in safety_watch.gates(self.db, now) if row['id'] == key), None)

    def test_nothing_is_measured_at_the_start(self):
        self.assertEqual(safety_watch.gates(self.db, NOW), [])
        self.assertEqual([row['ok'] for row in system_gates.rows(self.db, NOW) if row['part'] == 'safety_watch'], [None] * 4)
        self.assertFalse(Path(self.db).exists())

    def test_a_rehearsal_counts_only_while_it_is_fresh(self):
        for key, days in safety_watch.LIMITS.items():
            safety_watch.record(key, True, '9 lo 9', self.db, NOW)
            self.assertEqual(self.gate(key), {'id': key, 'now': '9 lo 9', 'ok': True})
            self.assertIsNone(self.gate(key, NOW + dt.timedelta(days=days, hours=1)))
            self.assertIsNone(self.gate(key, NOW - dt.timedelta(hours=1)))          # a clock that ran ahead proves nothing
            safety_watch.record(key, False, '9 lo 8', self.db, NOW)
            self.assertIs(self.gate(key)['ok'], False)
        with self.assertRaises(ValueError):
            safety_watch.record('S2', True, 'x', self.db, NOW)

    def test_a_week_without_failure_needs_the_whole_week(self):
        ledger(self.folder, [(1, True), (2, True)])
        self.assertIsNone(self.gate('S2'))
        ledger(self.folder, [(day + .1, True) for day in range(7)] + [(6.9, True)])
        self.assertEqual(self.gate('S2'), {'id': 'S2', 'now': '0 (8 runs)', 'ok': True})
        ledger(self.folder, [(.1, True), (6.9, True)])
        self.assertEqual(self.gate('S2'), {'id': 'S2', 'now': '5 rojulu runs levu', 'ok': False})
        ledger(self.folder, [(.1, False)])
        self.assertEqual(self.gate('S2'), {'id': 'S2', 'now': '1 fail', 'ok': False})
        Path(self.folder, 'robot-failure-state.json').write_text('{broken')
        self.assertIsNone(self.gate('S2'))


if __name__ == '__main__':
    unittest.main()
