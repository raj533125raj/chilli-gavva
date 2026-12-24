"""U6-K: a whole month with a fake shop. The card, the weekly decision and the ledger are checked every day against a plain list."""
import datetime as dt
import re
import unittest

import gumroad_autolist as auto
import gumroad_sales
import keep_or_stop as keep
import robot_visits
import shelf
import tg_keep
import tg_money
from gumroad_api import APIError
from marketing import pack_numbers
from tests.u6_store import DAY, Shop

START = dt.datetime(2027, 1, 4, 14, tzinfo=dt.timezone.utc)      # a Monday
VISITS = {1: 7, 2: 3, 3: 2, 4: 1}                                # a day; 13 x 30 = 390, and 10 more for pack 1 on day 5
DOWN = 14
# day: (sale id, pack, buyer, order, code). s3: the buyers-only code used by a stranger. s4: buyer A comes back.
SALES = {6: ('s1', 2, 'a@example.com', 'o1', ''), DOWN: ('s3', 1, 'b@example.com', 'o2', 'THANKS'), 20: ('s4', 1, 'a@example.com', 'o3', 'THANKS')}
REFUND = 24                                                      # s3 gets its money back
CHECKOUTS = {5: 2, 12: 5, 19: 7, 26: 9}                          # what the owner reads in the store and pastes


class Month(Shop):
    def setUp(self):
        super().setUp()
        for aid, title in ((1, 'Monthly Budget Sheet'), (2, 'Debt Payoff Tracker'), (3, 'Savings Challenge'), (4, 'Resume Kit')):
            self.add(aid, title, tabs=8, rows=300)
        for item in self.store.items.values():
            item['covers'] = [{'url': 'https://x/1.png'}]
        self.sold, self.heard = [], []

        def list_sales(after=None, page_key=None):
            if self.store.down:
                raise APIError('API timeout leda network ledu')
            return {'sales': [dict(s) for s in self.sold if not after or s['created_at'][:10] >= after]}     # like the real store
        self.store.list_sales = list_sales
        shelf.refresh(self.store.list_products(), self.db)

    def views(self, day, total):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for aid, n in total.items():
                conn.execute('INSERT OR REPLACE INTO pack_numbers(aid,day,views,sales) VALUES(?,?,?,0)', (aid, day.isoformat(), n))

    def test_thirty_days(self):
        total = {a: 0 for a in VISITS}
        self.views((START - DAY).date(), total)
        decisions = {}
        for n in range(30):
            now, day = START + n * DAY, (START + n * DAY).date()
            self.store.down = n == DOWN
            if n in SALES:
                sid, aid, who, order, code = SALES[n]
                self.sold.append(dict(id=sid, product_id=f'p{aid}', created_at=(now - dt.timedelta(hours=2)).isoformat(), price=900, currency='usd',
                                      paid=True, email=who, order_id=order, offer_code=code, url_params={'utm_source': 'pins' if n == 6 else 'pack'}))
            if n == REFUND:
                self.sold[1]['refunded'] = True
            robot_visits.note('https://shop.gumroad.com/l/pack-1', 'u6', self.db, now)          # we look at one page a day ourselves
            if not self.store.down:                                  # the store counts our look too
                for aid in total:
                    total[aid] = VISITS[aid] * (n + 1) + (10 if aid == 1 and n >= 5 else 0) + (n + 1 if aid == 1 else 0)
                self.views(day, total)
            gumroad_sales.watch(self.db, now, self.store, lambda t: self.heard.append(t) or True)
            keep.run(self.db, now, self.store, self.products)
            if n in CHECKOUTS:
                self.words(tg_keep, f'/keep 0 views 0 checkouts {CHECKOUTS[n]}', now=now)

            # what is true today, from the plain lists above (a day without the store is known one day later)
            known = [s for s, (d, row) in enumerate(SALES.items()) if d <= n and not (n == DOWN and d == DOWN)]
            kept = [(d, SALES[d]) for i, d in enumerate(SALES) if i in known and not (SALES[d][0] == 's3' and n >= REFUND)]
            spans = [sum(n - size < d <= n for d, _r in kept) for size in (1, 7, 30)]
            back = 1 if n >= 20 else 0
            with self.subTest(day=n):
                said = self.words(tg_money, '/money', now=now)
                self.assertIn(f'Sales {spans[0]}/{spans[1]}/{spans[2]}; malli konnavallu {back}', said)
                self.assertEqual('store chadavaledu' in said, n == DOWN)       # a day without the store is said, not hidden
                if n != DOWN:
                    month = int(re.search(r'Visitors \S+/\S+/(\d+)', said)[1])
                    self.assertEqual(month, 13 * (n + 1) + (10 if n >= 5 else 0))
                newest = max((d for d in CHECKOUTS if d <= n), default=None)
                self.assertIn(f"checkout (30) {'?' if newest is None else CHECKOUTS[newest]}", said)
                with auto.connect(self.db) as conn:
                    ledger = conn.execute('SELECT COALESCE(SUM(count),0) FROM sales').fetchone()[0]
                self.assertEqual(ledger, len(kept))
            if now.weekday() == 6:
                decisions[n] = {r['aid']: r['action'] for r in keep.rows(self.db)}
        self.assertEqual(month, 400)
        self.assertEqual(sum('Modati' in t for t in self.heard), 1)
        self.assertEqual(sum('Sale vachindi' in t for t in self.heard), 3)
        # pack 2 sold in week 1; pack 1 had 62 real visits in week 1, 111+ in week 2; its sale came on day 14 and 20
        self.assertEqual(decisions, {6: {1: 'early', 2: 'keep', 3: 'early', 4: 'early'}, 13: {1: 'picture', 2: 'keep', 3: 'early', 4: 'early'},
                                     20: {1: 'keep', 2: 'keep', 3: 'early', 4: 'early'}, 27: {1: 'keep', 2: 'keep', 3: 'early', 4: 'early'}})
        self.assertEqual(self.store.writes, [])                      # a whole month without a yes: the shop was not changed


if __name__ == '__main__':
    unittest.main()
