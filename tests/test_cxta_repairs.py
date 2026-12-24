import copy
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zipfile

try:
    from PIL import Image
except ImportError:
    Image = None

import gumroad_api
import gumroad_autolist as auto
import listing_repairs as repairs
from tests.test_cxta_audit import product

NOW = dt.datetime(2026,12,7,7,tzinfo=dt.timezone.utc)


@unittest.skipUnless(Image, 'Pillow required')
class Repairs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name); self.db = str(self.root/'robot.db')
        self.remote = {}; self.packs = {}
        for n in range(1,13):
            p = product(n); p.update(short_url=f'https://example.gumroad.com/l/p{n}', files=[dict(id='keep')])
            p.update(covers=[], thumbnail_url=None, description='<p>Original owner copy and <a href="https://example.com/help">help</a></p>',tags=[])
            self.remote[p['id']] = p
            pack = self.root/'upload'/f'{n}-subscription'; pack.mkdir(parents=True)
            with zipfile.ZipFile(pack/'product.zip','w') as z:
                z.writestr('README.md','# Subscription Tracker for Parents\n')
                z.writestr('subscription-tracker.xlsx','buyer workbook')
            for name in ['cover.png']+[f'preview-{i}.png' for i in range(1,4)]:
                Image.new('RGB',(1280,720),'white').save(pack/name)
            self.packs[pack] = SimpleNamespace(aid=n,pack=pack,name=p['name'],tags=tuple(product()['tags']),description=product()['description'])
            with auto.connect(self.db) as conn:
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',(n,1,'2026-12-01','listed',p['id'],p['short_url'],'sheets',p['name']))
        auto.put('enabled', True, self.db); auto.put('probe', dict(ok=True), self.db)
        self.client = Mock()
        self.client.list_products.side_effect=lambda:copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect=lambda pid:copy.deepcopy(self.remote[pid])
        def update(pid,**fields):self.remote[pid].update(fields)
        def upload(pid,path,thumbnail=False):
            self.assertTrue(Path(path).is_file())
            if thumbnail:
                with Image.open(path) as image:self.assertEqual(image.size,(1200,1200))   # T3: whole name, not a cut
                self.remote[pid]['thumbnail_url']='https://example.com/thumb.jpg'
            else:self.remote[pid]['covers'].append(dict(url=f'https://example.com/{pid}-{len(self.remote[pid]["covers"])}.png',type='image'))
        self.client.update_listing.side_effect=update; self.client.upload_image.side_effect=upload
        p=patch('listing_builder.build',side_effect=lambda folder,*args:self.packs[folder]);p.start();self.addCleanup(p.stop)

    def test_twelve_live_shapes_three_daily_full_readback_and_preservation(self):
        before=copy.deepcopy(self.remote)
        self.assertEqual(repairs.run(self.db,self.root,NOW,self.client),['p1','p2','p3'])
        self.assertEqual(repairs.run(self.db,self.root,NOW,self.client),[])
        self.assertEqual(repairs.evening_line(self.db,NOW),'Shop check: 3/12 ready (preview pictures takkuva: 9), 3 ee roju sari chesanu')
        for pid,p in self.remote.items():
            self.assertEqual(repairs.invariant(p),repairs.invariant(before[pid]))
            if pid in ('p1','p2','p3'):   # CTE-1: duplicate live text is rebuilt from the real files, sample link kept
                self.assertTrue(p['description'].startswith('<p>A subscription tracker'))
                self.assertIn('l/sample',p['description'])
            else:
                self.assertIn('Original owner copy',p['description'])
        self.assertEqual(len(repairs.run(self.db,self.root,NOW+dt.timedelta(days=1),self.client)),3)
        for fields in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(fields.kwargs),{'name','description','tags'})
        self.client.delete.assert_not_called();self.client.disable.assert_not_called();self.client.enable.assert_not_called()

    def test_off_and_pause_do_not_read_or_write(self):
        auto.put('owner_off',True,self.db)
        self.assertEqual(repairs.run(self.db,self.root,NOW,self.client),[])
        self.client.list_products.assert_not_called()
        auto.put('owner_off',False,self.db)
        with patch('guardrails.automation_allowed',return_value=False):
            self.assertEqual(repairs.run(self.db,self.root,NOW,self.client),[])
        self.client.update_listing.assert_not_called()

    def test_ambiguous_upload_is_not_repeated_and_slot_survives_restart(self):
        self.client.upload_image.side_effect=gumroad_api.APIError('network')
        repairs.run(self.db,self.root,NOW,self.client)
        count=self.client.update_listing.call_count
        repairs.run(self.db,self.root,NOW,self.client)
        self.assertEqual(self.client.update_listing.call_count,count)
        self.assertEqual(self.client.upload_image.call_count,1)
        self.assertEqual(repairs.evening_line(self.db,NOW),'Shop check: 0/12 ready (preview pictures takkuva: 12), 0 ee roju sari chesanu; 1 update confirm kaaledu')

    def test_switch_off_after_metadata_stops_images(self):
        self.client.update_listing.side_effect=lambda *a,**k:auto.put('owner_off',True,self.db)
        repairs.run(self.db,self.root,NOW,self.client)
        self.client.upload_image.assert_not_called()

    def test_shared_retitle_budget_limits_total_products(self):
        import gumroad_retitle
        with gumroad_retitle.connect(self.db) as conn:
            for i in range(9,12):
                conn.execute('INSERT INTO listing_retitles(product_id,day,state) VALUES(?,?,?)',(f'p{i}',auto.local_day(NOW),'done'))
        self.assertEqual(repairs.run(self.db,self.root,NOW,self.client),['p9','p10','p11'])
        with repairs.connect(self.db) as conn:
            self.assertEqual(repairs.used_products(conn,auto.local_day(NOW)),{'p9','p10','p11'})

    def test_actual_guarded_autolist_runs_maintenance(self):
        with patch('gumroad_retitle.run'),patch('gumroad_autolist._ensure_profiles'),patch('gumroad_autolist.available',return_value=[]),patch('listing_repairs.run',return_value=[]) as run:
            auto.run(self.db,self.root,NOW,self.client,send=lambda text:True)
        run.assert_called_once_with(self.db,self.root,NOW,self.client)

    def test_api_signed_upload_never_sends_bearer_to_storage(self):
        image=self.root/'upload/1-subscription/cover.png'
        replies=[dict(signed_id='signed-test-blob', direct_upload=dict(url='https://example.com/put',headers={'Content-Type':'image/png'})),None,dict(success=True,covers=[])]
        def open_request(request,timeout):
            reply=replies.pop(0)
            if reply is None:
                self.assertNotIn('Authorization',dict(request.header_items()))
                return io.BytesIO()
            return io.BytesIO(json.dumps(reply).encode())
        opener=Mock(side_effect=open_request)
        client=gumroad_api.Client('unused-test-token',opener=opener)
        client.upload_image('p/1',image)
        self.assertTrue(opener.call_args.args[0].full_url.endswith('/p%2F1/covers'))
        self.assertEqual(json.loads(opener.call_args.args[0].data),{'signed_blob_id':'signed-test-blob'})
        with self.assertRaises(gumroad_api.APIError):client.update_listing('p1',price=0)

    def test_ambiguous_cover_http_failure_is_not_retried(self):
        from urllib.error import HTTPError
        image=self.root/'upload/1-subscription/cover.png'
        calls=[]
        def open_request(request,timeout):
            calls.append(request)
            if request.full_url.endswith('/direct_uploads'):
                return io.BytesIO(json.dumps(dict(signed_id='test-blob',direct_upload=dict(url='https://example.com/put',headers={}))).encode())
            if request.full_url.endswith('/put'):return io.BytesIO()
            raise HTTPError(request.full_url,500,'unavailable',{},None)
        with self.assertRaises(gumroad_api.APIError):
            gumroad_api.Client('unused-test-token',opener=open_request).upload_image('p1',image)
        self.assertEqual(len(calls),3)

    def test_healthy_listing_avoids_expensive_pack_gates(self):
        for pid in self.remote:
            self.remote[pid].update(product(int(pid[1:])),taxonomy_id=41,category='business/spreadsheets')
        with patch('listing_builder.build',side_effect=AssertionError('Healthy pack must not be rebuilt')):
            repairs.run(self.db,self.root,NOW,self.client)
        # CTE-1: 12 listings with one identical text still get the truth text fix (files only, no pack build)
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs),{'name','description','tags'})     # missing search words travel along
        self.client.upload_image.assert_not_called()

    def test_late_repairs_and_failed_send_wait_for_next_real_evening(self):
        import message_diet
        evening=NOW.replace(hour=14,minute=0)
        with patch('product_builder.PRODUCTS_DIR',str(self.root)):
            self.assertTrue(message_diet.scheduled(lambda text:True,self.db,evening))
            repairs.run(self.db,self.root,evening+dt.timedelta(hours=1),self.client)
            self.assertFalse(message_diet.scheduled(lambda text:True,self.db,evening+dt.timedelta(hours=2)))
            next_day=evening+dt.timedelta(days=1)
            self.assertIn('3 paata updates',repairs.evening_line(self.db,next_day))
            self.assertTrue(message_diet.scheduled(lambda text:True,self.db,next_day.replace(hour=3)))
            self.assertFalse(message_diet.scheduled(lambda text:False,self.db,next_day))
            self.assertIn('3 paata updates',repairs.evening_line(self.db,next_day))
            delivery_day=next_day+dt.timedelta(days=1)
            sent=[]
            def deliver(text):
                sent.append(text)
                repairs.run(self.db,self.root,delivery_day,self.client)
                return True
            self.assertTrue(message_diet.scheduled(deliver,self.db,delivery_day))
            self.assertIn('3 paata updates',sent[0])
            with repairs.connect(self.db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM listing_repairs WHERE state='done' AND reported=0").fetchone()[0],3)
