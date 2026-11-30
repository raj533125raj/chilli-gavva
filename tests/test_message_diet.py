import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import message_diet as diet
import notify
import telegram_inbox as inbox


class MessageDietTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/'robot.db')
        self.sent=[]
        self.now=dt.datetime(2026,11,29,3,0,tzinfo=dt.timezone.utc)

    def send(self,text):
        self.sent.append(text)
        return True

    def test_29_nov_day_has_two_cards_four_urgent_and_unlimited_owner_replies(self):
        for hour in range(24):
            now=self.now.replace(hour=hour)
            for event in ('Today post','Ee roju ammadaniki em cheyali','Council 4 reject',
                          'Self-Improvement Proposal #8','Self-Improvement Proposal #9',
                          'Self-Improvement Proposal #10','Trend Score 18/100','Kotha Draft ready'):
                self.assertFalse(diet.dispatch(event,self.send,self.db,now))
            diet.scheduled(self.send,self.db,now)
        for number in range(8):
            diet.dispatch('Sale vachindi '+str(number),self.send,self.db,self.now)
        self.assertEqual(len(self.sent),6)
        self.assertEqual(sum(t.startswith('Ee roju') for t in self.sent),2)
        self.assertTrue(all(len(t.splitlines())<=8 for t in self.sent))
        with patch.object(inbox,'_call',return_value={'ok':True}) as call:
            for number in range(10):
                self.assertTrue(inbox.send_text('fixture',int('1234' '5678'),'Mee reply '+str(number)))
        self.assertEqual(call.call_count,10)

    def test_both_transports_share_the_budget(self):
        marker=diet.DATABASE.set(self.db)
        automatic=inbox._AUTOMATIC_OUTPUT.set(True)
        try:
            with patch.object(notify,'_telegram_configured',return_value=(True,'fixture','owner')),patch.object(notify,'_post',return_value=True) as post,patch.object(inbox,'_call',return_value={'ok':True}) as call:
                self.assertFalse(notify.send('Routine update',self.db,self.now))
                self.assertFalse(inbox.send_text('fixture','owner','Another Draft ready'))
                self.assertTrue(notify.send('Sale vachindi real receipt',self.db,self.now))
                self.assertFalse(notify.send('Sale vachindi real receipt',self.db,self.now))
                post.assert_called_once()
                call.assert_not_called()
        finally:
            inbox._AUTOMATIC_OUTPUT.reset(automatic)
            diet.DATABASE.reset(marker)

    def test_schedule_exact_boundaries_and_evening_first_run(self):
        for hour,minute,expected in ((2,59,False),(3,0,True),(3,1,False),
                                     (13,59,False),(14,0,True),(14,1,False),(16,30,False)):
            self.assertEqual(diet.scheduled(self.send,self.db,self.now.replace(hour=hour,minute=minute)),expected)
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/'late.db')
            self.assertTrue(diet.scheduled(self.send,db,self.now.replace(hour=14)))
            self.assertFalse(diet.scheduled(self.send,db,self.now.replace(hour=15)))

    def test_ambiguous_delivery_is_reserved_and_manual_more_is_reachable(self):
        self.assertFalse(diet.dispatch('Sale vachindi receipt',lambda text:False,self.db,self.now))
        self.assertFalse(diet.dispatch('Sale vachindi receipt',self.send,self.db,self.now))
        diet.enqueue('Draft useful details',self.db,self.now)
        handled,result=inbox.call_plugins('/more','fixture',int('1234' '5678'),db_path=self.db,
                                          now=self.now)
        self.assertTrue(handled)
        self.assertIn('Draft useful details',result['text'])

    def test_sunday_vivaram_keeps_real_proposal_approval_buttons(self):
        import improver_loop
        with improver_loop.connect(self.db) as conn:
            aid=conn.execute("INSERT INTO learned_rules(rule_text,status,created_ts) VALUES(?,'proposed',?)",
                             # Button expiry is checked against the real clock: keep the proposal fresh.
                             ('Use readable page headings',dt.datetime.now(dt.timezone.utc).isoformat())).lastrowid
        handled,result=inbox.call_plugins('/more','fixture',int('1234' '5678'),db_path=self.db,now=self.now)
        self.assertTrue(handled)
        self.assertIn('Use readable page headings',result['text'])
        self.assertEqual(result['keyboard']['inline_keyboard'][0][0]['callback_data'],f'imp:a:{aid}')
        with patch.object(inbox,'send_text',return_value=True):
            inbox.handle_callback('fixture',int('1234' '5678'),f'imp:a:{aid}',self.db)
        with improver_loop.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT status FROM learned_rules WHERE id=?',(aid,)).fetchone()[0],'approved')

    def test_updates_after_evening_survive_until_next_morning_without_repeating(self):
        monday=dt.datetime(2026,11,30,14,tzinfo=dt.timezone.utc)
        self.assertTrue(diet.scheduled(self.send,self.db,monday))
        diet.enqueue('New post ready after the evening card',self.db,monday.replace(hour=16),group='post')
        self.assertFalse(diet.scheduled(self.send,self.db,monday.replace(hour=16)))
        tomorrow=monday+dt.timedelta(days=1)
        self.assertTrue(diet.scheduled(self.send,self.db,tomorrow.replace(hour=3)))
        self.assertIn('Post updates 1',self.sent[-1])
        self.assertTrue(diet.scheduled(self.send,self.db,tomorrow))
        self.assertNotIn('Post updates',self.sent[-1])

    def test_default_ready_notices_acknowledge_queue_without_false_delivery_errors(self):
        import product_pipeline
        with product_pipeline.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,status) VALUES(1,'public_draft','Useful Notes Planner','approved')")
            conn.execute("INSERT INTO product_deliveries(approval_id,status,folder) VALUES(1,'ready','1-notes')")
        with patch.object(product_pipeline,'_marketing_lines',return_value={}),patch.object(product_pipeline,'_delivery_problem') as problem,patch.object(notify,'_post') as post:
            product_pipeline.notify_ready(self.db)
            product_pipeline.notify_ready(self.db)
        problem.assert_not_called();post.assert_not_called()
        with product_pipeline.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT notified FROM product_deliveries').fetchone()[0],1)
        with diet.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM message_events').fetchone()[0],1)


if __name__=='__main__':unittest.main()
