"""Y2-E-3: the copied GitHub machine has four processors, little disk, right capital letters and GitHub's names; no secrets."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import ci_parity, test_github

LOOK = '''
import json, os, shutil
def opens(name):
    try:
        with open(name): return True
    except FileNotFoundError: return False
usage = shutil.disk_usage('.')
print(json.dumps([os.cpu_count(), usage.free, usage.total >= usage.used + usage.free, opens('Notes.txt'), opens('NOTES.TXT'), opens('sub/A.txt'), opens('Sub/A.txt'), opens('new.txt')]))
with open('new.txt', 'w') as out: out.write('x')
print(json.dumps(opens('new.txt')))
'''


class Machine(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        (self.home / 'repo/sub').mkdir(parents=True)
        (self.home / 'repo/Notes.txt').write_text('x')
        (self.home / 'repo/sub/A.txt').write_text('x')

    def look(self, env):
        done = subprocess.run([sys.executable, '-c', test_github.MACHINE + LOOK], cwd=self.home / 'repo', env=env, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.splitlines()

    def test_processors_disk_and_capital_letters(self):
        first, second = self.look({'Y2_GITHUB': str(self.home / 'repo')})
        cores, rest = first[1:].split(', ', 1)
        self.assertEqual(cores, '4')
        self.assertLessEqual(int(rest.split(',')[0]), test_github.FREE)
        self.assertTrue(rest.endswith('true, true, false, true, false, false]'), rest)
        self.assertEqual(second, 'true')

    def test_it_sleeps_without_its_name(self):
        plain = subprocess.run([sys.executable, '-c', 'import os; print(os.cpu_count())'], capture_output=True, text=True).stdout.strip()
        self.assertTrue(self.look({})[0].startswith(f'[{plain}, '))

    def test_the_names_are_those_of_a_real_step_and_hold_no_secret(self):
        env = test_github.names(self.home / 'work', self.home / 'repo')
        for name in ('GITHUB_REPOSITORY', 'GITHUB_OUTPUT', 'GITHUB_EVENT_NAME', 'GITHUB_SHA', 'GITHUB_WORKSPACE', 'RUNNER_OS', 'ImageOS'):
            self.assertIn(name, env)
        self.assertFalse([name for name in env if re.search('TOKEN|SECRET|KEY|PASSW', name)])
        self.assertNotIn('RUNNER_TEMP', env)
        self.assertEqual(test_github.written(self.home / 'work'), {})
        Path(env['GITHUB_OUTPUT']).write_text('safe=true\n')
        self.assertEqual(test_github.written(self.home / 'work'), {'output': 10})
        self.assertFalse(ci_parity.left_alone(self.home / 'work'))

    def test_the_parity_environment_wins_over_the_copied_names(self):
        env = ci_parity.like_github(self.home / 'work', self.home / 'repo', {'GITHUB_RUN_ID': '5', 'HOME': '/h'})
        self.assertEqual((env['GITHUB_RUN_ID'], env['HOME'], env['Y2_GITHUB']), ('5', '/h', str(self.home / 'repo')))


if __name__ == '__main__':
    unittest.main()
