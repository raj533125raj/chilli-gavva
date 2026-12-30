"""Y2-D-1: the tool that changes one small thing at a time makes real, different, always the same changes."""
import ast
import unittest

from tools import test_mutants as tool

CODE = '''"""\u0c24\u0c46\u0c32\u0c41\u0c17\u0c41 first line."""
LIMIT = 3


def may_sell(price, day, held):
    if not price:   # < not a sign
        return False
    if day in held and price > 5:
        raise ValueError('\u0c27\u0c30 > 5')
    return price <= LIMIT or day == 'sunday'


if __name__ == '__main__':
    may_sell(1, 2, [])
'''


class Changes(unittest.TestCase):
    def test_every_kind_is_found_and_each_change_is_one_small_thing(self):
        rows = tool.changes(CODE)
        self.assertEqual({row[1] for row in rows}, {'comparison turned', 'one more', 'and / or', 'forgot a not', 'guard removed', 'other answer'})
        texts = {tool.changed(CODE, row) for row in rows}
        self.assertEqual(len(texts), len(rows))
        for text in texts:
            ast.parse(text)
            different = [new for old, new in zip(CODE.splitlines(), text.splitlines()) if old != new]
            self.assertEqual(len(different), 1)
        joined = '\n'.join(texts)
        for words in ('LIMIT = 4', 'if price:', 'if False:', 'day not in held', 'price >= 5', 'price > 6', 'price < LIMIT',
                      "day != 'sunday'", 'or price > 5', 'LIMIT and day', 'return True'):
            self.assertIn(words, joined)
        self.assertNotIn("__name__ != '__main__'", joined)

    def test_the_choice_is_always_the_same_and_the_next_ones_are_new(self):
        first = tool.choose('shop', CODE, 5)
        self.assertEqual(first, tool.choose('shop', CODE, 5))
        self.assertEqual(len({row[1] for row in first}), 5)
        self.assertFalse(set(first) & set(tool.choose('shop', CODE, 5, 5)))

    def test_only_green_tests_of_the_line_count_and_the_nearest_go_first(self):
        covered = {'test_far': {'code': 0, 'seconds': 1, 'lines': {'shop': [7]}}, 'test_near': {'code': 0, 'seconds': 4, 'lines': {'shop': [7]}},
                   'test_red': {'code': 1, 'seconds': 1, 'lines': {'shop': [7]}}, 'test_other': {'code': 0, 'seconds': 1, 'lines': {'shop': [8]}}}
        self.assertEqual(tool.nearest('shop', 7, covered, {'test_near': 'import shop', 'test_far': 'import workshop'}),
                         [('test_near', 4), ('test_far', 1)])

    def test_the_table_adds_up(self):
        text = tool.table({'a': {'file': 'shop', 'by': 'test_x'}, 'b': {'file': 'shop', 'by': None}, 'c': {'file': 'bank', 'by': 'test_y'}})
        self.assertIn('| shop.py | 2 | 1 | 1 |', text)
        self.assertIn('| **together** | **3** | **2** | **1** |', text)

    def test_the_important_files_are_there(self):
        both = list(tool.FILES) + list(tool.SECOND)
        self.assertEqual(len(both), len(set(both)))
        self.assertEqual([name for name in both if not (tool.ROOT / (name + '.py')).is_file()], [])


if __name__ == '__main__':
    unittest.main()
