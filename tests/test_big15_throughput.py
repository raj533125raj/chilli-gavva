"""29 November backlog: old kits first, ten new real builds, two real listings."""
import datetime as dt
import json
from pathlib import Path
import time
import types
import unittest
import test_cache  # a pack another test already built is only copied
from unittest.mock import patch
import checker
import council_learning
import guardrails
import gumroad_api
import gumroad_autolist as auto
import listing_builder
import message_diet
import mockups
import product_builder as builder
import product_pipeline as pipeline
import selltest_doctor
from tools.sell_proof import spec_for
from tools.sell_rehearsal import OfflineAPI
from tests import test_product_pipeline as fixtures
from tests.test_cxgb_honesty import REJECTIONS


def setUpModule():
    unittest.enterModuleContext(test_cache.small_site())     # the website is built here, its free pages are not the question
    unittest.enterModuleContext(test_cache.shop_pictures())  # many packs of a few recipes


NOW=dt.datetime(2026,11,29,14,tzinfo=dt.timezone.utc)


@unittest.skipUnless(mockups.available(),'Pillow and Poppler required')
class NovemberThroughput(unittest.TestCase):
    def test_58_approved_10_ready_11_without_kits_then_ten_new_and_two_listed(self):
        fixture=fixtures.DeliveryTests('test_gates_stop_automatic_work')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        db=fixture.db;products=Path(fixture.out)
        kinds=('sheets','resume','planner')
        niches=('Budget Sheets Agent','Resume Bundle Agent','ADHD Planners Agent')
        aids=[fixture.approved(checker.format_review(90,[]),niche=niches[i] if i<2 else niches[2]) for i in range(58)]
        with patch.object(builder,'PRODUCTS_DIR',str(products)):
            for i,aid in enumerate(aids[:21]):
                folder=test_cache.build_product(spec_for(kinds[i]) if i<2 else builder.parse_spec(fixtures.fake_spec(''),niches[2])[0],aid,out_dir=str(products))
                builder._record(db,aid,'built',folder)
                if i<10:pipeline.prepare_upload(folder,str(products))
            with builder.connect(db) as conn:
                conn.execute("UPDATE product_builds SET ts='2026-11-28T12:00:00+00:00'")
            self.assertEqual(sum(selltest_doctor.kit_ok(products/'upload'/row['folder']) for row in builder.builds(db)),10)
            kits=pipeline.complete_missing_kits(db,str(products))
            self.assertEqual(kits,{'completed':11,'blocked':0,'unchecked':0})
            self.assertEqual(len(pipeline.pending(db,str(products))),37)
            print('29 NOV: 10 ready kits retained; 11 missing kits repaired; 37 waiting builds',flush=True)
            with guardrails.connect(db) as conn:
                conn.execute("UPDATE approvals SET ts='2026-11-15T13:00:00+00:00'")
                for aid in aids[21:23]:
                    conn.execute('UPDATE approvals SET payload=? WHERE id=?',(REJECTIONS[1]+'\n'+fixtures.DRAFT,aid))
            def prepared():
                with pipeline.connect(db) as conn:
                    return conn.execute("SELECT COUNT(*) FROM product_deliveries WHERE status='prepared'").fetchone()[0]
            def ai(prompt,size=None):
                if 'Fixer agent' in prompt:return REJECTIONS[1]+'\n'+fixtures.DRAFT
                return fixture.llm(prompt,size)
            clock=types.SimpleNamespace(monotonic=lambda:601 if prepared()>=10 else 0,time=time.time)
            started=time.monotonic()
            with patch.object(pipeline,'time',clock):
                result=pipeline.run_pending(db,str(products),ai,notify_fn=lambda text:message_diet.enqueue(text,db,NOW),day=NOW.date().isoformat())
            elapsed=time.monotonic()-started
            self.assertEqual(sum(row['status']=='prepared' for row in result),10,result)
            self.assertEqual(sum(row['status']=='council_rejected' for row in result),2,result)
            self.assertLess(elapsed,600,'Ten new packs exceed the workflow build budget')
            print(f'29 NOV: ten new real packs in {elapsed:.2f}s; two rejected drafts skipped',flush=True)
            built=[row for row in builder.builds(db) if row['status']=='built']
            self.assertEqual(len(built),31)
            with builder.connect(db) as conn:
                conn.execute("UPDATE product_builds SET ts=? WHERE approval_id>=? AND status='built'",(NOW.isoformat(),aids[21]))
            self.assertEqual(pipeline.build_progress(db,NOW)['built_today'],10)
            for row in built:
                pack=products/'upload'/row['folder']
                self.assertTrue(selltest_doctor.kit_ok(pack),str(pack))
                (pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
            # The test date is fixed even during the three UTC sweeps.
            with council_learning.connect(db) as conn:
                conn.execute('UPDATE council_debates SET ts=?',(NOW.isoformat(),))
                conn.execute('UPDATE council_approved_reviews SET ts=?',(NOW.isoformat(),))
            world=OfflineAPI();client=gumroad_api.Client('fixture-gumroad',opener=world.open)
            listing_started=time.monotonic()
            self.assertTrue(auto.probe(db,products,NOW,client,lambda text:True))
            auto.put('enabled',True,db)
            listed=auto.run(db,products,NOW,client,lambda text:True)
            self.assertEqual(len(listed),2)
            self.assertEqual(auto.listed_today(db,NOW),2)
            listing_elapsed=time.monotonic()-listing_started
            self.assertLess(listing_elapsed,300,'Probe plus two listings exceed the workflow action timeout')
            counts=council_learning.pass_rate(db,NOW)
            self.assertIsNotNone(counts)
            self.assertEqual(counts,(10,12))
            card=message_diet.card('evening',db,NOW)
            self.assertIn('Council pass',card)
            self.assertIn('listed today 2 ',card)   # CNC-1 ready-queue line replaced 'Listed 2/2'
            self.assertLessEqual(len(card.splitlines()),5)
            print(f'29 NOV THROUGHPUT: approved=58 old_ready=10 missing_kits_repaired=11 new_built=10 total_kits=31 listed=2 council={counts[0]}/{counts[1]} build_seconds={elapsed:.2f} list_seconds={listing_elapsed:.2f}')


if __name__=='__main__':unittest.main()
