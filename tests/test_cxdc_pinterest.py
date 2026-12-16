import base64
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from urllib.error import HTTPError,URLError
try:
    from PIL import Image
except ImportError:Image=None
import pinterest_api as pin
import post_planner
import pin_ready
import tg_listed

NOW=dt.datetime(2026,11,27,19,tzinfo=dt.timezone.utc)


@unittest.skipUnless(Image,'Pillow required')
class Pinterest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.products=Path(temp.name)/'products';self.products.mkdir();self.db=str(Path(temp.name)/'robot.db');self.image=self.products/'pin.png'
        Image.new('RGB',(80,100),'white').save(self.image)
        self.env={'PINTEREST_ACCESS_TOKEN':'private-'+'fake','PINTEREST_BOARD_ID':'board'}
        pin.auto.put('probe',{'ok':True},self.db);pin.auto.put('enabled',True,self.db)
    def test_off_without_both_credentials(self):
        client=Mock()
        for env in ({},{'PINTEREST_ACCESS_TOKEN':'fake'},{'PINTEREST_BOARD_ID':'board'}):
            self.assertEqual(pin.run(self.db,self.products,NOW,env,client),[])
        client.create_pin.assert_not_called()
        pin.auto.put('enabled',False,self.db)
        self.assertEqual(pin.run(self.db,self.products,NOW,self.env,client),[])
        client.create_pin.assert_not_called()
    def test_official_payload_and_no_token_in_errors(self):
        opener=Mock(return_value=io.BytesIO(b'{"id":"pin-one"}'))
        client=pin.Client(self.env['PINTEREST_ACCESS_TOKEN'],'board',opener)
        self.assertEqual(client.create_pin('Planner','Real planner files','https://gumroad.com/l/planner?access_token=private-query',self.image),'pin-one')
        request=opener.call_args.args[0];data=json.loads(request.data)
        self.assertEqual(request.full_url,'https://api.pinterest.com/v5/pins')
        self.assertEqual(data['media_source']['source_type'],'image_base64')
        self.assertEqual(data['link'],'https://gumroad.com/l/planner?utm_source=pins&utm_medium=social&utm_campaign=selltest')
        self.assertEqual(base64.b64decode(data['media_source']['data']),self.image.read_bytes())
        for code,reason in ((401,'token'),(403,'trial-access'),(429,'rate limit')):
            opener.side_effect=HTTPError('https://api.pinterest.com/'+self.env['PINTEREST_ACCESS_TOKEN'],code,'',{},None)
            with self.assertRaises(pin.APIError) as caught:client.create_pin('Planner','Files','https://gumroad.com/l/planner',self.image)
            self.assertIn(reason,str(caught.exception));self.assertNotIn(self.env['PINTEREST_ACCESS_TOKEN'],str(caught.exception))
    def test_missing_id_timeout_and_bad_link(self):
        opener=Mock(return_value=io.BytesIO(b'{}'));client=pin.Client('fake','board',opener)
        for side in (None,URLError('private-message')):
            opener.side_effect=side
            with self.assertRaises(pin.APIError):client.create_pin('Planner','Files','https://gumroad.com/l/planner',self.image)
        with self.assertRaises(pin.APIError):client.create_pin('Planner','Files','https://evil.example.com',self.image)
    def ready_plan(self):
        with tg_listed._connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(1,'public_draft','Planner','{}','approved')")
        tg_listed.set_listed(1,'https://gumroad.com/l/planner',self.db,NOW)
        day=pin.auto.local_day(NOW)
        rows=[{'day':1,'date':day,'channel':'pinterest','status':'todo','ready':True,'title':f'Planner page {i}',
               'description':'Real planner files','link':'https://gumroad.com/l/planner','asset':str(self.image),'pack_id':'1-planner'} for i in range(7)]
        path=post_planner.plan_path_for(self.products);post_planner.save_plan(rows,path)
        (self.image.parent/pin_ready.META_FILE).write_text(json.dumps({'pins':[dict(r,file=self.image.name) for r in rows]}))
        return path
    def test_five_daily_reservations_replay_and_plan_receipts(self):
        path=self.ready_plan()
        client=Mock();client.create_pin.side_effect=[f'pin-{i}' for i in range(5)];messages=[]
        with patch.object(post_planner,'refresh_ready_plan'),patch.object(pin_ready,'check_pins',return_value=[]):
            self.assertEqual(len(pin.run(self.db,self.products,NOW,self.env,client,messages.append)),5)
            self.assertEqual(pin.run(self.db,self.products,NOW,self.env,client,messages.append),[])
        self.assertEqual(client.create_pin.call_count,5)
        self.assertEqual(sum(r['status']=='done' for r in post_planner.load_plan(path)),5)
    def test_owner_off_during_batch_stops_after_the_inflight_pin(self):
        path=self.ready_plan();client=Mock();messages=[]
        def create(*args):
            pin.auto.put('enabled',False,self.db)
            return 'pin-first'
        client.create_pin.side_effect=create
        with patch.object(post_planner,'refresh_ready_plan'),patch.object(pin_ready,'check_pins',return_value=[]):
            self.assertEqual(pin.run(self.db,self.products,NOW,self.env,client,messages.append),['pin-first'])
        self.assertEqual(client.create_pin.call_count,1)
        self.assertEqual(sum(r['status']=='done' for r in post_planner.load_plan(path)),1)

    def test_actual_checked_pin_assets_reach_runner(self):
        from tests.test_cch4_post_plan import make_ready
        folder=make_ready(self.products,'weekly-focus',(40,90,150),carousel=False)
        aid=int(folder.split('-')[0])
        with tg_listed._connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft','Planner','{}','approved')",(aid,))
        tg_listed.set_listed(aid,'https://example.gumroad.com/l/planner',self.db,NOW)
        client=Mock();client.create_pin.return_value='pin-real';messages=[]
        result=pin.run(self.db,self.products,NOW,self.env,client,messages.append)
        self.assertTrue(result,messages)
        self.assertTrue(Path(client.create_pin.call_args.args[3]).is_file())
