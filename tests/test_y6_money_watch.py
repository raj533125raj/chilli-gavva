"""Y6-0: the four shop gates count only fresh, whole, measured results."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import money_watch
import system_gates

NOW = dt.datetime(2026, 12, 29, 9, tzinfo=dt.timezone.utc)


class Gates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name) / 'agent_data.db')

    def seen(self, days=0):
        return {row['id']: row['ok'] for row in money_watch.gates(self.db, NOW + dt.timedelta(days=days))}

    def test_nothing_measured_is_not_a_gate(self):
        self.assertEqual(money_watch.gates(self.db, NOW), [])
        rows = [r for r in system_gates.rows(self.db, NOW) if r['part'] == 'money_watch']
        self.assertEqual([r['ok'] for r in rows], [None] * 4)

    def test_only_a_whole_and_fresh_result_is_good(self):
        money_watch.save('G1', 40, 40, self.db, NOW)
        money_watch.save('G2', 25, 26, self.db, NOW)
        money_watch.save('G3', 13, 13, self.db, NOW)      # fewer than 14 days seen: not good
        self.assertEqual(self.seen(), {'G1': True, 'G2': False, 'G3': False})
        self.assertEqual(self.seen(days=3), {'G1': True})
        self.assertEqual(self.seen(days=7), {})
        self.assertRaises(ValueError, money_watch.save, 'G1', 41, 40, self.db, NOW)

    def test_a_fallen_gate_is_told_once(self):
        import gumroad_autolist as auto
        money_watch.save('G2', 26, 26, self.db, NOW)
        auto.put(money_watch.KEY + 'told', {'G2': 'good'}, self.db)
        self.assertEqual(money_watch.evening_line(self.db, NOW), '')
        money_watch.save('G2', 24, 26, self.db, NOW)
        self.assertIn('G2 2', money_watch.evening_line(self.db, NOW))
        auto.put(money_watch.KEY + 'told', {'G2': 'bad'}, self.db)
        self.assertEqual(money_watch.evening_line(self.db, NOW), '')


if __name__ == '__main__':
    unittest.main()
