import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
import free_sample
import gumroad_autolist as auto
import gumroad_samples as samples
import gumroad_sales
import listed_site
import listing_builder
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture
import mockups
import pinterest_api
import post_planner
import pin_ready

class SampleSite(ReadyPacksFixture):
    PACKS=((51,'sheets'),)
    def test_home_and_product_ctas_point_to_sample_then_paid(self):
        parent=next((self.products/'upload').iterdir())
        (parent/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
        tg_listed.set_listed(51,'https://gumroad.com/l/paid',self.db,self.ctx['now'])
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        sample=samples.choices(self.db,self.products)[0]
        samples.save_link(sample,'https://gumroad.com/l/free',self.db)
        site=self.products/'public';listed_site.build(self.db,site,self.products)
        for file in ('index.html','listed-51/index.html'):
            page=(site/file).read_text()
            self.assertIn('https://gumroad.com/l/free',page)
            self.assertIn('free sample',page.lower())
            self.assertNotIn('product.zip',str(list(site.rglob('product.zip'))))
        self.assertIn('https://gumroad.com/l/paid',sample.description)
        self.assertIn('https://gumroad.com/l/paid',(sample.pack/'README.txt').read_text())
        samples.remove_link(sample.aid,self.db);listed_site.build(self.db,site,self.products)
        self.assertNotIn('https://gumroad.com/l/free',(site/'index.html').read_text())

@unittest.skipUnless(mockups.available(), "Pillow required")
class SamplePins(unittest.TestCase):
    def test_actual_post_uses_sample_even_when_paid_site_cover_is_live(self):
        from tests.test_cxdc_pinterest import Pinterest
        case=Pinterest();case.setUp()
        try:
            case.ready_plan()
            with auto.connect(case.db) as conn:
                conn.execute('CREATE TABLE sell_test_sample_links (approval_id INTEGER PRIMARY KEY,url TEXT)')
                conn.execute("INSERT INTO sell_test_sample_links VALUES(1,'https://gumroad.com/l/free')")
            auto.put('pages-cover:1:cover.png','verified',case.db)
            client=Mock();client.create_pin.return_value='pin-free'
            with patch.object(post_planner,'refresh_ready_plan'),patch.object(pin_ready,'check_pins',return_value=[]):
                self.assertTrue(pinterest_api.run(case.db,case.products,case.NOW if hasattr(case,'NOW') else dt.datetime(2026,11,27,19,tzinfo=dt.timezone.utc),case.env,client,lambda text:True))
            self.assertEqual(client.create_pin.call_args.args[2],'https://gumroad.com/l/free')
        finally:case.doCleanups()

class DownloadCounts(unittest.TestCase):
    def test_free_receipts_never_count_as_paid_sales_and_refunds_update(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'db')
            with auto.connect(db) as conn:
                samples.schema(conn)
                conn.execute("INSERT INTO gumroad_samples VALUES('sheets',2,1)")
                for aid,pid in ((1,'paid'),(2,'free')):
                    conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-29','listed',?,'https://gumroad.com/l/x','sheets','Pack')",(aid,pid))
            sales=[{'id':pid,'product_id':pid,'created_at':'2026-11-29T07:00:00Z','price':0 if pid=='free' else int('2'+'00'),'currency':'usd'} for pid in ('paid','free')]
            client=Mock();client.list_sales.return_value={'sales':sales};messages=[]
            self.assertEqual(gumroad_sales.watch(db,client=client,send=messages.append),2)
            self.assertEqual(samples.report(db),'sheets: Free downloads 1, paid sales 1')
            self.assertEqual(sum(r['sales'] for r in gumroad_sales.counts(db)),1)
            self.assertTrue(any('Free download' in m for m in messages))
            with auto.connect(db) as conn:self.assertEqual(conn.execute('SELECT SUM(count) FROM sales').fetchone()[0],1)
            client.list_sales.return_value={'sales':[dict(sales[0],refunded=True),sales[1]]}
            gumroad_sales.watch(db,client=client,send=messages.append)
            self.assertEqual(samples.report(db),'sheets: Free downloads 1, paid sales 0')
