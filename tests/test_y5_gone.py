"""Y5 list: a product was deleted in the shop by mistake: the robot notices, says it once, and there is a way back."""
import datetime as dt
from pathlib import Path
from unittest.mock import patch
import unittest

import gumroad_autolist as auto
from gumroad_api import APIError
import safety_gone
import safety_watch
import tg_gone
import tg_listed
from tests.test_r1_a_listing_flow import NOW, Shelf as _Shelf

PATCHED = '/gone' in Path(auto.__file__).read_text()         # docs/Y5-HANDOFF-y6.patch
DAY = dt.timedelta(days=1)


class Gone(_Shelf):
    def setUp(self):
        super().setUp()
        self.shop = {}

        def create(**kw):
            pid = f"id{len(self.client.create_product.call_args_list)}-{kw['permalink']}"
            self.shop[pid] = {'id': pid, 'name': kw['name'], 'custom_permalink': kw['permalink'], 'published': True, 'short_url': 'https://gumroad.com/l/' + kw['permalink']}
            return self.shop[pid]
        self.client.create_product.side_effect = create
        self.client.list_products.side_effect = lambda: list(self.shop.values())
        self.go(NOW - 3 * DAY)
        self.go(NOW - 2 * DAY)
        self.assertEqual(len(self.shop), 4)

    def look(self, days):
        return safety_gone.daily(self.db, NOW + days * DAY, self.client)

    def lose(self, aid):
        del self.shop[auto.records(self.db)[aid]['product_id']]

    def test_missing_on_two_days_then_said_once(self):
        self.assertEqual(self.look(-1), [])
        self.lose(1)
        self.assertEqual([self.look(0), self.look(0)], [[], []])         # one reading a day
        self.assertTrue(tg_listed.is_listed(1, self.db))
        self.assertEqual(self.look(1), [1])
        self.assertFalse(tg_listed.is_listed(1, self.db))                # pins and pages stop linking to it
        self.assertTrue(tg_listed.is_listed(2, self.db))
        self.assertIn('/gone 1 back', safety_watch.evening_line(self.db, NOW + DAY))
        safety_watch.mark_reported(self.db, NOW + DAY)
        self.assertNotIn('/gone', safety_watch.evening_line(self.db, NOW + DAY))
        self.assertEqual(self.look(2), [])

    @unittest.skipUnless('Y5: one damaged pack file' in Path(auto.__file__).read_text(), 'needs docs/Y5-HANDOFF-y6.patch')
    def test_the_way_back_goes_through_every_normal_check(self):
        self.lose(1)
        self.look(0), self.look(1)
        self.assertNotIn(1, self.go(NOW + 2 * DAY))                      # never by itself: perhaps it was on purpose
        with patch.dict('os.environ', {'TELEGRAM_CHAT_ID': '42'}):
            self.assertIsNone(tg_gone.handle('/gone 1 back', {'chat_id': 43, 'db_path': self.db}))
            said = tg_gone.handle('/gone 1 back', {'chat_id': 42, 'db_path': self.db, 'now': NOW + 3 * DAY})['text']
        self.assertEqual((said.count('Next:'), len(said.splitlines())), (1, 3))
        self.assertIn(1, self.go(NOW + 3 * DAY))
        self.assertTrue(tg_listed.is_listed(1, self.db))
        self.assertEqual(sum(row['custom_permalink'] == 'pack-1' for row in self.shop.values()), 1)
        self.assertIn('lo ledu', safety_gone.reply('1 back', self.db, NOW + 3 * DAY))

    def test_odd_answers_decide_nothing(self):
        whole = dict(self.shop)
        self.shop.clear()                                                # everything gone at once
        self.assertEqual([self.look(0), self.look(1), self.look(2)], [[], [], []])
        self.shop.update(whole)
        self.client.list_products.side_effect = APIError('x', 500)
        self.assertEqual(self.look(3), [])
        self.client.list_products.side_effect = lambda: list(self.shop.values())
        lost = self.shop.pop(auto.records(self.db)[1]['product_id'])
        self.look(4)
        self.shop[lost['id']] = lost                                     # it was only away for one reading
        self.look(5)
        del self.shop[lost['id']]
        self.assertEqual(self.look(6), [])
        self.assertTrue(tg_listed.is_listed(1, self.db))

    @unittest.skipUnless(PATCHED, 'needs docs/Y5-HANDOFF-y6.patch')
    def test_unlist_of_a_deleted_product_does_not_stop_the_shop_robot(self):
        self.client.disable.side_effect = self.client.enable.side_effect = APIError('API live lo ledu (404)', 404)
        with patch.object(auto, 'refresh_pages'):
            self.assertIn('/gone', auto.change_listing(1, False, self.db, self.products, NOW, self.client))
        self.assertTrue(auto.enabled(self.db))
        self.assertFalse(tg_listed.is_listed(1, self.db))


del _Shelf


if __name__ == '__main__':
    unittest.main()
