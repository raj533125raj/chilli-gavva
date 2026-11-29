import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock,patch
import daily_report
import gumroad_autolist as auto
import gumroad_samples
import gumroad_sales
import robot_health as health
import run_failure

NOW=dt.datetime(2026,11,29,3,30,tzinfo=dt.timezone.utc)

class WeeklyHealth(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'db');self.state=self.root/'robot-failure-state.json'
    def fixture(self):
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE listed_packs (approval_id INTEGER,store_url TEXT,listed_ts TEXT)')
            conn.execute("INSERT INTO listed_packs VALUES(1,'https://gumroad.com/l/paid',?)",(NOW.isoformat(),))
            gumroad_samples.schema(conn);conn.execute("INSERT INTO gumroad_samples VALUES('sheets',2,1)")
            for aid,pid in ((1,'paid'),(2,'free')):
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-29','listed',?,'https://gumroad.com/l/x','sheets','Pack')",(aid,pid))
            gumroad_sales.schema(conn)
            for aid in (1,2):conn.execute('INSERT INTO gumroad_sales VALUES(?,?,?, ?,?,1,1)',(str(aid),aid,NOW.isoformat(),'2026-11-29',aid))
            conn.execute('CREATE TABLE council_debates (id INTEGER PRIMARY KEY,approval_id INTEGER,ts TEXT,stage TEXT,verdict TEXT)')
            for aid,verdict in ((1,'PASS'),(2,'NEEDS YOU')):
                conn.execute('INSERT INTO council_debates(approval_id,ts,stage,verdict) VALUES(?,?,?,?)',(aid,NOW.isoformat(),'council_summary',verdict))
            conn.execute('CREATE TABLE provider_log(day TEXT,provider TEXT,ok INTEGER,fail INTEGER)')
            conn.execute("INSERT INTO provider_log VALUES('2026-11-29','Gemini',3,1)")
        for i,(status,fallback) in enumerate((('success','current'),('success','fallback'),('failure','current'))):
            run_failure.record_run(self.state,status,{'GITHUB_RUN_ID':str(i+1),'ROBOT_FALLBACK':fallback},NOW.timestamp()-i)

    def test_measured_week_counts_rates_score_and_three_biggest_minuses(self):
        self.fixture();before=Path(self.db).read_bytes()
        data=health.snapshot(self.db,NOW,self.state)
        self.assertEqual((data['listed'],data['free_downloads'],data['paid_sales'],data['best_niche']),(2,1,1,'sheets'))
        self.assertEqual(data['council_rate'],.5);self.assertEqual(data['green_rate'],1/3)
        self.assertEqual(data['fallbacks'],1);self.assertEqual(data['ai_rate'],.75)
        self.assertEqual(data['score'],63)
        self.assertEqual([p for p,r in data['penalties']],[17,10,5])
        self.assertEqual(Path(self.db).read_bytes(),before)
        card=health.card(self.db,NOW,self.state)
        self.assertEqual(card.count('Oka suggestion:'),1)
        for text in ('Listed 2','Free downloads 1, paid sales 1','33%','AI uptime 75%','Robot health 63/100'):self.assertIn(text,card)

    def test_unknown_records_are_unknown_and_never_create_state(self):
        data=health.snapshot(self.db,NOW,self.state)
        self.assertIsNone(data['green_rate']);self.assertIsNone(data['ai_rate']);self.assertIsNone(data['council_rate'])
        self.assertLess(data['score'],100);self.assertFalse(Path(self.db).exists())
        self.assertIn('unknown',health.card(self.db,NOW,self.state));self.assertFalse(self.state.exists())

    def test_durable_run_history_dedup_bounds_skip_and_failure_counter_preserves(self):
        self.fixture()
        run_failure.record_run(self.state,'success',{'GITHUB_RUN_ID':'1'},NOW.timestamp())
        self.assertEqual(len(health.run_history(NOW,self.state)),3)
        run_failure.record_run(self.state,'cancelled',{},NOW.timestamp())
        run_failure.record_run(self.state,'success',{'ROBOT_RAN':'false'},NOW.timestamp())
        run_failure.save_count(self.state,0)
        self.assertEqual(len(health.run_history(NOW,self.state)),3)
        future=NOW+dt.timedelta(days=9)
        run_failure.record_run(self.state,'success',{'GITHUB_RUN_ID':'4'},future.timestamp())
        self.assertEqual(len(health.run_history(future,self.state)),1)

    def test_sunday_nine_ist_card_is_once_in_existing_scheduled_owner_flow(self):
        self.fixture();sent=[];state={}
        def get(key,default=None,db_path=None):return state.get(key,default)
        def put(key,value,db_path=None):state[key]=value
        with patch.dict(os.environ,RUNNER_TEMP=str(self.root)),patch.object(daily_report.daily_receipts,'claim',return_value=True):
            for when,expected in ((NOW-dt.timedelta(seconds=1),False),(NOW,True),(NOW+dt.timedelta(hours=1),False)):
                self.assertEqual(daily_report.maybe_send(lambda text:sent.append(text) or True,get,put,self.db,when,status_fn=lambda:{}),expected)
        self.assertEqual(len(sent),1);self.assertIn('Sunday 9:00 IST',sent[0])
        self.assertIn('Robot health',sent[0]);self.assertEqual(sent[0].count('Oka suggestion:'),1)
