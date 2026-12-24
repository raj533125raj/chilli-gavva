"""V6-C-2: the proof of the short lane sees a miss when there is one."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import lane_proof as proof  # noqa: E402
import test_lanes as lanes  # noqa: E402


def row(*files):
    return {'files': list(files), 'folders': [], 'missing': [], 'blind': ''}


RECORD = {'form': lanes.FORM, 'tests': {'tests.test_a': row('a.py'), 'tests.test_b': row('b.py'), 'tests.test_c': row('c.py')}}
COST = {'tests.test_a': 60, 'tests.test_b': 120, 'tests.test_c': 180}


class Proof(unittest.TestCase):
    def look(self, *changes, named=()):
        return proof.look(list(changes), RECORD, COST, dict(named))

    def test_a_good_lane_has_no_miss(self):
        found = self.look(('M', 'a.py'), ('M', 'tests/test_a.py'), named={'tests.test_a': {'a'}})
        self.assertEqual((found['lane'], found['work'], found['own'], found['missed']), (1, 60, 1, []))

    def test_an_own_test_the_map_does_not_find_is_a_miss(self):
        found = self.look(('M', 'a.py'), ('M', 'tests/test_b.py'))
        self.assertEqual(found['missed'], [('tests.test_b', 'changed together with the code')])

    def test_a_test_that_imports_the_changed_file_but_stays_out_is_a_miss(self):
        found = self.look(('M', 'a.py'), named={'tests.test_c': {'a', 'os'}})
        self.assertEqual(found['missed'], [('tests.test_c', 'imports a')])

    def test_all_tests_is_never_a_miss(self):
        found = self.look(('M', 'requirements.txt'), ('M', 'tests/test_b.py'))
        self.assertEqual((found['lane'], found['work'], found['missed']), (3, 360, []))
        self.assertIn('core file', found['all'])

    def test_imports_inside_functions_count(self):
        self.assertEqual(proof.imports('import a.b\ndef f():\n    from c import d\n'), {'a', 'c'})


if __name__ == '__main__':
    unittest.main()
