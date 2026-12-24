"""Approved artwork, default-OFF transport, exact live bytes and guarded fake publishing."""
import test_cache  # a pack another test already built is only copied
import datetime as dt
import json
from pathlib import Path
from unittest.mock import Mock, patch
import gumroad_autolist as auto
import instagram_api as api
import instagram_drafts as drafts
import owner_setup
from tests.test_cxcd_listing import ReadyPacksFixture


class Instagram(ReadyPacksFixture):
    PACKS=((51,'sheets'),)
    def setUp(self):
        super().setUp()
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_attempts VALUES(?,1,?,?,?,?,?,?)',
                         (51,'2026-12-22','listed','p51','https://example.gumroad.com/l/p51','sheets','Budget Sheet'))
    def test_live_drafts_have_five_existing_artwork_slides_caption_and_one_setup_row(self):
        self.assertEqual(drafts.run(self.db,self.products),[51])
        folder=drafts.root(self.products)/'51'
        self.assertEqual(len(list(folder.glob('slide*.jpg'))),5)
        self.assertIn('#digitaldownloads',(folder/'caption.txt').read_text())
        self.assertFalse(api.enabled(self.db))
        import teams_report
        stats=teams_report.team_stats(self.db,self.products)['instagram']
        self.assertEqual(stats['made']['live_drafts'],1)
        self.assertIn('OFF',stats['next'])
        rows=[r for r in owner_setup.steps(self.db) if r['key']=='instagram']
        self.assertEqual(len(rows),1)
        self.assertIn('GitHub',rows[0]['text']);self.assertIn('Chat lo token pampakandi',rows[0]['text'])
        pack=__import__('design_review').pack_folder(51,self.products)
        with patch('design_review.review',return_value={'state':'pending','digest':'unapproved'}):
            self.assertEqual(drafts.artwork(51,pack,self.db)[0],pack/'cover.png')
    def test_inbox_switch_off_bytes_gate_daily_cap_and_no_repeat(self):
        drafts.run(self.db,self.products)
        folder=drafts.root(self.products)/'51';caption=(folder/'caption.txt').read_text()
        base=__import__('selltest_site').base_url(self.db)+'/instagram/51/'
        urls=[base+f'slide{i}.jpg' for i in range(1,6)]
        fake=Mock();fake.child.side_effect=['1','2','3','4','5'];fake.parent.return_value='6';fake.status.return_value='FINISHED';fake.publish.return_value='7'
        fetch=lambda url:(folder/url.rsplit('/',1)[1]).read_bytes()
        self.assertFalse(api.publish(51,urls,caption,self.db,client=fake,products_dir=self.products,fetch=fetch))
        fake.child.assert_not_called()
        self.call('instagram on');self.assertFalse(api.enabled(self.db))
        self.call('/instagram on');self.assertTrue(api.enabled(self.db))
        self.assertFalse(api.publish(51,urls,caption,self.db,client=fake,products_dir=self.products,fetch=lambda url:b'old public bytes'))
        fake.child.assert_not_called()
        day=dt.datetime(2026,12,22,7,tzinfo=dt.timezone.utc)
        with api.connect(self.db) as conn:conn.execute('INSERT INTO instagram_daily VALUES(?,999)',(auto.local_day(day),))
        self.assertFalse(api.publish(51,urls,caption,self.db,now=day,client=fake,products_dir=self.products,fetch=fetch))
        fake.child.assert_not_called()
        day+=dt.timedelta(days=1)
        self.assertTrue(api.publish(51,urls,caption,self.db,now=day,client=fake,products_dir=self.products,fetch=fetch))
        self.assertEqual(fake.child.call_count,5);fake.publish.assert_called_once_with('6')
        self.assertFalse(api.publish(51,urls,caption,self.db,now=day,client=fake,products_dir=self.products,fetch=fetch))
        self.call('/instagram off');self.assertFalse(api.enabled(self.db))
    def test_official_client_uses_instagram_host_and_bearer_header(self):
        import io
        seen=[]
        def opener(request,timeout):
            seen.append(request)
            return io.BytesIO(json.dumps({'id':'1','status_code':'FINISHED'}).encode())
        with patch.dict('os.environ',INSTAGRAM_ACCOUNT_ID='12345',INSTAGRAM_ACCESS_TOKEN='fixture'):
            client=api.Client(opener)
            self.assertEqual(client.child('https://example.com/a.jpg'),'1')
            self.assertEqual(client.status('1'),'FINISHED')
        self.assertTrue(all(r.full_url.startswith('https://graph.instagram.com/v27.0/') for r in seen))
        self.assertEqual(json.loads(seen[0].data)['is_carousel_item'],True)


class AllFormats(__import__('unittest').TestCase):
    def test_twelve_real_upload_packs_make_approved_source_drafts(self):
        import tempfile
        import product_builder as pb
        import guardrails
        from tools.ci_real_packs import PACKS
        from tools.sell_proof import spec_for
        with tempfile.TemporaryDirectory() as tmp:
            products=Path(tmp)/'products';db=str(Path(tmp)/'robot.db')
            for aid,kind in PACKS:
                with self.subTest(kind=kind):
                    folder=test_cache.build_product(spec_for(kind),aid,out_dir=str(products))
                    ready=pb.truth_check_folder(aid,folder,db_path=db,out_dir=str(products),notify_fn=lambda text:False)
                    self.assertEqual(ready['verdict'],'ready')
                    result=drafts.build(aid,products/'upload'/folder,products,db)
                    self.assertEqual(len(list(result.glob('slide*.jpg'))),5)
                    self.assertFalse(api.enabled(db))
