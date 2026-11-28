"""Real shallow history misses run tests; an exact last-green SHA can be loaded."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import ci_test_plan as planner, last_green


class Shallow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.origin=self.root/'origin';self.origin.mkdir()
        self.git(self.origin,'init','-q');self.git(self.origin,'config','user.name','Test')
        self.git(self.origin,'config','user.email','name@example.com')
        (self.origin/'app.py').write_text('code');self.commit()
        self.green=self.git(self.origin,'rev-parse','HEAD').strip()
        for n in range(5):
            (self.origin/'products.version').write_text('state '+str(n));self.commit()
        self.repo=self.root/'shallow'
        self.git(self.root,'clone','-q','--depth=2',self.origin.as_uri(),str(self.repo))
    def git(self,root,*args):
        return subprocess.check_output(['git',*args],cwd=root,text=True,stderr=subprocess.DEVNULL)
    def commit(self):
        self.git(self.origin,'add','-A');self.git(self.origin,'commit','-qm','fixture')
    def test_only_exact_missing_commit_is_fetched_but_unproven_ancestry_runs_tests(self):
        self.assertTrue(last_green.ensure_revision(self.repo,self.green))
        self.assertEqual(self.git(self.repo,'show',self.green+':app.py'),'code')
        self.assertTrue(planner.plan(self.repo,self.green,'schedule')[1])
        self.assertEqual(self.git(self.repo,'rev-parse','--is-shallow-repository').strip(),'true')
    def test_nearby_state_pointer_changes_skip_tests(self):
        near=self.git(self.repo,'rev-parse','HEAD~1').strip()
        self.assertFalse(planner.plan(self.repo,near,'workflow_dispatch','alarm')[1])
        self.assertFalse(planner.plan(self.repo,near,'workflow_dispatch','watchdog')[1])
        self.assertTrue(planner.plan(self.repo,near,'workflow_dispatch','manual','yes')[1])
    def test_unavailable_remote_and_timeout_fail_safe(self):
        self.git(self.repo,'remote','set-url','origin',str(self.root/'unavailable'))
        self.assertTrue(planner.plan(self.repo,self.green,'schedule')[1])
        with patch.object(last_green.subprocess,'run',side_effect=subprocess.TimeoutExpired('git',25)):
            self.assertFalse(last_green.ensure_revision(self.repo,self.green))
        with patch.object(last_green.subprocess,'run') as run:
            self.assertFalse(last_green.ensure_revision(self.repo,'--unsafe'))
            run.assert_not_called()
    def test_no_full_history_checkout_remains_in_runtime_workflows(self):
        root=Path(__file__).resolve().parents[1]
        for name in ('agent.yml','autofix.yml','publish.yml'):
            self.assertNotIn('fetch-depth: 0',(root/'.github/workflows'/name).read_text())
