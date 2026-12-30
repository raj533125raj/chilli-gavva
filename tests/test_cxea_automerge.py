import copy
import io
import json
import unittest
import zipfile
from unittest.mock import patch
import autofix as a
from tests.test_autofix import FakeGitHub, SHA, OTHER_SHA


class API(FakeGitHub):
    def __init__(self):
        super().__init__()
        self.files=[{'filename':'robot.py','status':'modified','additions':10,'deletions':2,'patch':'+safe'},
                    {'filename':'tests/test_robot.py','status':'added','additions':20,'deletions':0,'patch':'+safe'}]
        self.runs[0].update(app={'slug':'github-actions'},details_url='https://github.com/example/robot/actions/runs/12/job/34')
        self.run={'path':'.github/workflows/autofix-check.yml','head_sha':SHA,'event':'workflow_dispatch',
                  'status':'completed','conclusion':'success','head_repository':{'full_name':self.repository}}
        self.proof={'sha':SHA,'full_suite':True,'packs':12,'clocks':a.PARITY_CLOCKS,'after_save':True,
                    'workflow_rehearsal':{'cycles':3,'variants':['normal','timeout','sunday']}}
    def call(self,method,path,data=None):
        if path=='/actions/runs/12':return self.run
        return super().call(method,path,data)
    def items(self,path,key=None):
        if path=='/actions/runs/12/artifacts':
            return [{'name':a.PARITY_ARTIFACT,'id':5,'expired':False}]
        return super().items(path,key)
    def download(self,path):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:z.writestr('parity.json',json.dumps(self.proof))
        return out.getvalue()


class Merge(unittest.TestCase):
    def test_small_fully_proven_patch_merges_exact_sha(self):
        api=API()
        self.assertTrue(a.automatic_merge(api,api.pr))
        self.assertIn(('PUT','/pulls/1/merge',{'merge_method':'squash','sha':SHA}),api.calls)
    def test_missing_or_wrong_full_suite_clock_pack_proof_never_merges(self):
        for change in ({'sha':OTHER_SHA},{'full_suite':False},{'packs':2},{'clocks':['19:45']}):
            with self.subTest(change=change):
                api=API();api.proof.update(change)
                self.assertFalse(a.automatic_merge(api,api.pr))
                self.assertFalse(any(c[0]=='PUT' for c in api.calls))
    def test_untrusted_incomplete_or_foreign_run_refused(self):
        for change in ({'path':'other.yml'},{'status':'in_progress'},{'conclusion':'failure'},
                       {'head_sha':OTHER_SHA},{'event':'pull_request'},
                       {'head_repository':{'full_name':'other/repo'}}):
            with self.subTest(change=change):
                api=API();api.run.update(change)
                self.assertFalse(a.automatic_merge(api,api.pr))
    def test_large_protected_secret_and_rename_patches_stay_open(self):
        for name in ('.github/workflows/agent.yml','deploy/clock.js','web/data/status.json',
                     '.scheduler_locks/slot','agent_data.db.enc','products.tar.gz.enc'):
            api=API();api.files[0]['filename']=name
            self.assertFalse(a.automatic_merge(api,api.pr))
        for field,value in (('additions',201),('previous_filename','deploy/old.js'),
                            ('patch','+key = nvapi-'+'a'*48),('patch','')):
            api=API();api.files[0][field]=value
            self.assertFalse(a.automatic_merge(api,api.pr))
        api=API();api.files*=3
        self.assertFalse(a.automatic_merge(api,api.pr))
    def test_head_race_and_red_checks_never_merge(self):
        api=API();api.change_head=True
        # Read once as poll does, then change at final re-read.
        pr=api.call('GET','/pulls/1')
        self.assertFalse(a.automatic_merge(api,pr))
        api=API();api.runs[0]['conclusion']='failure'
        self.assertFalse(a.automatic_merge(api,api.pr))
    def test_review_once_daily_without_buttons_and_success_silent(self):
        state={};out=[]
        get=lambda key,default,db:state.get(key,default)
        put=lambda key,val,db:state.__setitem__(key,val)
        def send(text,buttons):out.append((text,buttons));return True
        api=API();api.proof['packs']=2
        with patch.object(a.time,'time',return_value=1800000000):
            self.assertEqual(a.poll(get,put,send,api=api),1)
            self.assertEqual(a.poll(get,put,send,api=api),0)
        self.assertEqual(out,[(a.LEAD_CHECK,None)])
        api=API();state.clear();out.clear()
        self.assertEqual(a.poll(get,put,send,api=api),0)
        self.assertEqual(out,[])


class CheckWorkflow(unittest.TestCase):
    def test_full_parity_is_required_before_proof_upload(self):
        import shutil
        import subprocess
        from pathlib import Path
        try:
            import yaml
        except ImportError:
            yaml=None
        path=Path(a.__file__).resolve().parent/'.github/workflows/autofix-check.yml'
        if yaml is not None:
            tree=yaml.safe_load(path.read_text())
        elif shutil.which('ruby'):
            tree=json.loads(subprocess.check_output(['ruby','-rpsych','-rjson','-e',
                'puts JSON.generate(Psych.safe_load(File.read(ARGV[0]), aliases: true))',str(path)],text=True))
        else:
            self.skipTest('YAML parser required')
        job=tree['jobs']['tests']
        self.assertEqual(job['permissions'],{'contents':'read'})
        steps=job['steps']
        test=next(s for s in steps if s.get('name')=='Run the full suite without production secrets')
        self.assertIn('bash scripts/ci_parity.sh',test['run'])
        self.assertLess(test['run'].index('bash scripts/ci_parity.sh'),test['run'].index("Path('parity.json')"))
        self.assertNotIn('set +e',test['run'])
        self.assertFalse(test.get('continue-on-error',False))
        self.assertEqual(test['env'],{'CHILLI_TEST':'1'})
        upload=steps[-1]
        self.assertEqual(upload['with']['name'],a.PARITY_ARTIFACT)
        self.assertEqual(upload['with']['path'],'parity.json')
        self.assertEqual(subprocess.run(['bash','-n'],input=test['run'],text=True).returncode,0)
