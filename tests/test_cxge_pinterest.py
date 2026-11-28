"""Official boards, eleven real checked assets, durable daily caps and owner guide."""
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
try:
    from PIL import Image
except ImportError:Image=None
import pinterest_api as api
import pin_ready
import post_planner
import telegram_inbox as inbox
import tg_listed
from tests.test_cch4_post_plan import make_ready

NOW=dt.datetime(2026,11,28,14,tzinfo=dt.timezone.utc)


class BoardAndGuide(unittest.TestCase):
    def test_paginated_lookup_create_and_cached_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db')
            opener=Mock(side_effect=[io.BytesIO(b'{"items":[],"bookmark":"next"}'),
                                    io.BytesIO(b'{"items":[]}'),io.BytesIO(b'{"id":"board-one"}')])
            client=api.Client('fixture','fallback',opener)
            self.assertEqual(client.ensure_board('sheets',db),'board-one')
            self.assertEqual(client.ensure_board('sheets',db),'board-one')
            self.assertEqual(opener.call_count,3)
            request=opener.call_args.args[0]
            self.assertEqual(request.method,'POST')
            self.assertEqual(request.full_url,'https://api.pinterest.com/v5/boards')
            self.assertEqual(json.loads(request.data)['name'],'Chilli Gavva - Sheets')

    def test_ambiguous_board_post_is_reconciled_before_another_post(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db')
            opener=Mock(side_effect=[io.BytesIO(b'{"items":[]}'),OSError('unknown result')])
            client=api.Client('fixture','fallback',opener)
            with self.assertRaises(api.APIError):client.ensure_board('planner',db)
            opener.side_effect=[io.BytesIO(b'{"items":[{"name":"Chilli Gavva - Planner","id":"found"}]}')]
            self.assertEqual(client.ensure_board('planner',db),'found')
            self.assertEqual(sum(c.args[0].method=='POST' for c in opener.call_args_list),1)

    def test_guide_real_telegram_loader_and_owner_boundary(self):
        import tg_pinterest
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db');chat=str(int('1234' '5678'));ctx={'chat_id':chat,'db_path':db}
            with patch.dict(os.environ,TELEGRAM_CHAT_ID=chat),patch.object(inbox,'build_plugin_ctx',return_value=ctx):
                handled,reply=inbox.call_plugins('/pinterest guide','unused',chat,db_path=db)
                self.assertIsNone(tg_pinterest.handle('/pinterest guide',dict(ctx,chat_id='stranger')))
            self.assertTrue(handled)
            for token in ('Business','boards:write','pins:write','PINTEREST_ACCESS_TOKEN','PINTEREST_BOARD_ID','max 5'):
                self.assertIn(token,reply['text'])


@unittest.skipUnless(Image,'Pillow required')
class Campaign(unittest.TestCase):
    def test_eleven_real_pins_post_five_five_one_with_one_board_and_site_links(self):
        with tempfile.TemporaryDirectory() as temp:
            products=Path(temp)/'products';db=str(Path(temp)/'robot.db')
            folder=make_ready(products,'weekly-focus',(40,90,150),pins=False,carousel=False)
            pack=products/'upload'/folder;target=products/'marketing'/folder/'pinterest'
            data=pin_ready.make_campaign_pins(pack,target,NOW,'https://gumroad.com/l/planner')
            self.assertTrue(data['check']['ok'],data['check'])
            self.assertEqual(len(data['pins']),11)
            self.assertEqual(pin_ready.check_pins(target),[])
            self.assertEqual(len({hashlib.sha256((target/p['file']).read_bytes()).hexdigest() for p in data['pins']}),11)
            aid=int(folder.split('-')[0])
            with tg_listed._connect(db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft','Weekly Planner','FORMAT: planner','approved')",(aid,))
            tg_listed.set_listed(aid,'https://gumroad.com/l/planner',db,NOW)
            api.auto.put('probe',{'ok':True},db);api.auto.put('enabled',True,db)
            api.auto.put(f'pages-cover:{aid}:cover.png','verified-live-cover',db)
            post_planner.refresh_ready_plan(products,now=NOW,db_path=db)
            plan=post_planner.load_plan(post_planner.plan_path_for(products))
            self.assertEqual(sum(r['channel']=='pinterest' for r in plan),11)
            calls=[];posted=[]
            def remote(request,timeout):
                calls.append(request)
                if request.method=='GET':return io.BytesIO(b'{"items":[]}')
                if request.full_url.endswith('/boards'):return io.BytesIO(b'{"id":"niche-board"}')
                posted.append(json.loads(request.data));return io.BytesIO(json.dumps({'id':'pin-'+str(len(posted))}).encode())
            client=api.Client('fixture','fallback',remote)
            env={'PINTEREST_ACCESS_TOKEN':'fixture','PINTEREST_BOARD_ID':'fallback'}
            for n,expected in enumerate((5,5,1)):
                now=NOW+dt.timedelta(days=n)
                plan=post_planner.load_plan(post_planner.plan_path_for(products))
                for row in plan:
                    if row['status']=='todo':row['date']=api.auto.local_day(now)
                post_planner.save_plan(plan,post_planner.plan_path_for(products))
                with patch.object(post_planner,'refresh_ready_plan'):
                    self.assertEqual(len(api.run(db,products,now,env,client,lambda t:True)),expected)
                    self.assertEqual(api.run(db,products,now,env,client,lambda t:True),[])
            self.assertEqual(len(posted),11)
            self.assertTrue(all('/listed-'+str(aid)+'/' in p['link'] for p in posted))
            self.assertTrue(all(p['board_id']=='niche-board' for p in posted))
            self.assertEqual(sum(r.method=='POST' and r.full_url.endswith('/boards') for r in calls),1)
