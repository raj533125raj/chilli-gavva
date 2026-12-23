import datetime as dt
import json
from unittest.mock import Mock, patch
import free_sample
import gumroad_api
import gumroad_autolist as auto
import gumroad_samples as samples
import listing_builder
import sample_pdf
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture
from tests.test_cxda_api import response

class FreeSamples(ReadyPacksFixture):
    PACKS=((51,'sheets'),)
    def setUp(self):
        super().setUp()
        for pack in (self.products/'upload').iterdir():
            (pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
        tg_listed.set_listed(51,'https://gumroad.com/l/paid',self.db,self.ctx['now'])
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        self.client=Mock()
        self.client.list_products.return_value=[]
        self.client.create_product.side_effect=lambda **kw:{'id':kw['permalink'],'url':'https://gumroad.com/l/'+kw['permalink']}
        from tests.t3_store import keep_pictures;keep_pictures(self.client)   # T3-A-1

    def test_real_sample_three_pages_link_zero_price_shared_cap_and_no_repeat(self):
        found=samples.choices(self.db,self.products,self.ctx['now'])
        self.assertEqual(len(found),1);sample=found[0]
        self.assertEqual(sample.price,0);self.assertEqual(sample.sample_parent,51)
        for section in ('WHAT YOU GET','WHO IT IS FOR','HOW IT WORKS','FORMAT + COMPATIBILITY','LICENSE','DELIVERY','FAQ'):
            self.assertIn(section,sample.description)
        self.assertEqual(sample.description.count('Q:'),3)
        self.assertIn('Instant download',sample.description)
        self.assertEqual(len(sample_pdf.pdf_pages(sample.pack/'sample.pdf')),3)
        meta=json.loads((sample.pack/'sample.json').read_text())
        self.assertEqual(len(meta['source_pages']),2)
        samples.check(sample.pack,'https://gumroad.com/l/paid')
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_daily VALUES(?,?)',(auto.local_day(self.ctx['now']),51))
        got=auto.run(self.db,self.products,self.ctx['now'],self.client,self.texts.append)
        self.assertEqual(got,[sample.aid],self.texts)
        self.assertEqual(auto.listed_today(self.db,self.ctx['now']),1)
        kwargs=self.client.create_product.call_args.kwargs
        self.assertEqual(kwargs['price'],0);self.assertTrue(kwargs['customizable_price'])
        self.assertFalse(kwargs['published']);self.assertIn('Full version',kwargs['description'])
        self.assertEqual(auto.run(self.db,self.products,self.ctx['now']+dt.timedelta(days=1),self.client,self.texts.append),[])
        self.assertEqual(self.client.create_product.call_count,1)
        self.assertIn(51,free_sample.links(self.db))
        self.assertIn('disable chesanu',auto.change_listing(sample.aid,False,self.db,self.products,client=self.client))
        self.assertNotIn(51,free_sample.links(self.db))
        self.assertTrue(tg_listed.get_listed(51,self.db))

    def test_samples_are_not_starved_by_a_continuous_paid_backlog(self):
        import dataclasses
        parent=auto.choices(self.db,self.products,self.ctx['now'])[0]
        pending=dataclasses.replace(parent,aid=99,name='Other ready paid pack')
        with patch.object(auto,'choices',return_value=[parent,pending]):
            today=auto.available(self.db,self.products,self.ctx['now'])
            self.assertEqual([p.aid for p in today],[99])
            tomorrow=auto.available(self.db,self.products,self.ctx['now']+dt.timedelta(days=1))
            self.assertTrue(tomorrow[0].sample_parent)
            self.assertEqual(tomorrow[0].sample_parent,51)
            self.assertEqual(tomorrow[-1].aid,99)
            self.assertEqual(len(samples.rows(self.db)),1)

    def test_off_pause_unlisted_free_parent_or_used_slots_do_not_upload(self):
        for flag in ('enabled','owner_off'):
            auto.put(flag,flag=='owner_off',self.db)
            self.assertEqual(auto.run(self.db,self.products,self.ctx['now'],self.client,self.texts.append),[])
            auto.put(flag,flag=='enabled',self.db)
        with patch.object(auto.guardrails,'automation_allowed',return_value=False):
            self.assertEqual(samples.choices(self.db,self.products),[])
        with auto.connect(self.db) as conn:
            for aid in (11,12):conn.execute('INSERT INTO gumroad_daily VALUES(?,?)',(auto.local_day(self.ctx['now']),aid))
        self.assertEqual(auto.run(self.db,self.products,self.ctx['now'],self.client,self.texts.append),[])
        self.client.upload_file.assert_not_called()
        tg_listed.remove_listed(51,self.db)
        self.assertEqual(samples.choices(self.db,self.products),[])

    def test_parent_gate_and_sample_content_tamper_refused(self):
        sample=samples.choices(self.db,self.products)[0]
        (sample.pack/'README.txt').write_text('missing link')
        import zipfile
        with zipfile.ZipFile(sample.pack/'product.zip','w') as archive:
            for name in ('sample.pdf','README.txt','LICENSE.txt'):archive.write(sample.pack/name,name)
        with self.assertRaisesRegex(ValueError,'link missing'):samples.check(sample.pack,'https://gumroad.com/l/paid')

class FreeSampleAPI(__import__('unittest').TestCase):
    def test_official_create_has_pwyw_minimum_zero(self):
        opener=Mock(return_value=response({'success':True,'product':{'id':'sample'}}))
        client=gumroad_api.Client('private-'+'fake-value',opener=opener)
        client.create_product(name='Free sample',description='Three PDF pages',price=0,file_url='https://files.example.com/sample',customizable_price=True)
        data=json.loads(opener.call_args.args[0].data)
        self.assertEqual(data['price'],0);self.assertEqual(data['customizable_price'],'true')
        self.assertEqual(data['suggested_price_cents'],0)
