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


if __name__=='__main__':unittest.main()
