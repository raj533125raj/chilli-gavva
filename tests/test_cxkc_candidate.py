import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import candidate_preflight as c, workflow_rehearsal as w


class API:
    def __init__(self): self.calls=[];self.files=[{'filename':'app.py'}];self.ahead=1
    def call(self,method,path,data=None):
        self.calls.append((method,path,data))
        if method=='GET':return {'files':self.files,'ahead_by':self.ahead}
        return {'sha':'b'*40}


class Candidate(unittest.TestCase):
    def test_owner_guide_has_five_plain_lines_and_no_new_owner_setup(self):
        text=(w.ROOT/'docs/CANDIDATE-TENGLISH.md').read_text()
        self.assertEqual(len(text.splitlines()),5)
        self.assertIn('emi setup cheyakkarledu',text)
        self.assertIn('Lead push boxes',text)
        self.assertIn('`candidate`',text)
        self.assertIn('fail aithe live robot alage',text)
        self.assertEqual(text.count('Next:'),1)
    def test_candidate_gate_is_protected_from_auto_fix_edits(self):
        import autofix
        self.assertTrue(autofix.protected_path('tools/candidate_preflight.py'))
    def test_promotes_only_exact_tested_sha_through_nonforce_merge_api(self):
        api=API()
        self.assertEqual(c.promote(api,'a'*40),'b'*40)
        self.assertEqual(api.calls[-1],('POST','/merges',{'base':'main','head':'a'*40,
                         'commit_message':'Promote runner-verified candidate '+'a'*40}))
    def test_state_changes_renames_incomplete_scope_and_bad_sha_cannot_promote(self):
        for files in ([{'filename':'agent_data.db.enc'}], [{'filename':'app.py','previous_filename':'products.version'}],
                      [{'filename':'app.py'}]*300,None):
            api=API();api.files=files
            with self.assertRaises(ValueError):c.promote(api,'a'*40)
            self.assertFalse(any(call[0]=='POST' for call in api.calls))
        with self.assertRaises(ValueError):c.promote(API(),'candidate')
    def test_red_runner_job_never_reaches_promotion_and_secrets_are_scoped(self):
        path=w.ROOT/'.github/workflows/preflight.yml'
        text=path.read_text()
        jobs=w.workflow_jobs(path,required=())
        self.assertEqual(jobs['promote']['needs'],'checks')
        self.assertEqual(jobs['promote']['if'],'success()')
        steps=jobs['checks']['steps']
        full=next(s for s in steps if s.get('name','').startswith('Full tests'))
        real=steps[-1]
        self.assertNotIn('secrets.',str(full))
        self.assertEqual(real['env'],{'DB_KEY':'${{ secrets.DB_KEY }}','GITHUB_TOKEN':'${{ secrets.GITHUB_TOKEN }}'})
        self.assertIn('CHILLI_TEST_JOBS',full['env'])
        self.assertLess(steps.index(full),steps.index(real))
        self.assertIn('branches: [candidate]',text)
        self.assertIn('permissions:\n  contents: read',text)
        self.assertEqual(text.count('contents: write'),1)
        self.assertEqual(text.count('secrets.DB_KEY'),1)
        for step in steps:
            self.assertFalse(step.get('continue-on-error',False))
        for job in jobs.values():
            for step in job['steps']:
                if 'run' in step:
                    result=subprocess.run(['bash','-n'],input=step['run'],text=True,capture_output=True)
                    self.assertEqual(result.returncode,0,result.stderr)
    def test_real_state_rehearsal_child_has_no_publish_credentials_or_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Even inherited production values are excluded from every child.
            with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'unused','GUMROAD_ACCESS_TOKEN':'unused',
                                         'CF_API_TOKEN':'unused','GITHUB_TOKEN':'unused'}):
                env=w.offline_environment(w.ROOT,Path(tmp),'2026-11-29T06:30:00+00:00')
            self.assertEqual(env['CHILLI_DRY_RUN'],'1')
            for name in ('TELEGRAM_BOT_TOKEN','GUMROAD_ACCESS_TOKEN','CF_API_TOKEN','GITHUB_TOKEN'):
                self.assertNotIn(name,env)
            result=subprocess.run([str(Path(env['PATH'].split(os.pathsep)[0])/'python3'),'-c',
                'import urllib.request; urllib.request.urlopen("https://example.com")'],env=env,capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'network forbidden',result.stderr)
    def test_real_ciphertext_is_staged_only_in_external_marked_clone(self):
        import json, hashlib
        import state_store
        from scripts import product_parts
        for mode in ('parts','release'):
          with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir()
            repo=root/'repo';repo.mkdir()
            (root/'source.json').write_text(json.dumps(str(source)))
            def git(path,*args):return subprocess.check_output(['git',*args],cwd=path).decode().strip()
            payload=b'encrypted snapshot transport fixture';digest=hashlib.sha256(payload).hexdigest()
            pointer={'mode':mode,'sha256':digest,'size':len(payload),'asset':'products-'+digest[:16]+'.tar.gz.enc'}
            for folder in (source,repo):
                git(folder,'init','-q');git(folder,'config','user.name','test');git(folder,'config','user.email','name@example.com')
                (folder/'app.py').write_text('checked code')
                (folder/'agent_data.db.enc').write_bytes(b'encrypted fixture')
                (folder/'products.version').write_text(json.dumps(pointer))
                if mode=='parts' or folder==repo:
                    archive=folder/state_store.ARCHIVE;archive.write_bytes(payload)
                    product_parts.split(str(archive),str(folder/product_parts.PARTS_DIR));archive.unlink()
                git(folder,'add','.');git(folder,'commit','-qm','fixture')
            (repo/'agent_data.db').write_text('old plaintext')
            before=(source/'agent_data.db.enc').read_bytes()
            class ReadOnlyStore:
                def release(self):return {'id':1}
                def assets(self,release):return [{'name':pointer['asset'],'id':2,'size':len(payload)}]
                def download(self,asset,target):Path(target).write_bytes(payload)
            c.stage_state(repo,source,'HEAD',client=ReadOnlyStore())
            self.assertFalse((repo/'agent_data.db').exists())
            self.assertEqual((repo/'agent_data.db.enc').read_bytes(),before)
            self.assertEqual((source/'agent_data.db.enc').read_bytes(),before)
            self.assertEqual((repo/'app.py').read_text(),'checked code')
            self.assertEqual(state_store.restore_archive(repo,client=None),'parts')
            self.assertEqual((repo/state_store.ARCHIVE).read_bytes(),payload)
            with self.assertRaises(ValueError):c.stage_state(source,source,'HEAD')


if __name__=='__main__':unittest.main()
