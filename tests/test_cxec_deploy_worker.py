import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import deploy_worker as d


class Fake:
    def __init__(self):
        self.config={'bindings':[{'name':'STATE','type':'kv_namespace','namespace_id':'fixture'},
                                 {'name':'WORKER_SECRET','type':'secret_text'},
                                 {'name':'ALARM_MINUTES','type':'plain_text','text':'30'}],
                     'compatibility_date':'2026-01-01'}
        self.bundle={'entry':'worker.js','modules':{'worker.js':'old code'}}
        self.uploads=[];self.status=0;self.healthy=True
    def settings(self):
        if self.status:raise d.APIError(self.status)
        return self.config
    def source(self,settings):return self.bundle
    def upload(self,bundle,settings):self.uploads.append((bundle,settings))
    def health(self,url):return self.healthy


class Deploy(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=str(Path(self.temp.name)/'private.db')
        self.source=Path(self.temp.name)/'worker.js';self.source.write_text('new code')
        self.api=Fake();self.send=Mock(return_value=True)
        self.env={'CF_ACCOUNT_ID':'a'*32,'CF_API_TOKEN':'fixture','ALWAYS_ON_URL':'https://clock.example'}
        self.now=dt.datetime(2026,11,27,tzinfo=dt.timezone.utc)
    def run_deploy(self,**kw):
        return d.deploy(self.db,self.source,self.env,self.api,self.send,self.now,**kw)
    def test_success_preserves_bindings_and_stores_private_source_before_upload(self):
        def persist():
            with d.connect(self.db) as conn:
                self.assertEqual(json.loads(conn.execute('SELECT bundle FROM worker_backup').fetchone()[0]),self.api.bundle)
            self.assertEqual(len(self.api.uploads),0)
        self.assertEqual(self.run_deploy(persist=persist),'updated')
        self.assertEqual(self.api.uploads[0][0]['modules']['worker.js'],'new code')
        self.assertIs(self.api.uploads[0][1],self.api.config)
    def test_unchanged_script_never_uploads(self):
        self.source.write_text('old code')
        self.assertEqual(self.run_deploy(),'latest');self.assertEqual(self.api.uploads,[])
    def test_permission_failure_notifies_once_and_does_not_upload(self):
        for status in (401,403):
            self.api.status=status
            self.assertEqual(self.run_deploy(),'permission_needed')
        self.send.assert_not_called()
        import message_diet
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM message_events WHERE category='optional'").fetchone()[0],1)
        self.assertEqual(self.api.uploads,[])
    def test_missing_state_binding_refuses_before_source_or_upload(self):
        self.api.config={'bindings':[]}
        self.api.source=Mock(side_effect=AssertionError('must refuse before source'))
        self.assertEqual(self.run_deploy(),'binding_refused');self.assertEqual(self.api.uploads,[])
    def test_bad_health_rolls_back_exact_previous_modules(self):
        self.api.healthy=False
        self.assertEqual(self.run_deploy(),'rolled_back')
        self.assertEqual(self.api.uploads[-1][0],self.api.bundle)
        self.assertEqual(len(self.api.uploads),2)
    def test_multipart_upload_has_required_metadata_and_module(self):
        bundle={'entry':'worker.js','modules':{'worker.js':'export default {};'}}
        raw,kind=d.multipart(bundle,{'main_module':'worker.js','keep_bindings':d.KEEP})
        parsed=d.bundle_from_response(raw,kind,'worker.js')
        self.assertEqual(parsed,bundle)
        for value in ('main_module','secret_text','plain_text','kv_namespace'):
            self.assertIn(value,raw.decode())
    def test_persistence_failure_prevents_upload(self):
        with self.assertRaises(RuntimeError):self.run_deploy(persist=Mock(side_effect=RuntimeError('save failed')))
        self.assertEqual(self.api.uploads,[])

    def test_write_permission_rejection_does_not_attempt_another_upload(self):
        self.api.upload=Mock(side_effect=d.APIError(403))
        self.assertEqual(self.run_deploy(),'permission_needed')
        self.api.upload.assert_called_once()
        self.send.assert_not_called()
        import message_diet
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM message_events WHERE category='optional'").fetchone()[0],1)

    def test_real_transport_scopes_token_and_preserves_state_in_multipart(self):
        from email.parser import BytesParser
        from email import policy
        requests=[]
        config=self.api.config
        class Response:
            headers={'Content-Type':'application/json'}
            def __init__(self,raw):self.raw=raw
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,*args):return self.raw
        def opener(request,timeout):
            requests.append(request)
            if request.full_url.startswith('https://api.cloudflare.com/'):
                self.assertEqual(request.get_header('Authorization'),'Bearer fixture')
                if request.get_method()=='PUT':
                    message=BytesParser(policy=policy.default).parsebytes(
                        ('Content-Type: '+request.get_header('Content-type')+'\r\n\r\n').encode()+request.data)
                    metadata=json.loads(next(message.iter_parts()).get_payload(decode=True))
                    self.assertEqual(metadata['keep_bindings'],d.KEEP)
                    self.assertEqual(metadata['bindings'],[config['bindings'][0]])
                    self.assertEqual(metadata['main_module'],'worker.js')
                return Response(json.dumps({'success':True,'result':config}).encode())
            self.assertIsNone(request.get_header('Authorization'))
            return Response(b'Chilli Gavva clock is running.\n')
        api=d.Cloudflare('a'*32,'fixture',opener)
        self.assertEqual(api.settings(),config)
        api.upload(self.api.bundle,config)
        self.assertTrue(api.health('https://clock.example'))
        self.assertTrue(all('/schedules' not in r.full_url for r in requests))
