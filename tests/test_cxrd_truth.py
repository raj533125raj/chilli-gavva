import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import telegram_inbox as inbox
import promise_check
import runtime_health


class ButtonTruth(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/'db')
        self.owner=str(int('1234' '5678'))
        self.now=dt.datetime(2026,12,5,7,tzinfo=dt.timezone.utc)

    def test_only_one_prompt_and_report_waits_for_later_run(self):
        update=dict(update_id=1,message=dict(chat=dict(id=int(self.owner)),text='/buttontest'))
        stats=inbox.new_stats()
        with patch.object(inbox,'fetch_updates',return_value=[update]), patch.object(inbox,'acknowledge_update',return_value=True), patch.object(inbox,'send_text',return_value=True) as send:
            inbox.process_updates('unused',self.owner,self.db,stats)
            self.assertEqual(send.call_count,1)
            self.assertIn('t:ping',str(send.call_args))
            self.assertIsNone(inbox.buttontest_report('unused',self.owner,{},stats,self.db))
            self.assertEqual(send.call_count,1)
            text=inbox.buttontest_report('unused',self.owner,{},inbox.new_stats(),self.db)
            self.assertIn('RAALEDU',text)
            self.assertEqual(send.call_count,2)

    def test_unanswered_receipt_is_not_a_failure_until_send_fails(self):
        promise_check.button_received(7,self.db,self.now)
        get=lambda: [text for key,text in promise_check.check(self.db,self.tmp.name,self.now) if key=='button']
        self.assertEqual(get(),[])
        promise_check.button_failed(7,self.db,self.now)
        self.assertIn('05 Dec 12:30 IST',get()[0])
        promise_check.button_answered(7,self.db,self.now)
        self.assertEqual(get(),[])

    def test_actual_failed_transport_records_press_failure(self):
        promise_check.button_received(7,self.db,self.now)
        receipt=inbox._BUTTON_RECEIPT.set((7,self.db,'query',False))
        try:
            with patch.object(inbox,'_call',return_value={'ok':False}):
                self.assertFalse(inbox.send_text('unused',self.owner,'Mee reply.'))
        finally:
            inbox._BUTTON_RECEIPT.reset(receipt)
        with promise_check.guardrails.connect(self.db) as conn:
            self.assertIsNotNone(conn.execute('SELECT failed_ts FROM button_receipts WHERE update_id=7').fetchone()[0])

    def test_health_has_one_doorbell_version_without_permission_nag(self):
        with patch('daily_report._clock_status',return_value=dict(code_hash='old')):
            text=runtime_health.card(self.db,self.now)
        self.assertEqual(text.count('Door bell:'),1)
        self.assertIn('old',text)
        self.assertNotIn('Scripts:Edit',text)
        self.assertNotIn('auto update next run',text)
        self.assertIn('update inka kaaledu',text)
        self.assertLessEqual(len(text.splitlines()),5)
