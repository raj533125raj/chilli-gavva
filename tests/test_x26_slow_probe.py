"""Ranking, split-module accounting and honest partial evidence for the sequential probe."""
import unittest
import tempfile
import subprocess
from pathlib import Path
from tools import flaky_slow_probe as probe


class Probe(unittest.TestCase):
    def test_report_checkpoint_can_resume_but_runtime_change_cannot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, text=True).strip()
            git('init', '-q'); git('config', 'user.name', 'Test'); git('config', 'user.email', 'name@example.com')
            (root/'app.py').write_text('initial')
            git('add', 'app.py'); git('commit', '-qm', 'initial')
            head = git('rev-parse', 'HEAD')
            (root/'docs').mkdir(); (root/'docs'/'X26-FLAKY.md').write_text('actual partial measurements')
            git('add', 'docs/X26-FLAKY.md'); git('commit', '-qm', 'report checkpoint')
            self.assertTrue(probe.resume_allowed(head, git('rev-parse', 'HEAD'), root))
            extra = root/'new_module.py'; extra.write_text('untracked runtime')
            self.assertFalse(probe.resume_allowed(head, git('rev-parse', 'HEAD'), root))
            extra.unlink()
            (root/'app.py').write_text('changed runtime')
            git('add', 'app.py'); git('commit', '-qm', 'runtime change')
            self.assertFalse(probe.resume_allowed(head, git('rev-parse', 'HEAD'), root))

    def test_shared_and_split_modules_rank_once_and_all_thirty_selected(self):
        chunks = [dict(modules=['tests.test_case'+str(i)], seconds=i) for i in range(31)]
        chunks += [dict(modules=['tests.test_case1.First', 'tests.test_case2'], seconds=100)]
        rows = probe.plan({'chunks': chunks})
        self.assertEqual(len(rows), 30)
        self.assertEqual(rows[0], dict(module='tests.test_case2', before=102))
        self.assertEqual(rows[1], dict(module='tests.test_case1', before=101))
        self.assertEqual(len({r['module'] for r in rows}), 30)
        with self.assertRaises(ValueError):
            probe.plan({'chunks': []})

    def test_report_does_not_turn_pending_cells_into_passes(self):
        state = dict(head='fixture', plan=[dict(module='tests.test_real', before=12)], runs=[])
        self.assertIn('0/90', probe.markdown(state))
        self.assertNotIn('3/3 pass', probe.markdown(state))
        state['runs'] = [dict(module='tests.test_real', seconds=10, tests=3, ok=True),
                         dict(module='tests.test_real', seconds=11, tests=3, ok=False)]
        self.assertIn('PASS/FAIL VARIATION', probe.markdown(state))
        self.assertIn('Ran 3 tests; FAILED', probe.markdown(state))
        state['prior'] = dict(head='earlier', runs=[dict(module='tests.test_real', repetition=1,
            seconds=9, tests=3, ok=False, failures=['FAIL: test_route (tests.test_real.Route)'])])
        self.assertIn('Prior snapshot: earlier', probe.markdown(state))
        self.assertIn('FAIL: test_route (tests.test_real.Route)', probe.markdown(state))
        state['prior']['correction'] = 'The existing workflow guard now runs first.'
        self.assertIn(state['prior']['correction'], probe.markdown(state))
