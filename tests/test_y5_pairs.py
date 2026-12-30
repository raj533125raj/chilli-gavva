"""Y5 list: two failures at once. The plan is the same every time, both ways are in it, and one real pair is played."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import safety_pairs


class Pairs(unittest.TestCase):
    def test_the_plan(self):
        first = safety_pairs.pairs(200, 1)
        self.assertEqual(first, safety_pairs.pairs(200, 1))
        self.assertEqual(len(first), 200)
        self.assertEqual(len({case['when'] if isinstance(case, dict) else case[-1] for case in first}), 2)

    def test_the_table_names_what_is_bad(self):
        good = {'one': ['Save state', 'fails'], 'two': ['Open the database', 'half'], 'when': 'same run', 'used': [True, True], 'problems': [], 'back': 1}
        text = safety_pairs.table([good, dict(good, problems=['a press is lost'], back=None)])
        self.assertIn('1 of 2 random pairs end well', text)
        self.assertIn('a press is lost', text)


if __name__ == '__main__':
    unittest.main()
