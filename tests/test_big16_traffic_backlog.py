"""Unlisted backlog packs cannot crowd published products out of traffic slots."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import gumroad_autolist as auto
import selltest_posts


class ListedTraffic(unittest.TestCase):
    def test_large_backlog_keeps_all_automatic_slots_on_linked_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/'robot.db')
            auto.put('enabled',True,db);auto.put('probe',{'ok':True},db)
            start='2026-11-29'
            packs=[{'id':i,'title':'Weekly Work Planner','folder':str(i)+'-planner','start_day':start} for i in range(1,9)]
            items=[{'post_id':str(i),'pack_id':str(i)+'-planner','channel':'pinterest','title':'Work Planner',
                    'description':'Digital planner pages','link':'https://gumroad.com/l/pack-'+str(i),
                    'asset':'pin.png','ready':True} for i in (1,2)]
            with patch('tg_listed.all_listed',return_value=[{'id':i,'url':'https://gumroad.com/l/pack-'+str(i)} for i in (1,2)]), \
                    patch('free_sample.links',return_value={}),patch.object(selltest_posts,'_assets'), \
                    patch.object(selltest_posts.planner,'ready_items',return_value=items), \
                    patch('selltest_learning.rules',return_value=[]):
                plan=selltest_posts.build(tmp,{'start_day':start,'packs':packs},[],db,dt.datetime(2026,11,30,7,tzinfo=dt.timezone.utc))
            today=[r for r in plan if r['date']=='2026-11-30' and r['channel']=='pinterest']
            self.assertEqual(len(today),3)
            self.assertTrue(all(r['ready'] and r['pack_id'] in {'1-planner','2-planner'} for r in today))


if __name__=='__main__':unittest.main()
