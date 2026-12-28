import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import brain_better as better
import brain_watch
import improver
import workforce
from tools import brain_better_sim as sim

NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)


class BetterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, 'a.db')

    def feed(self, chance_with, chance_without, count=130, start=0):
        for n in range(start, start + count):
            used = bool(better.lines('writer', f'topic {n}', self.db, NOW))
            better.result(f'topic {n}', (n * 37 % 100) < 100 * (chance_with if used else chance_without), self.db)

    def test_off_means_off(self):
        better.offer('writer', 'Name every page of the file.', 'rejects', self.db, NOW)
        self.assertEqual((better.review(self.db, NOW), better.block('writer', 'x', self.db)), ([], ''))

    def trial(self):
        better.switch(True, self.db)
        self.assertTrue(better.offer('writer', 'Name every page of the file.', 'rejects', self.db, NOW))
        self.assertFalse(better.offer('writer', 'Name every  page of the file.', 'rejects', self.db, NOW))
        with mock.patch.object(better, 'gather'):
            self.assertEqual(better.review(self.db, NOW), [(1, 'trying')])

    def test_half_and_half_then_kept_then_forgotten(self):
        self.trial()
        used = [bool(better.lines('writer', f'topic {n}', self.db, NOW)) for n in range(200)]
        self.assertTrue(80 <= sum(used) <= 120)
        self.assertEqual(used[:20], [bool(better.lines('writer', f'topic {n}', self.db, NOW)) for n in range(20)])
        with mock.patch.object(better, 'gather'):
            self.feed(.9, .4)
            self.assertEqual(better.review(self.db, NOW), [(1, 'kept')])
            self.assertIn('unchanu', brain_watch.evening_line(self.db, NOW))
            brain_watch.mark_reported(self.db)
            self.assertEqual(better.line(self.db), '')
            self.feed(.4, .6, 200, 1000)                                       # it stopped helping
            self.assertEqual(better.review(self.db, NOW), [(1, 'dropped')])
        self.assertIn('teesesanu', better.line(self.db))
        self.assertEqual(better.lines('writer', 'topic 5000', self.db, NOW), [])

    def test_too_few_cases_decide_nothing(self):
        self.trial()
        self.feed(1, 0, 30)
        with mock.patch.object(better, 'gather'):
            self.assertEqual(better.review(self.db, NOW), [])

    def test_only_one_loop_at_a_time(self):
        champion = improver.get_active('draft', self.db)
        improver.add_variant('draft', 'Other {topic}', self.db)
        better.switch(True, self.db)
        always = mock.Mock(random=lambda: 0)
        self.assertEqual(improver.pick_for_trial('draft', always, self.db), champion)
        self.assertIsNone(improver.evolve('draft', self.db)); self.assertIsNone(improver.promote_if_better('draft', self.db))

    def test_the_daily_job_takes_in_all_ideas(self):
        better.switch(True, self.db)
        moved = better.review(self.db, NOW)
        self.assertEqual([state for _, state in moved], ['trying'] * better.AT_ONCE)

    def test_120_days(self):
        firms = [sim.firm(120, seed) for seed in range(8)]
        plain = [sim.firm(120, seed, loop=False)[0][-1] for seed in range(8)]
        self.assertTrue(all(f[0][-1] >= p - .02 for f, p in zip(firms, plain)))
        self.assertFalse(any(f[1][n] == 'kept' for f in firms for n in (2, 3, 6, 10)))


if __name__ == '__main__':
    unittest.main()
