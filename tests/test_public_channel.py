"""Public posts use only checked listing fields, with independent durable caps."""
import datetime as dt
import json
from pathlib import Path
import shutil
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import public_channel as channel
from tests.test_message_receipts import Refs


class BuyerChannel(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.db=str(self.root/'robot.db');self.products=self.root/'products'
        self.products.mkdir();self.now=dt.datetime(2026,11,29,6,30,tzinfo=dt.timezone.utc)
        auto.put('public_channel','@buyer_packs',self.db);auto.put('enabled',True,self.db);auto.put('probe',{'ok':True},self.db)
        self.gate=patch('guardrails.automation_allowed',return_value=True);self.gate.start();self.addCleanup(self.gate.stop)
    def listing(self,aid,sample=False):
        cover=self.products/(str(aid)+'.png')
        try:from PIL import Image
        except ImportError:self.skipTest('Pillow required for real cover')
        Image.new('RGB',(600,600),'white').save(cover)
        pack=SimpleNamespace(aid=aid,name='Weekly Work Planner PDF',cover_path=cover,sample_parent=1 if sample else 0)
        url='https://gumroad.com/l/pack-'+str(aid)
        with auto.connect(self.db) as conn:
            conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                         (aid,1,'2026-11-29','listed','product-'+str(aid),url,'planner',pack.name))
        channel.enqueue(pack,url,'product-'+str(aid),self.db,self.products)
        return pack
    def test_owner_command_reachable_via_real_plugin_router(self):
        import telegram_inbox as inbox
        owner=str(int('1234' '5678'))
        ready={'state':'ready','name':'@buyer_packs','id':-1,'members':2,'pin':True,'info':True,'photo':False,'about':''}
        with patch.dict('os.environ',{'TELEGRAM_CHAT_ID':owner}),patch('channel_check.look',return_value=ready):
            for command in ('/channel @buyer_packs','/channel status','/channel off'):
                handled,result=inbox.call_plugins(command,'fixture',owner,db_path=self.db)
                self.assertTrue(handled);self.assertLessEqual(len(result['text'].splitlines()),5)
                self.assertEqual(result['text'].count('Next:'),1)
            self.assertEqual(channel.username(self.db),'')
            handled,result=inbox.call_plugins('/channel @stranger','fixture','other',db_path=self.db,plugins=[__import__('tg_channel')])
            self.assertFalse(handled)
            self.assertEqual(channel.username(self.db),'')
    def test_new_paid_and_sample_only_three_posts_then_next_day_and_off(self):
        for aid in range(1,6):self.listing(aid,sample=aid==2)
        sent=[]
        def send(target,path,text):sent.append((target,path,text));return True
        self.assertEqual(channel.run(self.db,self.products,self.now,send),[1,2,3])
        self.assertEqual(channel.run(self.db,self.products,self.now,send),[])
        self.assertEqual(channel.run(self.db,self.products,self.now+dt.timedelta(days=1),send),[4,5])
        self.assertEqual(len(sent),5)
        self.assertIn('two real content pages',sent[1][2])
        self.assertTrue(all(target=='@buyer_packs' and len(text.splitlines())==4 for target,_,text in sent))
        auto.put('public_channel','',self.db)
        self.assertEqual(channel.run(self.db,self.products,self.now,send),[])
    def test_stale_database_and_uncertain_delivery_never_repeat(self):
        self.listing(1);old=self.root/'old.db';shutil.copy2(self.db,old)
        sent=[]
        def fail(*args):sent.append(args);raise TimeoutError('ambiguous')
        channel.run(self.db,self.products,self.now,fail)
        shutil.copy2(old,self.db)
        channel.run(self.db,self.products,self.now,fail)
        self.assertEqual(len(sent),1)
    def test_remote_ledger_caps_and_deduplicates_without_public_or_private_text(self):
        api=Refs()
        for aid in range(1,6):
            result=channel.claim('@buyer_packs',str(aid)*64,'2026-11-29',env={},api=api)
            self.assertEqual(result,'reserved' if aid<=3 else 'cap')
        self.assertEqual(channel.claim('@buyer_packs','1'*64,'2026-11-30',env={},api=api),'duplicate')
        self.assertEqual(channel.claim('@buyer_packs','4'*64,'2026-11-30',env={},api=api),'reserved')
        self.assertNotIn('buyer_packs',''.join(api.refs))
    def test_actual_telegram_photo_transport_uses_public_channel_and_public_caption(self):
        self.listing(1)
        import telegram_inbox
        with patch('notify._telegram_configured',return_value=(True,'fixture','owner')), patch.object(
                telegram_inbox,'_call_multipart',return_value={'ok':True}) as send:
            self.assertEqual(channel.run(self.db,self.products,self.now),[1])
            args=send.call_args.args
            self.assertEqual(args[1],'sendPhoto')
            self.assertEqual(args[2]['chat_id'],'@buyer_packs')
            self.assertIn('https://gumroad.com/l/pack-1',args[2]['caption'])
            self.assertIn('photo',args[3])

    def test_plain_alias_never_echoes_unchecked_values_or_changes_settings(self):
        import tg_channel
        owner=str(int('1234' '5678'))
        private='private-'+'x'*40
        with patch.dict('os.environ',{'TELEGRAM_CHAT_ID':owner}):
            result=tg_channel.handle('channel '+private,{'chat_id':owner,'db_path':self.db})
            self.assertNotIn(private,result['text'])
            self.assertEqual(channel.username(self.db),'@buyer_packs')

    def test_no_owner_text_money_bad_urls_or_outside_cover_can_enter(self):
        pack=self.listing(1)
        for title in ('name@example.com','Private https://example.com','Bad <markup>'):
            pack.name=title
            with self.assertRaises(ValueError):channel.caption(pack,'https://gumroad.com/l/pack')
        pack.name='Weekly Planner PDF';pack.cover_path=self.root/'private.png';pack.cover_path.write_bytes(b'private')
        with self.assertRaises(ValueError):channel.enqueue(pack,'https://gumroad.com/l/pack','bad',self.db,self.products)
        with self.assertRaises(ValueError):channel.caption(pack,'https://example.com/private')


