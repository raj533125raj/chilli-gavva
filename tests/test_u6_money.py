"""U6-I: the private money card and the first sale."""
import datetime as dt
import unittest

import gumroad_autolist as auto
import gumroad_sales
import money_card
import shelf
import tg_keep
import tg_money
from owner_private import OwnerPrivateText
from tests.u6_store import DAY, NOW, Shop


class Money(Shop):
    def setUp(self):
        super().setUp()
        for aid, title in ((1, 'Monthly Budget Sheet'), (2, 'Debt Payoff Tracker'), (3, 'Savings Challenge'), (4, 'Resume Kit')):
            self.add(aid, title, tabs=8, rows=300)
        self.sold, self.heard = [], []
        self.store.list_sales = lambda after=None, page_key=None: {'sales': [dict(s) for s in self.sold]}

    def sale(self, sid, aid, when, who, **more):
        self.sold.append(dict(id=sid, product_id=f'p{aid}', created_at=when.isoformat(), price=900, currency='usd', paid=True, email=who,
                              order_id='o' + sid, url_params={'utm_source': 'pins'}, **more))

    def watch(self, now=NOW):
        gumroad_sales.watch(self.db, now, self.store, lambda t: self.heard.append(t) or True)

    def test_unknown_is_a_question_mark_not_zero(self):
        said = self.words(tg_money, '/money')
        self.assertIn('Visitors ?/?/?', said)
        self.assertIn('Sales ?/?/?', said)
        self.assertIsInstance(tg_money.handle('/money', self.ctx)['text'], OwnerPrivateText)
        self.watch()
        self.assertIn('Sales 0/0/0', self.words(tg_money, '/money'))
        self.words(tg_keep, '/keep 0 views 83 checkouts 4')
        said = self.words(tg_money, '/money')
        self.assertIn('Visitors ?/?/83; checkout (30) 4', said)
        self.assertIsNone(tg_money.handle('/money', dict(self.ctx, chat_id='9')))

    def test_first_sale_once_second_order_refund_and_other_shops(self):
        self.sale('a', 2, NOW - 8 * DAY, 'one@example.com')
        self.watch()
        first = [t for t in self.heard if 'Modati' in t]
        self.assertEqual(len(first), 1)
        self.assertIn('Debt Payoff Tracker; source: pins', first[0])
        self.assertIn('#1, #3', first[0])
        self.assertEqual([r['aid'] for r in shelf.first(self.db, self.products, NOW)][:3], [2, 1, 3])
        self.sale('b', 1, NOW, 'One@example.com')
        self.sale('c', 2, NOW, 'two@example.com')
        self.watch()
        self.watch()
        self.assertEqual(sum('Modati' in t for t in self.heard), 1)
        self.assertEqual(len(self.heard), 3)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO sales(pack_id,store,count,ts,note) VALUES('9','Amazon',2,?,'')", (NOW.isoformat(),))
            kept = conn.execute('SELECT * FROM sale_buyers').fetchall()
        self.assertNotIn('example', str(kept))
        said = self.words(tg_money, '/money')
        self.assertIn('Sales 2/2/3; malli konnavallu 1; pins 3', said)
        self.assertIn('Best: #2 (2); Amazon 2', said)
        self.sold[1]['refunded'] = True
        self.watch()
        self.assertIn('Sales 1/1/2; malli konnavallu 0', self.words(tg_money, '/money'))

    def test_two_packs_in_one_order_are_not_a_second_sale(self):
        self.sale('a', 1, NOW, 'one@example.com')
        self.sale('b', 2, NOW, 'one@example.com')
        for row in self.sold:
            row['order_id'] = 'same'
        self.watch()
        self.assertIn('malli konnavallu 0', self.words(tg_money, '/money'))

    def test_one_next_step(self):
        auto.put('enabled', False, self.db)
        self.assertEqual(money_card.next_thing(self.db, NOW, self.products)[1], '/autolist on')
        auto.put('enabled', True, self.db)
        self.assertIn(money_card.next_thing(self.db, NOW, self.products)[1], ('/prices', '/newyear'))


if __name__ == '__main__':
    unittest.main()
