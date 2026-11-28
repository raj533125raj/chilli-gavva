"""A 58-approved backlog drains beyond the legacy two hint with real durable rows."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import checker
import guardrails
import product_builder as pb
import product_pipeline as pipeline
from tests import test_product_pipeline as fixtures


class Throughput(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.DeliveryTests('test_gates_stop_automatic_work')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.db=self.fixture.db;self.out=Path(self.fixture.out)
        for target in (patch.object(pipeline,'_allowed',return_value=True),
                       patch.dict(os.environ,{'DB_KEY':''}),
                       patch.object(pipeline,'notify_ready'),patch('product_repair.run_daily'),
                       patch('gumroad_handoff.build_missing'),
                       patch.object(pipeline,'prepare_upload')):
            target.start();self.addCleanup(target.stop)
    def approve(self,n):
        niches=('Budget Sheets Agent','ADHD Planners Agent','Resume Bundle Agent')
        return [self.fixture.approved(checker.format_review(90,[]),council=True,niche=niches[i%3]) for i in range(n)]
    def fake_build(self,aid,**kwargs):
        folder=str(aid)+'-fixture';path=self.out/folder;path.mkdir(parents=True)
        (path/'listing.md').write_text('Stage fixture')
        return {'status':'ready','folder':folder}
    def test_one_bad_and_one_waiting_draft_do_not_block_the_other_fifty_six(self):
        aids=self.approve(58)
        def build(aid,**kwargs):
            if aid==aids[0]:raise ValueError('bad draft fixture')
            if aid==aids[1]:return {'status':'waiting_ai','reason':'AI unavailable'}
            return self.fake_build(aid,**kwargs)
        with patch('launch_pack.build_launch_pack',side_effect=build):
            result=pipeline.run_pending(self.db,str(self.out),self.fixture.llm,max_builds=2)
        self.assertEqual(sum(r['status']=='prepared' for r in result),56)
        self.assertEqual(guardrails.get_approval(aids[0],self.db)['status'],'approved')
        self.assertEqual(pipeline.build_progress(self.db)['queue'],2)
    def test_budget_stops_starting_work_and_queue_is_niche_rotated(self):
        self.approve(12)
        items=pipeline.pending(self.db)
        self.assertEqual(len({pipeline.queue_niche(i['title'],i['payload']) for i in items[:3]}),3)
        with patch('launch_pack.build_launch_pack',side_effect=self.fake_build) as build, \
             patch.object(pipeline.time,'monotonic',side_effect=[0,0,601]):
            result=pipeline.run_pending(self.db,str(self.out),self.fixture.llm,max_time_seconds=600)
        self.assertEqual(build.call_count,1);self.assertEqual(len(result),1)
    def test_built_today_uses_midnight_not_rolling_day_and_report_has_wait_reason(self):
        aids=self.approve(2)
        for aid in aids:pb._record(self.db,aid,'built',str(aid)+'-fixture')
        with pb.connect(self.db) as conn:
            conn.execute("UPDATE product_builds SET ts='2026-11-27T23:59:00' WHERE approval_id=?",(aids[0],))
            conn.execute("UPDATE product_builds SET ts='2026-11-28T00:01:00' WHERE approval_id=?",(aids[1],))
        now=dt.datetime(2026,11,28,1,tzinfo=dt.timezone.utc)
        self.assertEqual(pipeline.build_progress(self.db,now)['built_today'],1)
        import daily_report
        text='\n'.join(daily_report.product_path_lines(self.db,now))
        self.assertIn('Built today: 1 / queue 2 / why waiting:',text)
