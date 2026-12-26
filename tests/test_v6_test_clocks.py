"""V6-D-1: the clock tool finds a test that depends on the hour or on the order, and leaves a good one alone."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = '''import datetime as dt, sqlite3, subprocess, sys, time, unittest
SEEN = []
LOADED = dt.datetime.now(dt.timezone.utc)
class Good(unittest.TestCase):
    def test_same_moment_everywhere(self):
        child = float(subprocess.check_output([sys.executable, '-c', 'import time; print(time.time())']))
        self.assertLess(abs(child - time.time()), 60)
        year = sqlite3.connect(':memory:').execute("SELECT strftime('%Y-%m-%d %H', 'now')").fetchone()[0]
        self.assertIn(year, {(dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=s)).strftime('%Y-%m-%d %H') for s in (0, 30)})
    def test_loaded_on_the_same_day(self):
        self.assertLess(abs((dt.datetime.now(dt.timezone.utc) - LOADED).total_seconds()), 60)
class Bad(unittest.TestCase):
    def test_a_first(self):
        SEEN.append(1)
    def test_b_needs_the_first(self):
        self.assertTrue(SEEN)
        SEEN.clear()
    def test_c_not_in_february(self):
        self.assertNotEqual(dt.date.today().month, 2, 'February')
'''


@unittest.skipUnless(shutil.which('cc'), 'no C compiler on this machine')
class Clocks(unittest.TestCase):
    def test_finds_what_depends_on_the_hour_or_the_order(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / 'tools').mkdir()
            (home / 'tests').mkdir()
            for name in ('test_clocks.py', 'test_net.py'):
                shutil.copy(ROOT / 'tools' / name, home / 'tools')
            (home / 'tests' / 'test_sample.py').write_text(SAMPLE)
            out = home / 'out.json'
            done = subprocess.run([sys.executable, 'tools/test_clocks.py', '--out', str(out), '--table', str(home / 'table.md')], cwd=home,
                                  env=dict(os.environ, TZ='UTC'), capture_output=True, text=True, timeout=120)
            row = json.loads(out.read_text())['tests.test_sample']
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertNotIn('left_out', row)
            found = {(test.split('.')[-1], label) for test, label, _why in row['differs']}
            self.assertEqual({label for name, label in found if name == 'test_c_not_in_february'}, {'28 February', '29 February', 'end of 29 February in India'})
            self.assertTrue(any(label.startswith('order') for name, label in found if name == 'test_b_needs_the_first'))
            self.assertFalse([name for name, _label in found if name in ('test_same_moment_everywhere', 'test_loaded_on_the_same_day')])
            self.assertIn('28 February, 29 February, end of 29 February in India', (home / 'table.md').read_text())


if __name__ == '__main__':
    unittest.main()
