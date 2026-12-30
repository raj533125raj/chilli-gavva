"""Y2-C-2: finished image tools are copied from the store; anything strange takes the normal way."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

from tools import ci_install

NEED = 'Pillow==11.3.0'


class Store(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.store, self.site, self.archives = self.temp / 'store', self.temp / 'site', self.temp / 'archives'
        (self.site / 'PIL').mkdir(parents=True)
        (self.site / 'PIL/Image.py').write_text('picture code')
        (self.site / 'pillow-11.3.0.dist-info').mkdir()
        (self.site / 'pillow-11.3.0.dist-info/METADATA').write_text('Version: 11.3.0')
        self.archives.mkdir()
        (self.temp / 'need.txt').write_text(NEED + '\n')
        self.installed, self.calls, self.version, self.output = set(), [], '11.3.0', self.temp / 'output'
        files = [Path('PIL/Image.py'), Path('pillow-11.3.0.dist-info/METADATA'), Path('PIL/__pycache__/Image.pyc'), Path('../../bin/tool')]
        for name, value in (('check_dpkg_installed', lambda name: name in self.installed), ('archives', lambda: set(self.archives.glob('*.deb')))):
            self.enterContext(mock.patch.object(ci_install, name, value))
        self.enterContext(mock.patch('importlib.metadata.distribution', lambda name: types.SimpleNamespace(files=files)))
        self.enterContext(mock.patch.object(ci_install.sysconfig, 'get_path', lambda name: str(self.site)))
        self.enterContext(mock.patch.dict(os.environ, {'GITHUB_OUTPUT': str(self.output)}))

    def runner(self, command, **_kwargs):
        self.calls.append(command)
        if command[:3] == ['sudo', 'dpkg', '-i'] and self.dpkg_works:
            self.installed.update(ci_install.PACKAGES)
        return types.SimpleNamespace(returncode=0, stdout=self.version + '\n')
    dpkg_works = True

    def normal(self, **_kwargs):
        self.calls.append('normal')
        for name in ci_install.PACKAGES:
            (self.archives / f'{name}_1.deb').write_bytes(name.encode())
        self.installed.update(ci_install.PACKAGES)
        return 0

    def run_it(self, fresh=True):
        """One run on a new machine (fresh) with the same store."""
        self.calls.clear()
        self.output.write_text('')
        if fresh:
            self.installed.clear()
            for path in self.archives.glob('*.deb'):
                path.unlink()
        real = ci_install.from_store
        checker = lambda name: name in self.installed
        with mock.patch.object(ci_install, 'from_store', lambda store, need: real(store, need, self.runner, checker, self.site)):
            rc = ci_install.install_with_store(self.store, self.temp / 'need.txt', normal=self.normal, log_func=lambda text: None)
        return rc, 'normal' in self.calls, self.output.read_text()

    def test_first_run_fills_the_store_and_the_second_only_copies(self):
        self.assertEqual(self.run_it(), (0, True, 'store=new\n'))
        self.assertEqual(sorted(p.name for p in (self.store / 'debs').iterdir()), ['fonts-urw-base35_1.deb', 'poppler-utils_1.deb'])
        self.assertFalse((self.store / 'site/PIL/__pycache__').exists())
        (self.site / 'PIL/Image.py').unlink()
        self.assertEqual(self.run_it(), (0, False, ''))
        self.assertEqual((self.site / 'PIL/Image.py').read_text(), 'picture code')
        dpkg = next(call for call in self.calls if call[:2] == ['sudo', 'dpkg'])
        self.assertEqual([Path(name).name for name in dpkg[3:]], ['fonts-urw-base35_1.deb', 'poppler-utils_1.deb'])
        self.assertFalse(any('apt-get' in call for call in self.calls))

    def test_a_changed_file_another_system_or_another_version_takes_the_normal_way(self):
        self.run_it()
        (self.store / 'debs/poppler-utils_1.deb').write_bytes(b'something else')
        self.assertEqual(self.run_it(), (0, True, 'store=new\n'))
        (self.store / 'site/extra.py').write_text('not from us')
        self.assertTrue(self.run_it()[1])
        with mock.patch.object(ci_install, 'system', return_value='a newer Ubuntu'):
            self.assertTrue(self.run_it()[1])
        (self.temp / 'need.txt').write_text('Pillow==12.0.0\n')
        self.assertTrue(self.run_it()[1])
        (self.store / 'made.json').write_text('{"system": ')
        self.assertTrue(self.run_it()[1])

    def test_nothing_is_believed_that_does_not_start(self):
        self.run_it()
        self.dpkg_works = False
        self.assertTrue(self.run_it()[1])
        self.dpkg_works, self.version = True, '10.0.0'
        self.assertTrue(self.run_it()[1])

    def test_a_store_without_all_parts_is_not_kept(self):
        def nothing(**_kwargs):
            self.installed.update(ci_install.PACKAGES)
            return 0
        self.normal = nothing
        self.assertEqual(self.run_it(), (0, False, ''))
        self.assertFalse(self.store.exists())
        self.normal = lambda **_kwargs: 1               # no network at all: the workflow then tries the old commands
        self.assertEqual(self.run_it()[0], 1)

    def test_a_machine_that_has_the_packages_already_keeps_pillow_only(self):
        self.installed.update(ci_install.PACKAGES)
        self.normal = lambda **_kwargs: 0
        self.assertEqual(self.run_it(fresh=False)[2], 'store=new\n')
        self.assertEqual(json.loads((self.store / 'made.json').read_text())['need'], NEED)
        self.assertEqual(self.run_it(fresh=False)[0], 0)
        self.assertFalse(any(call[:2] == ['sudo', 'dpkg'] for call in self.calls if call != 'normal'))

    def test_the_need_comes_from_the_workflow_file(self):
        self.assertEqual(ci_install.wanted(self.temp / 'need.txt'), NEED)
        self.assertEqual(ci_install.wanted(self.temp / 'none.txt'), ci_install.DEFAULT_PACKAGE)
        self.assertEqual(ci_install.wanted(Path(ci_install.ROOT) / 'none', 'Pillow==1'), 'Pillow==1')


class StuckMirror(unittest.TestCase):
    """The script of the workflow step itself, with stand-ins for every program that would fetch something."""

    def play(self, suite, store_works, mirror_works=True):
        workflow = (Path(ci_install.ROOT) / '.github/workflows/agent.yml').read_text()
        step = workflow.split('- name: Install test dependencies\n')[1].split('      - name:')[0]
        script = '\n'.join(line[10:] for line in step.split('        run: |\n')[1].splitlines())
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder, 'log')
            for name, body in (('timeout', 'shift; exec "$@"'), ('sudo', f'echo "$@" >> {log}; exit {int(not mirror_works)}'),
                               ('python3', f'echo "$@" >> {log}; case "$1" in tools/ci_install.py) exit {int(not store_works)};; esac')):
                path = Path(folder, name)
                path.write_text('#!/bin/bash\n' + body + '\n')
                path.chmod(0o755)
            done = subprocess.run(['bash', '-e', '-o', 'pipefail', '-c', script], capture_output=True, text=True, cwd=folder,
                                  env={'PATH': folder + ':/usr/bin:/bin', 'RUNNER_TEMP': folder, 'TEST_SUITE': suite})
            return done.returncode, log.read_text().count('apt-get'), done.stdout

    def test_a_ready_store_needs_nothing_else(self):
        for suite in ('fast', 'full'):
            self.assertEqual(self.play(suite, True)[:2], (0, 0))

    def test_short_tests_go_on_without_the_tools(self):
        for suite in ('fast', 'waiting', 'red'):
            code, fetched, said = self.play(suite, False)
            self.assertEqual((code, fetched), (0, 0))
            self.assertIn('goes on without them', said)

    def test_the_full_tests_never_go_on_without_them(self):
        self.assertEqual(self.play('full', False)[:2], (0, 2))
        self.assertNotEqual(self.play('full', False, mirror_works=False)[0], 0)


if __name__ == '__main__':
    unittest.main()
