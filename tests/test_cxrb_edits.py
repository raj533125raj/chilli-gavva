import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import telegram_inbox as inbox


class EditedInput(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name)/'db')
        self.owner = str(int('1234' '5678'))
        env = patch.dict(os.environ,TELEGRAM_CHAT_ID=self.owner)
        env.start(); self.addCleanup(env.stop)

    def update(self, uid, text, stamp=None, chat=None):
        msg = dict(message_id=7, chat=dict(id=int(chat or self.owner)),text=text)
        if stamp is not None:
            msg['edit_date'] = stamp
        return dict(update_id=uid, **{('edited_message' if stamp is not None else 'message'):msg})

    def run_batch(self, updates):
        with patch.object(inbox,'fetch_updates',return_value=updates), patch.object(inbox,'acknowledge_update',return_value=True), patch.object(inbox,'send_text',return_value=True), patch.object(inbox,'call_plugins',return_value=(True,dict(text='Mee kottha input vachindi.'))) as call:
            inbox.process_updates('unused',self.owner,self.db)
        return [c.args[0] for c in call.call_args_list]

    def test_original_and_two_edits_same_text_are_distinct(self):
        self.assertEqual(self.run_batch([self.update(1,'Promises enti'),self.update(2,'Promises enti',100),self.update(3,'Promises enti',101)]), ['Promises enti']*3)

    def test_replayed_edit_across_runs_and_older_edit_are_ignored(self):
        self.assertEqual(self.run_batch([self.update(1,'first',100)]),['first'])
        self.assertEqual(self.run_batch([self.update(2,'repeat',100),self.update(3,'old',99)]),[])
        self.assertEqual(self.run_batch([self.update(4,'changed',101)]),['changed'])

    def test_other_chat_cannot_claim_owner_edit(self):
        self.assertEqual(self.run_batch([self.update(1,'outsider',100,chat='999')]),[])
        self.assertEqual(self.run_batch([self.update(2,'owner',100)]),['owner'])

    def test_fetch_requests_edited_messages(self):
        with patch.object(inbox,'_call',return_value={'ok':True,'result':[]}) as call:
            inbox.fetch_updates('unused',None)
        self.assertIn('edited_message',call.call_args.args[2]['allowed_updates'])

    def test_edit_does_not_approve_without_explicit_command(self):
        self.assertIsNotNone(__import__('owner_talk').action_hint('approve 3'))
        self.assertFalse(inbox.claim_owner_edit({'message_id':7},self.db))
