"""Paths C and D: the parts leave the tree only when it is safe; a new history never loses a save and stops at every doubt."""
import unittest

import state_store as store
from tests.test_y1_database_release import World
from tools import memory_history, memory_light


class Light(World):
    def test_safe_only_with_proof(self):
        self.save(mode='git')
        self.assertGreaterEqual(len(memory_light.doubts(self.root, self.client)), 3)
        for _ in range(8):
            self.save()
        for row in self.api.rows:
            row['created_at'] = '2027-01-04T00:00:00Z'
        self.assertEqual(memory_light.doubts(self.root, self.client), ['there is no products archive of an earlier day in the release yet'])
        self.api.rows[0]['created_at'] = '2027-01-03T00:00:00Z'
        self.assertEqual(memory_light.doubts(self.root, self.client), [])
        self.fresh()
        memory_light.take_out(self.root)
        self.assertEqual(self.git('ls-files', store.ARCHIVE + '.parts'), '')
        self.assertEqual(self.back(), 'release')
        self.save()
        self.assertEqual(self.back(), 'release')
        self.assertEqual(self.pair(), (b'products 10', b'database 10'))
        self.lose('state-')
        self.assertTrue(any(line.startswith('state-') for line in memory_light.doubts(self.root, self.client)))


class NewHistory(unittest.TestCase):
    def test_both_ways_on_a_small_repository(self):
        found = memory_history.rehearse(say=lambda line: None)
        for name in ('save before', 'stops', 'way 2 save', 'late run is refused', 'way 1 save'):
            self.assertIs(found[name], True, name)
        self.assertLess(found['way 2 after'], found['before'] / 4)
        self.assertGreater(found['way 1, branches and tags too'], found['before'] / 2)      # pull request names hold it
        self.assertEqual(found['old saves in the backup'], 81)


if __name__ == '__main__':
    unittest.main()
