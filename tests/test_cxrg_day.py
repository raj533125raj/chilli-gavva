import datetime as dt
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from tools import message_day_count
import message_diet
import promise_check
import selltest
import tg_menu
import tg_reports
import trend


class LiveOwnerDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.result=message_day_count.run(cls.tmp.name,live20=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_working_token_and_ten_listings_do_not_request_setup(self):
        self.assertEqual(self.result['listed'],10)
        self.assertNotIn('/gumroad guide',self.result['daily_report'])
        self.assertNotIn('Generate access token',self.result['daily_report'])
        self.assertIn('Listed: 10',self.result['daily_report'])

    def test_permission_and_weak_trends_are_absent_all_weekday_outputs(self):
        text='\n'.join(self.result['automatic']+[self.result['card_waiting'],self.result['daily_report']])
        self.assertNotIn('Workers Scripts:Edit',text)
        self.assertNotIn('NSA macOS heresy',text)
        self.assertNotIn('Score: 18',text)
        self.assertNotRegex(text,r'/selltest stats .*<views>')
        sunday=self.result['sunday_card']+'\n'+self.result.get('sunday_more','')  # CC-BIG-11 E-1: Sunday extras in /more sunday
        self.assertIn('Optional: Door bell',sunday)
        self.assertIn('Workers Scripts:Edit',sunday)

    def test_automatic_messages_stay_within_six_and_five_lines(self):
        self.assertLessEqual(len(self.result['automatic']),6)
        self.assertEqual(len(self.result['replies']),3)
        for text in self.result['automatic']:
            self.assertLessEqual(len(text.splitlines()),5)
            self.assertLessEqual(text.count('Next:'),1)

    def test_saved_low_trends_cannot_leak_through_the_real_report_plugin(self):
        db=str(Path(self.tmp.name)/'trend.db')
        with trend.connect(db) as conn:
            columns={row[1] for row in conn.execute('PRAGMA table_info(trend_items)')}
            conn.execute("INSERT INTO trend_items(day,title,url,score,why) VALUES('2026-12-02','NSA macOS heresy','https://example.com/weak',18,'weak')")
            conn.execute("INSERT INTO trend_items(day,title,url,score,why) VALUES('2026-12-02','Budget spreadsheet','https://example.com/good',80,'useful')")
        reply=tg_reports.handle('/trends',{'db_path':db})['text']
        self.assertNotIn('heresy',reply)
        self.assertIn('80/100',reply)

    def test_missing_measurements_keep_unknown_without_asking_owner_to_type_totals(self):
        import selltest_today
        import selltest_learning
        now=dt.datetime(2026,12,8,7,tzinfo=dt.timezone.utc)
        run={'start_day':'2026-12-02','packs':[{'id':12,'folder':'12-budget','title':'Families Budget Spreadsheet','format':'sheets','start_day':'2026-12-02'}]}
        with tempfile.TemporaryDirectory() as temp, patch('selltest.active',return_value=run), patch('selltest.stats',return_value=[]), patch('tg_listed.all_listed',return_value=[]), patch('free_sample.links',return_value={}), patch('post_planner.load_plan',return_value=[]):
            db=str(Path(temp)/'db')
            checklist=selltest_today.checklist(db,temp,now)
            rules=selltest_learning.rules(db,temp,now)
        self.assertEqual(rules[0]['action'],'unknown')
        self.assertNotIn('<views>',checklist+' '+rules[0]['task'])
        self.assertNotIn('/selltest stats',checklist+' '+rules[0]['task'])
        self.assertIn('sync',checklist)
