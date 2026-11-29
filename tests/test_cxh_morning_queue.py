"""CXH-3: real morning delivery, accurate counts, blocked reasons and retry."""
import datetime
import unittest
from unittest import mock

import auto_approve
import guardrails
import secret_guard
import telegram_inbox
import tg_settings
from tests.test_cxh_queue_probe import QueueFixture,NOW


class MorningQueueTests(QueueFixture):
    def setUp(self):
        super().setUp()
        self.sent=[]
        for target,name,value in ((auto_approve.notify,"_telegram_configured",(False,None,None)),
                                  (tg_settings,"is_quiet_hour",False),
                                  (tg_settings,"get_morning_post_hour",8)):
            patcher=mock.patch.object(target,name,return_value=value)
            patcher.start();self.addCleanup(patcher.stop)
        patcher=mock.patch.object(telegram_inbox,"send_text",side_effect=self.send)
        patcher.start();self.addCleanup(patcher.stop)

    def send(self,token,chat,text):
        self.sent.append((chat,text));return True

    def run_decisions(self,now=NOW):
        return auto_approve.run_auto_decisions(self.db,token="fixture",owner_chat_id=int("1234" "5678"),now=now)

    def test_counts_match_saved_approved_rejected_and_blocked(self):
        auto_approve.save_settings({"enabled":True,"threshold":70,"daily_limit":1},self.db)
        self.add("Safe workbook",88,25)
        self.add("Weak unsupported pack",40,30,verdict="reject")
        self.add("Young draft",95,3)
        self.add("Quota waiting",87,30)
        self.assertEqual(self.run_decisions(),3)
        data=auto_approve.queue_digest(self.db,NOW)
        self.assertEqual((data['waiting'],data['decided'],data['approved'],data['rejected'],data['blocked']),
                         (1,3,1,2,1))
        self.assertEqual(data['reasons'],{'under_24h':1})
        import message_diet
        output=message_diet.details(self.db,NOW)
        self.assertIn('Waiting 1; decided today 3 (approved 1 / rejected 2); blocked 1',output)
        self.assertIn('Daily approval limit aipoyindi',output)
        self.assertEqual(len(self.sent),0)
    def test_empty_queue_records_summary_once_without_sending(self):
        import message_diet
        self.assertEqual(self.run_decisions(),0)
        self.assertIn('Waiting 0; decided today 0',message_diet.details(self.db,NOW))
        self.assertEqual(self.run_decisions(),0)
        self.assertEqual(self.sent,[])
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM message_events').fetchone()[0],1)

    def test_delivery_is_deferred_and_does_not_repeat_events(self):
        self.run_decisions();self.run_decisions()
        self.assertEqual(self.sent,[])

    def test_new_drafts_pause_is_in_on_demand_details(self):
        import message_diet
        for i in range(12):self.add(f'Young item {i}',80+i,2)
        self.run_decisions()
        output=message_diet.details(self.db,NOW)
        self.assertIn('Waiting 12',output)
        self.assertIn('Kotha Drafts ee run lo aapamu',output)
        self.assertTrue(auto_approve.queue_digest(self.db,NOW)['new_drafts_paused'])

    def test_owner_morning_hour_quiet_and_pause_are_respected(self):
        with mock.patch.object(tg_settings,'get_morning_post_hour',return_value=13):self.run_decisions()
        self.assertEqual(self.sent,[])
        with mock.patch.object(tg_settings,'is_quiet_hour',return_value=True):self.run_decisions()
        self.assertEqual(self.sent,[])
        guardrails.set_paused(True,self.db);self.run_decisions()
        self.assertEqual(self.sent,[])


if __name__=='__main__':unittest.main()
