import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import gumroad_api as api
import gumroad_autolist as auto
import gumroad_offers as offers
import listing_builder
import tg_listed
from tests.test_cxda_api import response

NOW=dt.datetime(2026,11,29,7,tzinfo=dt.timezone.utc)

class LaunchOffers(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name);self.db=str(root/'db');self.pack=root/'1-real';self.pack.mkdir()
        self.percent=int('1'+'5')
        (self.pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00'),'launch_percent_off':self.percent}))
        self.listing=listing_builder.Listing(1,self.pack,'Freelancers Invoice Tracker','Real files',int('2'+'00'),'usd',('invoice',),self.pack/'product.zip',self.pack/'cover.png','sheets','Invoices')
        self.enterContext(patch.object(auto,'choices',return_value=[self.listing]))
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(1,'public_draft','Invoice tracker','{}','approved')")
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-11-29','listed','paid','https://gumroad.com/l/paid','sheets','Tracker')")
        tg_listed.set_listed(1,'https://gumroad.com/l/paid',self.db,NOW)
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        self.client=Mock();self.client.list_offer_codes.return_value=[]
        self.code={'id':'offer','name':'launch1','valid_at':NOW.isoformat(),'expires_at':(NOW+dt.timedelta(days=7)).isoformat(),'percent_off':self.percent,'universal':False}
        self.client.create_offer_code.return_value=self.code
        self.messages=[]
    def sync(self,now=NOW):return offers.sync(self.db,self.pack.parent,now,self.client,self.messages.append)

    def test_exact_server_window_private_amount_and_no_relist_reset(self):
        self.assertEqual(self.sync(),[1]);self.assertEqual(self.sync(),[])
        args=self.client.create_offer_code.call_args.args
        self.assertEqual(args[2],self.percent)
        self.assertEqual(offers.moment(args[4])-offers.moment(args[3]),dt.timedelta(days=7))
        self.assertIn('Launch offer',offers.mention(1,self.db,NOW))
        self.assertNotIn(str(self.percent),offers.mention(1,self.db,NOW))
        tg_listed.set_listed(1,'https://gumroad.com/l/paid',self.db,NOW+dt.timedelta(days=6))
        self.assertEqual(self.sync(NOW+dt.timedelta(days=6)),[])
        self.assertIsNone(offers.active(1,self.db,NOW+dt.timedelta(days=7)))
        self.assertEqual(self.client.create_offer_code.call_count,1)
        for message in self.messages:self.assertNotIn(str(self.percent),message)

    def test_no_profile_amount_off_old_listing_or_free_sample_creates_nothing(self):
        (self.pack/listing_builder.PROFILE).write_text('{}');self.assertEqual(self.sync(),[])
        self.client.create_offer_code.assert_not_called()
        (self.pack/listing_builder.PROFILE).write_text(json.dumps({'launch_percent_off':self.percent}))
        auto.put('owner_off',True,self.db);self.assertEqual(self.sync(),[])
        auto.put('owner_off',False,self.db);self.assertEqual(self.sync(NOW+dt.timedelta(days=7)),[])
        self.client.create_offer_code.assert_not_called()

    def test_missing_native_expiry_is_deleted_and_never_advertised(self):
        self.client.create_offer_code.return_value=dict(self.code,expires_at=None)
        self.assertEqual(self.sync(),[])
        self.client.delete_offer_code.assert_called_once_with('paid','offer')
        self.assertIsNone(offers.active(1,self.db,NOW))

    def test_ambiguous_create_reconciles_without_duplicate_post(self):
        self.client.create_offer_code.side_effect=api.APIError('API timeout')
        self.assertEqual(self.sync(),[])
        self.client.create_offer_code.side_effect=None
        self.assertEqual(self.sync(),[])
        self.assertEqual(self.client.create_offer_code.call_count,1)
        self.client.list_offer_codes.return_value=[self.code]
        self.assertEqual(self.sync(),[1])
        self.assertEqual(self.client.create_offer_code.call_count,1)

    def test_official_percent_endpoint_and_server_expiry_payload(self):
        opener=Mock(return_value=response({'success':True,'offer_code':self.code}))
        client=api.Client('private-'+'fixture-token',opener=opener)
        client.create_offer_code('paid','launch1',self.percent,NOW.isoformat(),(NOW+dt.timedelta(days=7)).isoformat())
        req=opener.call_args.args[0];payload=json.loads(req.data)
        self.assertEqual(req.full_url,'https://api.gumroad.com/v2/products/paid/offer_codes')
        self.assertEqual(payload['offer_type'],'percent');self.assertEqual(payload['universal'],'false')
        self.assertEqual(payload['amount_off'],self.percent)
        self.assertEqual(offers.moment(payload['expires_at']),NOW+dt.timedelta(days=7))
        with self.assertRaises(api.APIError):client.create_offer_code('paid','launch1',self.percent,NOW.isoformat(),NOW.isoformat())


class PublicLaunchCopy(unittest.TestCase):
    def test_pin_mentions_launch_code_without_private_percent(self):
        import mockups
        if not mockups.available():self.skipTest('Pillow required')
        from tests.test_cxdc_pinterest import Pinterest, NOW as PIN_NOW
        import pinterest_api
        import pin_ready
        import post_planner
        case=Pinterest();case.setUp()
        try:
            case.ready_plan()
            with auto.connect(case.db) as conn:
                offers.schema(conn)
                conn.execute('INSERT INTO gumroad_launch_offers VALUES(?,?,?,?,?,?,?)',
                    (1,'paid','launch1',PIN_NOW.isoformat(),(PIN_NOW+dt.timedelta(days=7)).isoformat(),'offer','active'))
            client=Mock();client.create_pin.return_value='pin-launch'
            with patch.object(post_planner,'refresh_ready_plan'),patch.object(pin_ready,'check_pins',return_value=[]):
                self.assertTrue(pinterest_api.run(case.db,case.products,PIN_NOW,case.env,client,lambda text:True))
            description=client.create_pin.call_args.args[1]
            self.assertIn('Launch offer: use code launch1',description)
            self.assertNotIn('percent',description);self.assertNotIn('%',description)
        finally:case.doCleanups()

    def test_real_public_site_mentions_launch_code_without_private_profile(self):
        import mockups
        if not mockups.available():self.skipTest('Pillow required')
        from tests.test_cxcd_listing import ReadyPacksFixture
        import listed_site
        import selltest_site
        case=ReadyPacksFixture();case.PACKS=((51,'sheets'),);case.setUp()
        try:
            now=dt.datetime.now(dt.timezone.utc)
            tg_listed.set_listed(51,'https://gumroad.com/l/paid',case.db,now)
            with auto.connect(case.db) as conn:
                offers.schema(conn)
                conn.execute('INSERT INTO gumroad_launch_offers VALUES(?,?,?,?,?,?,?)',
                    (51,'paid','launch51',now.isoformat(),(now+dt.timedelta(days=7)).isoformat(),'offer','active'))
            site=case.products/'public';listed_site.build(case.db,site,case.products)
            for path in (site/'index.html',site/'listed-51/index.html'):
                page=path.read_text();self.assertIn('Launch offer',page);self.assertIn('launch51',page)
                selltest_site.public_check(page);self.assertNotIn('launch_percent_off',page)
        finally:case.doCleanups()
