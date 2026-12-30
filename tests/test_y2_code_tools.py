"""Y2-F: the map and the doubles are read from the code itself."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import code_doubles, code_map


class Map(unittest.TestCase):
    def test_every_file_has_a_part_and_the_first_pattern_wins(self):
        for name, part in {'tests/test_x.py': 'Tests and code check', 'tools/ci_new.py': 'Tests and code check', 'state_store.py': 'Memory',
                           'tg_dbcare.py': 'Memory', 'tg_new.py': "Owner's phone", 'gumroad_new.py': 'Shop', 'builder_new.py': 'Products',
                           'tools/anything.py': 'Hand tools', 'anything.py': 'Small helpers'}.items():
            self.assertEqual(code_map.part_of(name), part, name)

    def test_the_steps_are_those_of_the_real_run(self):
        rows = code_map.steps()
        programs = {row[0]: row[1] for row in rows}
        self.assertGreater(len(rows), 40)
        self.assertEqual(programs['Run one agent cycle'], ['cloud_runner.py'])
        self.assertEqual(programs['Select current or last green code'], ['tools/last_green.py'])
        self.assertIn('scripts/db_crypt.py', programs['Save state'])

    def test_a_file_says_what_it_is_in_one_short_sentence(self):
        import ast
        for text, said in (('x.py \u2014 does a thing. And more.', 'does a thing'), ('B12-A: words: more', 'words'), ('Does ' + 'word ' * 60, None)):
            answer = code_map.purpose(ast.parse(f'"""{text}"""'))
            self.assertLessEqual(len(answer), 121)
            if said:
                self.assertEqual(answer, said)

    def test_every_part_has_its_page(self):
        pages = {path.name for path in (code_map.ROOT / code_map.PAGES).glob('*.md')}
        self.assertEqual(pages, {code_map.slug(part) + '.md' for part, _words, _patterns in code_map.PARTS})
        memory = (code_map.ROOT / code_map.PAGES / 'memory.md').read_text(encoding='utf-8')
        for word in ('## In numbers', '## When it works in a run', '`state_store.py`'):
            self.assertIn(word, memory)

    def test_the_drawn_map_names_every_part(self):
        text = (code_map.ROOT / code_map.MAP).read_text(encoding='utf-8')
        for part, _words, _patterns in code_map.PARTS:
            self.assertIn(f'<summary>{part}:', text)


ONE = 'def wide(text, size):\n    """Words."""\n    out = []\n    for part in text.split():\n        out.append(part[:size])\n    return out\n'
TWO = 'def other(a, b):\n    found = []\n    for x in a.split():\n        found.append(x[:b])\n    return found\n'
THREE = TWO.replace('a.split()', 'a.splitlines()')


class Doubles(unittest.TestCase):
    def test_same_steps_with_other_names_are_doubles(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {'one.py': ONE, 'two.py': TWO, 'three.py': THREE, 'broken.py': 'def ('}.items():
                Path(folder, name).write_text(text)
            subprocess.run(['git', 'init', '-q', folder], check=True)
            subprocess.run(['git', '-C', folder, 'add', '.'], check=True)
            rows = code_doubles.doubles(code_doubles.files(root=folder), folder)
        self.assertEqual([(saved, places) for saved, _name, _lines, places in rows], [(5, ['one.py:1', 'two.py:1'])])


if __name__ == '__main__':
    unittest.main()
