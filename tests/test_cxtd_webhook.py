import copy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import telegram_inbox as inbox
import webhook_inbox as bridge
from tools import instant_setup_check as setup


class Queue(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db=str(Path(temp.name)/'db');self.owner=str(int('1234' '5678'))
        env=patch.dict('os.environ',TELEGRAM_CHAT_ID=self.owner);env.start();self.addCleanup(env.stop)

    def row(self,uid,text='/ideas',answered=False,edited=False):
        message=dict(chat=dict(id=int(self.owner)),message_id=uid,text=text)
        if edited:message['edit_date']=100+uid
        return dict(update=dict(update_id=uid,**{('edited_message' if edited else 'message'):message}),instant_answered=answered)

    def run_rows(self,rows):
        with patch.object(inbox,'fetch_updates',side_effect=AssertionError('must not poll Telegram')),patch.object(inbox,'acknowledge_update',side_effect=AssertionError('must not acknowledge Telegram')),patch.object(inbox,'send_text',return_value=True),patch.object(inbox,'call_plugins',return_value=(True,dict(text='Mee reply vachindi.'))) as call:
            inbox.process_updates('unused',self.owner,self.db,worker_updates=rows)
        return [c.args[0] for c in call.call_args_list]

    def test_real_inbox_processes_queue_and_late_lower_id_once_without_poll_offset(self):
        inbox.set_state('update_offset',900,self.db)
        self.assertEqual(self.run_rows([self.row(50)]),['/ideas'])
        self.assertEqual(self.run_rows([self.row(50),self.row(49,'/keywords')]),['/keywords'])
        self.assertEqual(inbox.get_state('update_offset',None,self.db),'900')
        self.assertEqual(bridge.receipts(self.db),[50,49])

    def test_answered_cached_commands_skip_duplicate_reply_but_actions_never_do(self):
        self.assertEqual(self.run_rows([self.row(1,'/status',True),self.row(2,'/relist 2',True)]),['/relist 2'])     # Y3-E: /ideas is a finished card now
        self.assertEqual(self.run_rows([self.row(3,'/keywords',False,edited=True)]),['/keywords'])

    def test_other_chat_never_reaches_command_plugin(self):
        row=self.row(1);row['update']['message']['chat']['id']=999
        self.assertEqual(self.run_rows([row]),[])

    def test_ack_only_prior_saved_explicit_receipts_not_all_lower_ids(self):
        rows=[self.row(50),self.row(49),self.row(51)]
        self.run_rows(rows[:1])
        calls=[]
        def call(path,payload=None):
            calls.append((path,payload));return dict(ok=True,updates=rows) if payload is None else dict(ok=True)
        pending=bridge.fetch(self.db,True,call)
        self.assertEqual([r['update']['update_id'] for r in pending],[49,51])
        self.assertEqual(calls[1],('/telegram-ack',dict(ids=[50])))
        self.run_rows(pending)
        self.assertEqual(len(bridge.receipts(self.db)),3)

    def test_queue_failure_and_malformed_response_preserve_commands(self):
        with self.assertRaises(RuntimeError):bridge.fetch(self.db,True,lambda *a:None)
        self.assertEqual(bridge.fetch(self.db,False,lambda *a:None),[])
        with self.assertRaises(RuntimeError):bridge.fetch(self.db,True,lambda *a:dict(ok=True,updates=[{}]))
        self.assertEqual(bridge.receipts(self.db),[])

    def test_setup_read_only_default_and_explicit_enable_uses_verified_worker(self):
        import deploy_worker
        calls=[]
        def call(path,payload=None):
            calls.append((path,payload))
            if path=='/status':return dict(code_hash=deploy_worker.source_version(),telegram_token_ok='yes')
            return dict(ok=True,enabled=payload['enabled'] if payload else False)
        self.assertEqual(setup.main([],call),0)
        self.assertFalse(any(payload is not None for path,payload in calls))
        self.assertEqual(setup.main(['--enable'],call),0)
        self.assertIn(('/telegram-mode',dict(enabled=True)),calls)
        calls.clear()
        def old(path,payload=None):calls.append((path,payload));return {}
        self.assertEqual(setup.main(['--enable'],old),2)
        self.assertFalse(any(payload is not None for path,payload in calls))

    def test_real_run_accepts_only_our_configured_webhook_and_reaches_queued_inbox(self):
        url='https://clock.example/telegram-webhook'
        def api(token,method,params):
            if method=='getWebhookInfo':return dict(ok=True,result=dict(url=url))
            return dict(ok=True,result=dict(id=7))
        rows=[self.row(1)]
        with patch('notify._telegram_configured',return_value=(True,'unused',self.owner)),patch.object(inbox,'_call',side_effect=api),patch.object(inbox,'telegram_back_notice'),patch('webhook_inbox.expected_url',return_value=url),patch('webhook_inbox.fetch',return_value=rows) as fetch,patch.object(inbox,'process_updates',side_effect=RuntimeError('reached queued inbox')) as process:
            with self.assertRaisesRegex(RuntimeError,'reached queued inbox'):
                inbox._run(self.db,recovery=True)
        fetch.assert_called_once_with(self.db,required=True)
        self.assertEqual(process.call_args.kwargs['worker_updates'],rows)

    def test_bad_optional_worker_url_never_blocks_normal_inbox(self):
        def bad(*args):raise ValueError('private configuration')
        self.assertEqual(bridge.fetch(self.db,False,bad),[])
        with self.assertRaisesRegex(RuntimeError,'queue could not be read'):
            bridge.fetch(self.db,True,bad)
