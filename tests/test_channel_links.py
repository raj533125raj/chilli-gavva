import json
from pathlib import Path
import unittest
from unittest.mock import Mock,patch
import gumroad_autolist as auto
import public_channel
import listed_site
import tg_listed
import pinterest_api
import post_planner
import pin_ready
from tests.test_cxcd_listing import ReadyPacksFixture

ROOT=Path(__file__).resolve().parents[1]


class ChannelLinks(ReadyPacksFixture):
    PACKS=((51,'sheets'),)

    def test_site_home_niche_and_product_link_channel_and_off_removes_it(self):
        tg_listed.set_listed(51,'https://gumroad.com/l/paid',self.db,self.ctx['now'])
        auto.put('public_channel','@buyer_packs',self.db)
        site=self.products/'public';listed_site.build(self.db,site,self.products)
        pages=list(site.rglob('index.html'))
        self.assertGreaterEqual(len(pages),3)
        for page in pages:self.assertIn('href="https://t.me/buyer_packs"',page.read_text())
        auto.put('public_channel','',self.db);listed_site.build(self.db,site,self.products)
        for page in site.rglob('index.html'):self.assertNotIn('https://t.me/',page.read_text())


class PinLinks(unittest.TestCase):
    @unittest.skipUnless(__import__('mockups').available(),'Pillow required')
    def test_actual_pin_runner_adds_channel_to_description_and_keeps_store_link(self):
        from tests.test_cxdc_pinterest import Pinterest,NOW
        fixture=Pinterest();fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.ready_plan();auto.put('public_channel','@buyer_packs',fixture.db)
        client=Mock();client.create_pin.return_value='pin-channel'
        with patch.object(post_planner,'refresh_ready_plan'),patch.object(pin_ready,'check_pins',return_value=[]):
            result=pinterest_api.run(fixture.db,fixture.products,NOW,fixture.env,client,lambda text:True)
        self.assertTrue(result)
        args=client.create_pin.call_args.args
        self.assertIn('https://t.me/buyer_packs',args[1]);self.assertEqual(args[2],'https://gumroad.com/l/planner')
        self.assertLessEqual(len(public_channel.pin_description('x'*1000,fixture.db)),800)
        auto.put('public_channel','',fixture.db)
        self.assertEqual(public_channel.pin_description('Original description',fixture.db),'Original description')

    def test_owner_guide_is_exactly_five_lines_and_one_next(self):
        text=(ROOT/'docs/CHANNEL-TENGLISH.md').read_text()
        self.assertEqual(len(text.splitlines()),5);self.assertEqual(text.count('Next:'),1)
        self.assertIn('/channel off',text)


if __name__=='__main__':unittest.main()
