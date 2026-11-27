import subprocess
import tempfile
from pathlib import Path
import unittest
from tools import last_green as green
from tests.test_cxde_workflow_order import parse_workflow, yaml, RUBY


class Fallback(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / 'repo'
        self.repo.mkdir()
        self.work = Path(self.temp.name) / 'snapshot'
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'name@example.com')
        self.commit('green')
        self.baseline = self.git('rev-parse', 'HEAD').strip()
        self.commit('new')
        for name in green.STATE:
            if name.endswith(('-wal', '-shm')): continue
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('today')
        green.prepare(self.repo, self.work)
    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True)
    def commit(self, text):
        (self.repo / 'app.py').write_text(text)
        self.git('add', 'app.py')
        self.git('commit', '-qm', text)
    def test_failed_current_uses_green_with_today_state_and_current_head(self):
        head = self.git('rev-parse', 'HEAD')
        (self.repo / 'agent_data.db').write_text('test data')
        self.assertEqual(green.select(self.repo,self.work,'failure',self.baseline),'fallback')
        self.assertEqual((self.repo/'app.py').read_text(),'green')
        self.assertEqual((self.repo/'agent_data.db').read_text(),'today')
        self.assertEqual(self.git('rev-parse','HEAD'),head)
        (self.repo/'agent_data.db').write_text('cycle state')
        green.restore_code(self.repo,self.work)
        self.assertEqual((self.repo/'app.py').read_text(),'new')
        self.assertEqual((self.repo/'agent_data.db').read_text(),'cycle state')
        self.assertEqual(self.git('diff','--name-only'),'')
    def test_success_or_skipped_keeps_current(self):
        for outcome in ('success','skipped'):
            self.assertEqual(green.select(self.repo,self.work,outcome,''),'current')
            self.assertEqual((self.repo/'app.py').read_text(),'new')
    def test_missing_or_unknown_green_refuses_after_restoring_state(self):
        for baseline in ('', 'a'*40):
            with self.assertRaises((ValueError,subprocess.CalledProcessError)):
                green.select(self.repo,self.work,'failure',baseline)
            self.assertEqual((self.repo/'agent_data.db').read_text(),'today')
    def test_private_files_never_in_code_snapshot(self):
        self.assertFalse((self.work/'current/agent_data.db').exists())


@unittest.skipUnless(yaml is not None or RUBY,'YAML parser required')
class Order(unittest.TestCase):
    def test_same_run_fallback_then_full_cycle_then_restore_save(self):
        steps=parse_workflow()['jobs']['cycle']['steps']
        names=[s.get('name','') for s in steps]
        tests=next(s for s in steps if s.get('id')=='tests')
        self.assertIs(tests['continue-on-error'],True)
        ordered=['Preserve today state and trusted fallback control','Run tests first',
                 'Select current or last green code','Unpack private products',
                 'Run scheduled recipe (if slot matches now)','Run one agent cycle',
                 'Telegram inbox (buttons, commands, new draft alerts, daily report)',
                 'Build product files from approved drafts','Pack private products',
                 "Restore current code before saving today's state",'Save state']
        self.assertEqual([names.index(n) for n in ordered],sorted(names.index(n) for n in ordered))
        remember=next(s for s in steps if s.get('id')=='green_revision')
        self.assertIn("steps.tests.outcome == 'success'",remember['if'])
