"""Y5 list: a run dies in the middle. The judge sees every kind of harm; the table counts only real deaths."""
import collections
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import safety_deaths as deaths


def look(**other):
    return dict({'live': collections.Counter({'Planner': 1}), 'prices': {'Planner': 200}, 'unknown': [], 'drafts': 0, 'bare': [], 'sales': {'s1'},
                 'pins': collections.Counter({('Planner', 'x'): 1})}, **other)


class Judge(unittest.TestCase):
    def test_every_harm_is_seen(self):
        self.assertEqual(deaths.judge(look(), look(), ['s1']), [])
        for change, word in (({'live': collections.Counter({'Planner': 2})}, 'twice in the shop'), ({'unknown': ['Planner']}, 'does not know'), ({'prices': {'Planner': 1}}, 'other price'),
                             ({'bare': ['Planner']}, 'without pictures'), ({'sales': set()}, 'sale lost'), ({'pins': collections.Counter({('Planner', 'x'): 2})}, 'posted twice'),
                             ({'drafts': 1}, 'half-made'), ({'live': collections.Counter()}, 'fewer')):
            found = deaths.judge(look(**change), look(), ['s1'])
            self.assertEqual(len(found), 1, change)
            self.assertIn(word, found[0])

    def test_only_deaths_count(self):
        row = {'at': 'POST x', 'after': True, 'died': True, 'problems': []}
        self.assertIn(': 1 deaths (1 of them', deaths.table([row, dict(row, died=False)], {}))


if __name__ == '__main__':
    unittest.main()
