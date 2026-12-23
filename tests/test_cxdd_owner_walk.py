import json
from unittest.mock import Mock,patch
import daily_report
import gumroad_api
import gumroad_autolist as auto
import gumroad_sales
from listing_builder import PROFILE
import selltest
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture


class OwnerWalk(ReadyPacksFixture):
    PACKS=((1,'sheets'),(2,'resume'))

    def test_probe_switch_two_listings_status_undo_sale_and_daily_report(self):
        for pack in (self.products/'upload').iterdir():
            (pack/PROFILE).write_text(json.dumps({'price_cents':int('3'+'00')}))
        messages=[]
        def send(text):messages.append(str(text));return True
        self.ctx['send_text']=send
        self.assertFalse(auto.probe(self.db,self.products,self.ctx['now'],gumroad_api.Client(''),send))
        self.assertIn('token ledu',messages[-1]);self.assertFalse(auto.enabled(self.db))
        client=Mock()
        client.list_products.return_value=[]
        client.create_product.side_effect=lambda **kw:{'id':kw['permalink'],'short_url':'https://gumroad.com/l/'+kw['permalink'],'published':False}
        client.get_product.side_effect=lambda pid:{'id':pid,'published':False}
        from tests.t3_store import keep_pictures;keep_pictures(client)   # T3-A-1
        self.assertTrue(auto.probe(self.db,self.products,self.ctx['now'],client,send))
        client.enable.assert_not_called();client.delete.assert_called_once()
        self.assertFalse(auto.enabled(self.db))
        with patch.object(auto,'Client',return_value=client),patch.object(auto,'configured_token',return_value='fake'):
            reply=self.call('/autolist on');messages.append(reply.get('text',''))
            self.assertTrue(auto.enabled(self.db))
            self.assertEqual(set(auto.run(self.db,self.products,self.ctx['now'],client,send)),{1,2},messages)
            self.assertEqual(set(tg_listed.listed_ids(self.db)),{1,2})
            reply=self.call('/autolist status');messages.append(reply.get('text',''))
            self.assertIn('Robot list chesindi: 2',messages[-1])
            first_start=next(p['start_day'] for p in selltest.active(self.db)['packs'] if p['id']==1)
            reply=self.call('/unlist 1');messages.append(reply.get('text',''))
            self.assertFalse(tg_listed.is_listed(1,self.db));client.disable.assert_called_with('pack-1')
        client.list_sales.return_value={'sales':[{'id':'sale-walk','product_id':'pack-1','created_at':self.ctx['now'].isoformat()}]}
        self.assertEqual(gumroad_sales.watch(self.db,self.ctx['now'],client,send),1)
        self.assertEqual(gumroad_sales.watch(self.db,self.ctx['now'],client,send),0)
        self.assertTrue(any('Sale vachindi 🎉' in text for text in messages))
        report=daily_report.daily_text(self.db,self.ctx['now'],status_fn=lambda:{},products_dir=self.products)
        messages.append(report)
        self.assertIn('Robot list chesindi:',report);self.assertIn('Sales 1',report)
        self.assertIn('Robot list chesindi: 2',report)
        self.assertEqual(next(p['start_day'] for p in selltest.active(self.db)['packs'] if p['id']==1),first_start)
        for text in messages:
            if not text:continue
            self.assertLessEqual(len(text.splitlines()),15,text)
            self.assertTrue(any(line.startswith('Next:') or 'Next:' in line for line in text.splitlines()),text)
            self.assertNotIn('Bearer ',text)
            self.assertNotIn('Traceback',text)
