"""Y2-G-1: the seven rules of tools/code_rules.py, asked before every push, and the rules themselves on a small made-up robot."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import code_rules as rules

# How many things stood on the list when the six branches Y1-Y6 were put together (30 December 2026). These numbers may only go down.
MOST = {'nobody uses it': 14, 'table without a limit': 182, 'long file': 5, 'long function': 35,
        'one command, two files': 5, 'step without a time limit': 69, 'test without the robot': 0}


class TheRobot(unittest.TestCase):
    def test_nothing_new_breaks_a_rule(self):
        now, allowed = rules.found(), json.loads((rules.ROOT / rules.LIST).read_text())
        words = [f'{rule}: {place} {value}\n    {rules.RULES[rule]}' for rule, place, value in rules.new(now, allowed)]
        self.assertFalse(words, '\n' + '\n'.join(words) + '\n(see tools/code_rules.py)')

    def test_the_list_never_grows(self):
        allowed = json.loads((rules.ROOT / rules.LIST).read_text())
        self.assertEqual(set(allowed), set(MOST))
        for rule, places in allowed.items():
            self.assertLessEqual(len(places), MOST[rule], rule)


class ASmallRobot(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('.github/workflows/run.yml', 'jobs:\n  go:\n    timeout-minutes: 9\n    steps:\n      - name: Start\n        timeout-minutes: 2\n        run: python start.py\n')
        self.write('start.py', 'import helper\n')
        self.write('helper.py', 'X = 1\n')
        self.write('tests/test_helper.py', 'import helper\n')

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def broken(self):
        return {rule: places for rule, places in rules.found(self.root).items() if places}

    def test_a_clean_robot_breaks_nothing(self):
        self.assertEqual(self.broken(), {})

    def test_a_file_nobody_uses(self):
        self.write('alone.py', 'import friend\n')
        self.write('friend.py', '')
        self.write('tg_found_by_name.py', '')
        self.write('part_one.py', '')
        self.write('helper.py', "import importlib\nimportlib.import_module('part_' + 'one')\n")
        self.assertEqual(self.broken(), {'nobody uses it': {'alone.py': '', 'friend.py': ''}})

    def test_a_table_that_only_grows(self):
        self.write('helper.py', 'A = "CREATE TABLE IF NOT EXISTS notes(x)"\nB = "INSERT INTO notes VALUES(1)"\n')
        self.assertEqual(self.broken(), {'table without a limit': {'notes': 'helper.py'}})
        self.write('start.py', 'import helper\nC = "DELETE FROM notes WHERE x<1"\n')
        self.assertEqual(self.broken(), {})
        self.write('start.py', 'import helper, db_maintenance\n')
        self.write('db_maintenance.py', 'DEFAULT_LOG_RULES: tuple = (\n    ("notes", "ts"),\n)\n')
        self.assertEqual(self.broken(), {})

    def test_long_files_and_functions_with_their_numbers(self):
        self.write('helper.py', 'class A:\n    def long(self):\n' + '        x = 1\n' * 150 + '\ndef short():\n' + '    x = 1\n' * 149)
        self.assertEqual(self.broken(), {'long function': {'helper.py: A.long': 151}})
        self.write('helper.py', 'x = 1\n' * 1501)
        self.assertEqual(self.broken(), {'long file': {'helper.py': 1501}})

    def test_one_command_in_two_files(self):
        self.write('tg_a.py', "COMMANDS = [{'cmd': '/go'}, {'cmd': '/a'}]\n")
        self.write('tg_b.py', "COMMANDS = [{'cmd': ' /GO '}]\n")
        self.assertEqual(self.broken(), {'one command, two files': {'/go': 'tg_a.py + tg_b.py'}})

    def test_a_step_without_a_limit(self):
        path = self.root / '.github/workflows/run.yml'
        path.write_text(path.read_text() + '      - uses: actions/cache@v5\n        with:\n          path: x\n  other:\n    steps:\n      - run: echo hello\n')
        self.assertEqual(self.broken(), {'step without a time limit': {'run.yml: go: actions/cache@v5': '', 'run.yml: other: a step without a name': ''}})

    def test_a_test_that_tests_nothing_of_ours(self):
        self.write('tests/test_other.py', 'import unittest\nprint(1 + 1)\n')
        self.assertEqual(self.broken(), {'test without the robot': {'tests/test_other.py': ''}})

    def test_the_list_only_gets_shorter(self):
        allowed = {'long file': {'a.py': 1600, 'b.py': 1700, 'c.py': 1800}}
        now = {'long file': {'a.py': 1550, 'b.py': 1701, 'd.py': 1502}}
        self.assertEqual(rules.new(now, allowed), [('long file', 'b.py', 1701), ('long file', 'd.py', 1502)])
        self.assertEqual(rules.shorter(now, allowed), {'long file': {'a.py': 1550, 'b.py': 1700}})


if __name__ == '__main__':
    unittest.main()