if __name__=='__main__':unittest.main()

from tests.test_cxcd_listing import ReadyPacksFixture


class RealListingChannel(ReadyPacksFixture):
    PACKS=((51,'sheets'),)

    def test_actual_paid_and_free_listing_enqueue_real_cover_and_send_only_public_copy(self):
        from unittest.mock import Mock
        import listing_builder
        import telegram_inbox
        for pack in (self.products/'upload').iterdir():
            (pack/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
        auto.put('public_channel','@buyer_packs',self.db)
        auto.put('probe',{'ok':True},self.db);auto.put('enabled',True,self.db)
        client=Mock()
        client.list_products.return_value=[]
        client.create_product.side_effect=lambda **kw:{'id':kw['permalink'],'url':'https://gumroad.com/l/'+kw['permalink']}
        from tests.t3_store import keep_pictures;keep_pictures(client)   # T3-A-1
        with patch('notify._telegram_configured',return_value=(True,'fixture','owner')), patch.object(
                telegram_inbox,'send_photo',return_value=True) as photos:
            listed=auto.run(self.db,self.products,self.ctx['now'],client,self.texts.append)
            self.assertEqual(listed[0],51)
            self.assertEqual(len(listed),2)
            import gumroad_samples
            self.assertEqual(gumroad_samples.rows(self.db)[0]['aid'],listed[1])
            self.assertEqual(photos.call_count,2)
            for call in photos.call_args_list:
                self.assertEqual(call.args[1],'@buyer_packs')
                self.assertTrue(Path(call.args[2]).is_file())
                self.assertNotIn('Draft:',call.kwargs['caption'])
                self.assertNotIn('Undo:',call.kwargs['caption'])
