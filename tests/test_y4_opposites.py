import datetime as dt
import os
import tempfile
import unittest

import brain_memory as memory

NOW = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


class OppositesTest(unittest.TestCase):
    def test_opposites_are_seen_and_other_things_are_not(self):
        opposite = [('Too few examples in the sheet', 'Too many examples, the sheet looks full'),
               ('title too long', 'title is too short'),
               ('Add a summary tab', 'Remove the summary tab'),
               ('Missing weekly review page', 'Drop the weekly review page'),
               ('How to use is too long', 'How to use needs more detail'),
               ('price too cheap for a kit', 'price too expensive for one kit'),
               ('The description needs more detail', 'The description is too long')]
        other = [('Too few examples', 'Too many colours'),
               ('title too long', 'description too short'),
               ('Missing personal-use license', 'Missing orientation'),
               ('Add a summary tab', 'Add a budget tab'),
               ('Too many tabs', 'Missing instructions tab'),
               ('No buyer is named', 'Buyer is named twice, remove one'),
               ('Example is thin', 'Missing concrete page or sheet count'),
               ('Remove the income promise', 'Add a clear buyer benefit'),
               ('Missing file format', 'Too many formats, choose one')]
        for pairs, want in ((opposite, True), (other, False)):
            for one, two in pairs:
                self.assertEqual((memory.against(one, two), memory.against(two, one)), (want, want), (one, two))

    def test_only_the_stronger_one_reaches_the_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, 'a.db')
            memory.learn('writer', 'budget sheet families', 'Too many examples in the sheet', 'council', '', db, NOW - dt.timedelta(days=80))
            for day in (3, 2, 1):
                memory.learn('writer', 'budget sheet families', 'Too few examples in the sheet', 'council', '', db, NOW - dt.timedelta(days=day))
            memory.learn('writer', 'budget sheet families', 'Missing instructions tab', 'council', '', db, NOW)
            found = [f['lesson'] for f in memory.recall('writer', 'budget sheet for families', db, NOW)]
            self.assertEqual(sorted(found), ['Missing instructions tab', 'Too few examples in the sheet'])


if __name__ == '__main__':
    unittest.main()
