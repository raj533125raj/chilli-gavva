import json
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from tools import auto_rollback as r


class Rollback(unittest.TestCase):
    def test_failed_repairs_never_ask_owner_to_paste_code_or_debug(self):
        import autofix_retry, run_failure
        for retry in (None, {'phase':'manual','reason':'paste into Codex'},
                      {'phase':'exhausted','reason':'provider_module.py'}):
            message=autofix_retry.terminal_message(retry)
            self.assertEqual(message,run_failure.TENGLISH_REPAIR_STOPPED)
            self.assertNotRegex(message.lower(),r'paste|codex|runbook|provider_module')
        self.assertEqual(run_failure.owner_text("Auto-fix didn't work — paste into Codex"),
                         run_failure.TENGLISH_REPAIR_STOPPED)
    def test_safety_net_and_workflow_proof_cannot_be_edited_by_auto_fix(self):
        import autofix
        self.assertTrue(autofix.protected_path('tools/auto_rollback.py'))
        self.assertTrue(autofix.protected_path('tools/workflow_rehearsal.py'))
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root/'repo'; self.repo.mkdir()
        self.bare = self.root/'origin.git'
        subprocess.run(['git','init','--bare','-q',str(self.bare)],check=True)
        self.git('init','-q','-b','main')
        self.git('config','user.name','Test'); self.git('config','user.email','name@example.com')
        self.commit({'app.py':'good\n','agent_data.db.enc':'old state',
                     '.github/workflows/agent.yml':'old workflow'},'baseline')
        self.green = self.git('rev-parse','HEAD')
        self.green_file=self.root/'green'; self.green_file.write_text(self.green)
        self.git('remote','add','origin',str(self.bare)); self.git('push','-q','origin','HEAD:main')
        self.ledger=self.root/'ledger.json'; self.sent=[]
    def git(self,*args): return r.git(self.repo,*args)
    def commit(self,files,message):
        for name,text in files.items():
            p=self.repo/name;p.parent.mkdir(parents=True,exist_ok=True)
            if text is None: p.unlink()
            else:p.write_text(text)
        self.git('add','--all');self.git('commit','-qm',message)
        return self.git('rev-parse','HEAD')
    def bad(self,files=None,message='new code'):
        self.target=self.commit(files or {'app.py':'broken\n'},message)
        self.git('push','-q','origin','HEAD:main')
        return self.target
    def finish(self,run,step='Save state',status='failure',observed=None):
        return r.evaluate(self.repo,self.ledger,self.green_file,status,step,str(run),
                          observed or self.target,send=self.sent.append)
    def remote(self,path):
        return subprocess.check_output(['git','--git-dir',str(self.bare),'show','main:'+path],text=True)
    def test_two_same_failures_revert_only_code_and_keep_dirty_staged_state(self):
        self.bad({'app.py':'bad\n','agent_data.db.enc':'new saved state'})
        self.commit({'products.version':'latest pointer'},'state save')
        self.git('push','-q','origin','HEAD:main')
        (self.repo/'agent_data.db.enc').write_text('unsaved state')
        self.git('add','agent_data.db.enc')
        before=self.git('status','--porcelain')
        self.assertEqual(self.finish(1),'waiting')
        self.assertEqual(self.finish(2),'rolled back')
        self.assertEqual(self.remote('app.py'),'good\n')
        self.assertEqual(self.remote('agent_data.db.enc'),'new saved state')
        self.assertEqual(self.remote('products.version'),'latest pointer')
        self.assertEqual(self.remote('.github/workflows/agent.yml'),'old workflow')
        self.assertEqual(self.git('status','--porcelain'),before)
        self.assertEqual((self.repo/'agent_data.db.enc').read_text(),'unsaved state')
        self.assertEqual(self.sent,[r.NOTICE])
        self.assertNotEqual(self.finish(3),'rolled back')
        self.assertEqual(len(self.sent),1)
    def test_step_change_success_duplicate_and_new_code_reset_streak(self):
        self.bad()
        self.assertEqual(self.finish(1),'waiting')
        self.assertEqual(self.finish(1),'duplicate')
        self.assertEqual(self.finish(2,'Open the database'),'waiting')
        self.assertEqual(self.finish(3,'','success'),'healthy')
        self.assertEqual(self.finish(4),'waiting')
        self.bad({'app.py':'other broken\n'})
        self.assertEqual(self.finish(5),'waiting')
        self.assertFalse(self.sent)
    def test_no_baseline_unrelated_baseline_and_reverts_never_revert(self):
        self.bad();self.green_file.unlink()
        self.finish(1)
        self.assertEqual(self.finish(2),'no saved baseline')
        self.green_file.write_text(self.target)
        self.assertEqual(self.finish(3),'no saved baseline')
        self.bad({'app.py':'reverted\n'},'Revert "some change"')
        self.assertEqual(self.finish(4),'revert')
        self.assertFalse(self.sent)
    def test_remote_new_code_after_queued_run_is_untouched(self):
        old=self.bad()
        self.finish(1)
        self.bad({'app.py':'newest\n'})
        self.assertEqual(self.finish(2,observed=old),'unproven')
        self.assertEqual(self.remote('app.py'),'newest\n')
    def test_remote_state_saved_since_checkout_is_preserved(self):
        self.bad()
        self.commit({'agent_data.db.enc':'another writer state'},'state update')
        self.git('push','-q','origin','HEAD:main')
        self.git('update-ref','HEAD',self.target)
        self.finish(1)
        self.assertEqual(self.finish(2),'rolled back')
        self.assertEqual(self.remote('agent_data.db.enc'),'another writer state')
        self.assertEqual(self.remote('app.py'),'good\n')
    def test_workflow_change_is_reverted_when_and_only_when_in_bad_commit(self):
        self.bad({'.github/workflows/agent.yml':'broken workflow','app.py':None,'new.py':'bad\n'})
        self.finish(1);self.assertEqual(self.finish(2),'rolled back')
        self.assertEqual(self.remote('.github/workflows/agent.yml'),'old workflow')
        self.assertEqual(self.remote('app.py'),'good\n')
    def test_state_only_push_race_retries_once_without_losing_new_save(self):
        self.bad();self.finish(1)
        real=r.git; pushes=[]
        def raced(repo,*args,**kwargs):
            if args[:2]==('push','--quiet'):
                pushes.append(args[-1])
                if len(pushes)==1:
                    state=self.commit({'agent_data.db.enc':'racing saved state'},'state race')
                    real(repo,'push','-q','origin',state+':main')
                    raise subprocess.CalledProcessError(1,['git','push'])
            return real(repo,*args,**kwargs)
        with patch.object(r,'git',side_effect=raced):self.assertEqual(self.finish(2),'rolled back')
        self.assertEqual(len(pushes),2)
        self.assertEqual(self.remote('app.py'),'good\n')
        self.assertEqual(self.remote('agent_data.db.enc'),'racing saved state')
        self.assertEqual(self.sent,[r.NOTICE])
    def test_lost_push_response_confirms_remote_before_one_notice(self):
        self.bad();self.finish(1)
        real=r.git
        def ambiguous(repo,*args,**kwargs):
            result=real(repo,*args,**kwargs)
            if args[:2]==('push','--quiet'):raise subprocess.CalledProcessError(1,['git','push'])
            return result
        with patch.object(r,'git',side_effect=ambiguous):self.assertEqual(self.finish(2),'rolled back')
        self.assertEqual(self.sent,[r.NOTICE])
    def test_dry_run_has_no_git_network_state_or_notice(self):
        self.bad()
        with patch.object(r,'git',side_effect=AssertionError('dry Git call')):
            self.assertEqual(r.evaluate(self.repo,self.ledger,self.green_file,'failure','save','1',self.target,
                                       send=self.sent.append,dry=True),'dry')
        self.assertFalse(self.ledger.exists());self.assertFalse(self.sent)


if __name__=='__main__':unittest.main()
