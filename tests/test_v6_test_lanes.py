"""V6-C-1: the right tests for each change."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import test_lanes as lanes  # noqa: E402


def row(files=(), folders=(), missing=(), blind=''):
    return {'files': list(files), 'folders': list(folders), 'missing': list(missing), 'blind': blind}


TESTS = ['tests.test_a', 'tests.test_b', 'tests.test_c', 'tests.test_secret_guard']
MAP = {'form': lanes.FORM, 'tests': {
    'tests.test_a': row(['a.py', 'tests/test_a.py'], missing=['later_module']),
    'tests.test_b': row(['b.py', 'specs/one.json', 'tests/test_b.py'], ['specs']),
    'tests.test_c': row(['tests/test_c.py'], blind='git'),
    'tests.test_secret_guard': row(['tests/test_secret_guard.py'])}}


class Choice(unittest.TestCase):
    def picked(self, *changes, tests=TESTS):
        found, _why = lanes.lane(list(changes), MAP, tests)
        return None if found is None else sorted(name[len('tests.test_'):] for name in found)

    def test_only_tests_that_opened_the_file_the_blind_ones_and_the_guards(self):
        self.assertEqual(self.picked(('M', 'a.py')), ['a', 'c', 'secret_guard'])
        self.assertEqual(self.picked(('M', 'specs/one.json')), ['b', 'c', 'secret_guard'])
        self.assertEqual(self.picked(('M', 'docs/nobody-reads-this.md')), ['c', 'secret_guard'])
        self.assertEqual(self.picked(('M', 'tests/test_a.py')), ['a', 'c', 'secret_guard'])

    def test_new_and_deleted_files(self):
        self.assertEqual(self.picked(('A', 'specs/two.json')), ['b', 'c', 'secret_guard'])          # b lists the folder
        self.assertEqual(self.picked(('A', 'specs/deep/two.json')), ['b', 'c', 'secret_guard'])
        self.assertEqual(self.picked(('A', 'later_module.py')), ['a', 'c', 'secret_guard'])         # a looked for it
        self.assertEqual(self.picked(('D', 'b.py')), ['b', 'c', 'secret_guard'])
        self.assertEqual(self.picked(('A', 'tests/test_new.py'), tests=TESTS + ['tests.test_new']), ['c', 'new', 'secret_guard'])

    def test_anything_unclear_means_all_tests(self):
        for path in ('requirements.txt', 'tests/listing_fixtures.py', 'tools/run_tests_chunked.py', '.github/workflows/agent.yml', 'test_cache.py'):
            self.assertIsNone(self.picked(('M', path)), path)
        self.assertIsNone(self.picked(('T', 'a.py')))
        for broken in (None, {}, {'form': 0, 'tests': MAP['tests']}, {'form': lanes.FORM, 'tests': {}}):
            self.assertIsNone(lanes.lane([('M', 'a.py')], broken, TESTS)[0])

    def test_the_robots_own_state_wakes_no_test(self):
        self.assertEqual(self.picked(('M', 'agent_data.db.enc'), ('M', 'web/data/status.json')), ['c', 'secret_guard'])


class Folders(unittest.TestCase):
    def test_a_new_file_wakes_only_those_who_looked_for_such_names(self):
        builders = ['.//(?s:builder_[^/]*\\.py)\\Z']
        self.assertTrue(lanes.noticed('builder_new.py', builders))
        self.assertFalse(lanes.noticed('partners.py', builders))
        self.assertFalse(lanes.noticed('docs/builder_new.py', builders))
        self.assertTrue(lanes.noticed('partners.py', ['.']))
        self.assertTrue(lanes.noticed('docs/deep/one.md', ['docs']))
        self.assertFalse(lanes.noticed('docs2/one.md', ['docs']))
        search = ['.//', 'docs//', './/(?s:.*\\.md)\\Z', 'docs//(?s:.*\\.md)\\Z']      # Path.rglob("*.md")
        self.assertTrue(lanes.noticed('docs/one.md', search))
        self.assertFalse(lanes.noticed('docs/one.txt', search))
        self.assertTrue(lanes.noticed('fresh/one.md', search))                         # a folder that was not there before

    def test_the_recorder_writes_the_names_that_were_looked_for(self):
        with tempfile.TemporaryDirectory() as folder:
            root, out = Path(folder).resolve() / 'repo', Path(folder).resolve() / 'touch'
            (root / 'deep').mkdir(parents=True)
            (root.parent / 'sitecustomize.py').write_text(lanes.RECORDER)
            for name in ('a.txt', 'b.md', 'deep/c.md'):
                (root / name).write_text('x')
            (root / 'main.py').write_text(
                'import glob, os, sys\nfrom pathlib import Path\nkind = sys.argv[1]\n'
                'if kind == "path": found = [p.name for p in Path(".").glob("*.txt")]\n'
                'if kind == "glob": found = glob.glob("*.txt")\n'
                'if kind == "deep": found = [p.name for p in Path(".").rglob("*.md")]\n'
                'if kind == "all": found = [p.name for p in Path(".").iterdir()]\nprint(sorted(found))\n')
            seen = {}
            for kind in ('path', 'glob', 'deep', 'all'):
                env = {'PATH': os.environ.get('PATH', ''), 'PYTHONPATH': str(root.parent), 'PYTHONDONTWRITEBYTECODE': '1',
                       'V6_TOUCH_FILE': str(out) + kind, 'V6_TOUCH_ROOT': str(root)}
                done = subprocess.run([sys.executable, 'main.py', kind], cwd=root, env=env, check=True, timeout=30, capture_output=True, text=True)
                self.assertTrue(done.stdout.startswith('['))
                folders = lanes.read_record(str(out) + kind)['folders']
                seen[kind] = [lanes.noticed(name, folders) for name in ('new.txt', 'new.md', 'deep/new.md', 'deep/new.txt', 'other/new.md')]
            self.assertEqual(seen['path'], [True, False, False, False, False])
            self.assertEqual(seen['glob'], [True, False, False, False, False])
            self.assertEqual(seen['deep'], [False, True, True, False, True])
            self.assertEqual(seen['all'], [True] * 5)


class Recorder(unittest.TestCase):
    def test_a_real_process_and_its_child_are_written_down(self):
        with tempfile.TemporaryDirectory() as folder:
            root, watch, out = Path(folder).resolve() / 'repo', Path(folder).resolve() / 'watch', Path(folder).resolve() / 'touch'
            (root / 'texts').mkdir(parents=True)
            watch.mkdir()
            (watch / 'sitecustomize.py').write_text(lanes.RECORDER)
            (root / 'used.py').write_text('import os\nopen(os.path.join("texts", "one.txt")).read()\n')
            (root / 'child.py').write_text('open("texts/two.txt").read()\n')
            for name in ('one', 'two', 'three'):
                (root / 'texts' / f'{name}.txt').write_text(name)
            (root / 'main.py').write_text(
                'import os, subprocess, sys\nimport used\ntry:\n    import not_there_yet\nexcept ImportError:\n    pass\n'
                'os.listdir("texts")\nsubprocess.run([sys.executable, "child.py"], check=True)\n')
            env = {'PATH': os.environ.get('PATH', ''), 'PYTHONPATH': f'{watch}{os.pathsep}{root}',
                   'V6_TOUCH_FILE': str(out), 'V6_TOUCH_ROOT': str(root)}
            subprocess.run([sys.executable, 'main.py'], cwd=root, env=env, check=True, timeout=30)
            found = lanes.read_record(out)
            self.assertEqual(found['files'],
                             ['child.py', 'main.py', 'texts/one.txt', 'texts/two.txt', 'used.py'])
            self.assertEqual((found['folders'], found['blind']), (['texts'], ''))
            self.assertIn('not_there_yet', found['missing'])
            # A child that got a clean environment is not seen: this test is then always run.
            (root / 'main.py').write_text('import subprocess, sys\nsubprocess.run([sys.executable, "child.py"], env={}, check=True)\n')
            subprocess.run([sys.executable, 'main.py'], cwd=root, env=env, check=True, timeout=30)
            self.assertTrue(lanes.read_record(out)['blind'].startswith('python'))
        self.assertTrue(lanes.read_record(Path(folder) / 'none')['blind'])


class Night(unittest.TestCase):
    """The night records the map, the day runs only the lane: played in a small repository of its own."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'repo'
        self.map = self.root.parent / 'map.json'
        for name in ('tools/run_tests_chunked.py', 'tools/test_lanes.py', 'tools/test_net.py', 'tools/test_github.py', 'atomic_state.py'):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)
        for letter in 'ab':
            self.write(f'{letter}.py', 'VALUE = 1\n')
            self.write(f'tests/test_{letter}.py', f'import unittest\nimport {letter}\nclass T(unittest.TestCase):\n'
                                                  f'    def test_value(self):\n        self.assertEqual({letter}.VALUE, 1)\n')
        self.git('init', '-q')
        self.commit()

    def write(self, name, text):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text)

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=x', '-c', 'user.email=name@example.com', *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'x')
        return self.git('rev-parse', 'HEAD')

    def play(self, *args):
        env = {'PATH': os.environ.get('PATH', ''), 'TMPDIR': str(self.root.parent), 'PYTHONDONTWRITEBYTECODE': '1'}
        done = subprocess.run([sys.executable, 'tools/run_tests_chunked.py', '--jobs', '1', *args], cwd=self.root, env=env, capture_output=True, text=True, timeout=60)
        return done.returncode, done.stdout + done.stderr

    def test_a_map_then_a_lane(self):
        code, text = self.play('--record', str(self.map))
        self.assertEqual(code, 0, text)
        found = json.loads(self.map.read_text())
        self.assertEqual(found['sha'], self.git('rev-parse', 'HEAD'))
        self.assertIn('a.py', found['tests']['tests.test_a']['files'])
        self.assertNotIn('b.py', found['tests']['tests.test_a']['files'])
        self.write('a.py', 'VALUE = 2\n')
        self.commit()
        code, text = self.play('--lane', str(self.map))
        self.assertEqual(code, 1)
        self.assertIn('Total tests run: 1 ', text)
        self.assertIn('FAIL: test_value (tests.test_a.T', text)
        before = self.map.read_text()
        self.assertEqual(self.play('--record', str(self.map))[0], 1)       # a red night leaves the last good map alone
        self.assertEqual(self.map.read_text(), before)
        self.map.write_text('{"sha": "0000"}')
        self.assertIn('Total tests run: 2 ', self.play('--lane', str(self.map))[1])


if __name__ == '__main__':
    unittest.main()
