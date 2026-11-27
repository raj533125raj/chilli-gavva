import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import gumroad_autolist as auto
import gumroad_sales
import money_loop as m

NOW=dt.datetime(2026,11,27,7,tzinfo=dt.timezone.utc)


class MoneyLoop(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.db=str(self.root/'private.db')
        with auto.connect(self.db) as conn:
            gumroad_sales.schema(conn)
            for aid in (51,52,53):
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-20','listed',?,'https://gumroad.com/l/pack','sheets','Families Budget Spreadsheet Records')",(aid,str(aid)))
                folder=self.root/'upload'/f'{aid}-pack';folder.mkdir(parents=True)
                (folder/'listing-profile.private.json').write_text(json.dumps({'price_cents':int('1'+'00'),'currency':'usd'}))
            for sid,aid,day,active in [('s1',51,'2026-11-27',1),('s2',51,'2026-11-26',1),('refund',52,'2026-11-27',0),('outside',52,'2026-11-01',1)]:
                conn.execute('INSERT INTO gumroad_sales VALUES(?,?,?,?,?, ?,1)',(sid,aid,day,day,1,active))
        self.enterContext(patch('selltest.active',return_value={'packs':[{'id':aid,'start_day':'2026-11-20'} for aid in (51,52,53)]}))
    def test_fake_sales_counts_best_pack_and_one_private_idea_each(self):
        result=m.snapshot(self.db,self.root,NOW)
        self.assertEqual(result['listed_total'],3);self.assertEqual(result['sales_today'],1)
        self.assertEqual(result['best']['id'],51)
        self.assertEqual(result['packs'][0]['test_sales'],2)
        self.assertEqual({r['id'] for r in result['suggestions']},{52,53})
        for aid in (52,53):
            profile=json.loads((self.root/'upload'/f'{aid}-pack/listing-profile.private.json').read_text())
            self.assertEqual(profile['price_cents'],int('1'+'00'))
            self.assertEqual(profile['money_loop_review']['id'],aid)
        text=m.text(self.db,self.root,NOW)
        self.assertIn('Ammakalu',text);self.assertIn('14-day test',text)
        self.assertNotIn('price_cents',text);self.assertNotIn('refund',text)
    def test_daily_private_pages_are_short_once_and_quiet_at_night(self):
        state={};messages=[]
        get=lambda k,d,db:state.get(k,d)
        put=lambda k,v,db:state.__setitem__(k,v)
        send=lambda text:messages.append(text) or True
        self.assertTrue(m.maybe_send(send,get,put,self.db,self.root,NOW))
        self.assertFalse(m.maybe_send(send,get,put,self.db,self.root,NOW))
        self.assertTrue(all(len(t.splitlines())<=15 and 'Next:' in t for t in messages))
        self.assertFalse(m.maybe_send(send,get,put,self.db,self.root,NOW.replace(hour=19)))
