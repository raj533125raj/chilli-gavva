import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import guardrails
import listed_site
import site_builder
import tg_listed
from tests.test_cxcd_listing import ReadyPacksFixture


class ListedPages(ReadyPacksFixture):
    def test_real_listed_pack_page_and_undo_remove_public_page(self):
        site=self.products/'public'
        tg_listed.set_listed(51,'https://gumroad.com/l/real-pack',self.db,self.ctx['now'])
        slugs=listed_site.build(self.db,site,self.products)
        self.assertEqual(slugs,['listed-51'])
        page=(site/'listed-51/index.html').read_text()
        self.assertIn('https://gumroad.com/l/real-pack',page)
        self.assertIn('<title>',page);self.assertIn('name="description"',page)
        self.assertTrue((site/'listed-51/cover.png').is_file())
        listed_site.selltest_site.public_check(page)
        tg_listed.remove_listed(51,self.db)
        self.assertEqual(listed_site.build(self.db,site,self.products),[])
        self.assertFalse((site/'listed-51').exists())
    def test_bot_does_not_publish_approved_article(self):
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(99,'public_draft','Private article','Never publish automatically','approved')")
        tg_listed.set_listed(51,'https://gumroad.com/l/real-pack',self.db)
        site=self.products/'public'
        stale=site/'old-article';stale.mkdir(parents=True);(stale/'index.html').write_text('Never publish automatically')
        with patch.dict(os.environ,GITHUB_ACTOR='github-actions[bot]'):
            self.assertEqual(site_builder.build(self.db,site,self.products),['listed-51'])
        self.assertNotIn('Never publish',str([p.read_text() for p in site.rglob('*.html')]))


class Dispatch(unittest.TestCase):
    def test_dispatch_after_save_uses_existing_workflow_and_suppresses_same_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db');listed_site.auto.put('pages_catalog','digest',db)
            # CXLB-1: automatic publish needs the owner's /site auto on and a recorded request.
            import site_seo
            self.assertFalse(listed_site.dispatch(db,{'GITHUB_TOKEN':'x','GITHUB_REPOSITORY':'owner/robot'},Mock()))
            site_seo.set_auto(True,db);site_seo.request(db)
            env={'GITHUB_TOKEN':'private-'+'fake','GITHUB_REPOSITORY':'owner/robot','LISTED_STATE_SHA':'revision'}
            done=io.BytesIO(b'');done.status=204
            opener=Mock(side_effect=[io.BytesIO(json.dumps({'workflow_runs':[]}).encode()),done])
            self.assertTrue(listed_site.dispatch(db,env,opener,lambda text:None))
            payload=json.loads(opener.call_args.args[0].data)
            self.assertEqual(payload,{'ref':'main','inputs':{'publish_approved':True}})
            opener=Mock(return_value=io.BytesIO(json.dumps({'workflow_runs':[{'head_sha':'revision','status':'queued'}]}).encode()))
            self.assertFalse(listed_site.dispatch(db,env,opener));self.assertEqual(opener.call_count,1)
