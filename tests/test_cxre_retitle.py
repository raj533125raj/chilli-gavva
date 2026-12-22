import copy
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import gumroad_api
import gumroad_autolist as auto
import gumroad_retitle as retitle

NOW=dt.datetime(2026,12,5,7,tzinfo=dt.timezone.utc)


class LiveCopy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.products=Path(self.tmp.name);self.db=str(self.products/'db')
        self.remote={}
        self.packs={}
        for aid,kind in ((12,'sheets'),(15,'sheets'),(16,'sheets'),(30,'resume'),(56,'resume')):
            title='Families Budget Spreadsheet Organizing Daily Records' if kind=='sheets' else 'Applicants Resume Bundle Organizing Job Applications'
            pid='p'+str(aid);url='https://example.gumroad.com/l/'+pid
            self.remote[pid]=dict(id=pid,name=title,published=True,short_url=url,description='Old copy')
            folder=self.products/'upload'/f'{aid}-pack';folder.mkdir(parents=True)
            self.packs[folder]=SimpleNamespace(aid=aid,pack=folder,kind=kind,name=title,description='<p>Checked buyer files.</p>')
            with auto.connect(self.db) as conn:
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',(aid,1,'2026-12-01','listed',pid,url,kind,title))
        auto.put('probe',dict(ok=True),self.db);auto.put('enabled',True,self.db)
        self.client=Mock()
        self.client.list_products.side_effect=lambda:copy.deepcopy(list(self.remote.values()))
        def update(pid,**copy_fields):
            self.remote[pid].update(copy_fields)
            return dict(self.remote[pid])
        self.client.update_product.side_effect=update
        self.client.get_product.side_effect=lambda pid:dict(self.remote[pid])
        p=patch('listing_builder.build',side_effect=lambda folder,*a:self.packs[folder]);p.start();self.addCleanup(p.stop)

    def test_real_tournament_five_live_shapes_daily_three_and_urls_preserved(self):
        urls={pid:row['short_url'] for pid,row in self.remote.items()}
        self.assertEqual(len(retitle.run(self.db,self.products,NOW,self.client)),3)
        self.assertEqual(retitle.run(self.db,self.products,NOW,self.client),[])
        self.assertEqual(retitle.evening_line(self.db,NOW),'3 listings ki kotha title')
        self.assertEqual(len(retitle.run(self.db,self.products,NOW+dt.timedelta(days=1),self.client)),2)
        names=[row['name'] for row in self.remote.values()]
        self.assertEqual(len(names),len(set(names)))
        for pid,row in self.remote.items():
            self.assertEqual(row['short_url'],urls[pid])
            self.assertIn(row['name'],row['description'])
            self.assertNotIn('Organizing Daily Records',row['name'])
        self.client.delete.assert_not_called();self.client.enable.assert_not_called()
        self.client.disable.assert_not_called()

    def test_owner_off_and_pause_stop_all_writes(self):
        auto.put('owner_off',True,self.db)
        self.assertEqual(retitle.run(self.db,self.products,NOW,self.client),[])
        self.client.list_products.assert_not_called()
        auto.put('owner_off',False,self.db)
        with patch('guardrails.automation_allowed',return_value=False):
            self.assertEqual(retitle.run(self.db,self.products,NOW,self.client),[])
        self.client.update_product.assert_not_called()

    def test_ambiguous_update_is_not_repeated(self):
        self.client.get_product.side_effect=gumroad_api.APIError('Readback fail')
        retitle.run(self.db,self.products,NOW,self.client)
        calls=self.client.update_product.call_count
        self.assertLessEqual(calls,3)
        retitle.run(self.db,self.products,NOW,self.client)
        self.assertEqual(self.client.update_product.call_count,calls)

    def test_disabled_products_are_untouched(self):
        for row in self.remote.values():row['published']=False
        self.assertEqual(retitle.run(self.db,self.products,NOW,self.client),[])
        self.client.update_product.assert_not_called()

    def test_late_retitle_waits_for_next_evening_and_only_delivered_rows_clear(self):
        import message_diet
        evening=NOW.replace(hour=14,minute=0)
        with patch('product_builder.PRODUCTS_DIR',str(self.products)):
            self.assertTrue(message_diet.scheduled(lambda text:True,self.db,evening))
            self.assertEqual(len(retitle.run(self.db,self.products,evening+dt.timedelta(hours=1),self.client)),3)
            self.assertFalse(message_diet.scheduled(lambda text:True,self.db,evening+dt.timedelta(hours=2)))
            self.assertIn('3 listings',retitle.evening_line(self.db,evening+dt.timedelta(days=1)))
            sent=[]
            def deliver(text):
                sent.append(text)
                # Work completed during delivery belongs to the next card.
                self.assertEqual(len(retitle.run(self.db,self.products,evening+dt.timedelta(days=1),self.client)),2)
                return True
            self.assertTrue(message_diet.scheduled(deliver,self.db,evening+dt.timedelta(days=1)))
            self.assertIn('3 listings ki kotha title',sent[0])
            self.assertIn('/next',sent[0])  # X26: compact Sunday memo must coexist with the delivered report.
            self.assertEqual(retitle.evening_line(self.db,evening+dt.timedelta(days=1)),'2 listings ki kotha title')

    def test_failed_evening_delivery_preserves_pending_retitle_report(self):
        import message_diet
        retitle.run(self.db,self.products,NOW,self.client)
        with patch('product_builder.PRODUCTS_DIR',str(self.products)):
            self.assertFalse(message_diet.scheduled(lambda text:False,self.db,NOW.replace(hour=14)))
        self.assertEqual(retitle.evening_line(self.db,NOW+dt.timedelta(days=1)),'3 listings ki kotha title')

    def test_native_api_updates_only_name_description_and_reads_all_pages(self):
        def response(data):return io.BytesIO(json.dumps(data).encode())
        opener=Mock(side_effect=[response(dict(success=True,product=dict(id='p/12'))),
                                 response(dict(success=True,products=[dict(id='one')],next_page_key='next')),
                                 response(dict(success=True,products=[dict(id='two')]))])
        api=gumroad_api.Client('unused',opener=opener)
        api.update_product('p/12',name='Families Budget Spreadsheet',description='<p>Buyer files</p>')
        request=opener.call_args.args[0]
        self.assertEqual(request.method,'PUT');self.assertTrue(request.full_url.endswith('/products/p%2F12'))
        self.assertEqual(set(json.loads(request.data)),{'name','description'})
        self.assertEqual(len(api.list_products()),2)
        self.assertIn('page_key=next',opener.call_args.args[0].full_url)
