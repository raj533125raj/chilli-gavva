"""Y6-E: one place counts, the others ask it; what is not known is not 0; the accountant's private files."""
import csv
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import gumroad_autolist as auto
import gumroad_sales
import money_accountant
import money_card
import money_count
import order_desk
import robot_visits
import sales_ledger
import selltest
import tg_salesfile
from marketing import pack_numbers
from tools import sell_numbers

NOW = dt.datetime(2027, 3, 20, 7, tzinfo=dt.timezone.utc)


def sale(n, day='2027-03-20', **more):
    row = dict(id=f's{n}', product_id='p1', product_name='=Calm, Planner', created_at=f'{day}T05:00:00Z', price=int('10' + '00'), currency='usd', gumroad_fee=100, email='x@y.invalid')
    row.update(more)
    return {k: v for k, v in row.items() if v is not None}


class Numbers(unittest.TestCase):
    def setUp(self):
        self.db = str(Path(self.enterContext(tempfile.TemporaryDirectory())) / 'robot.db')
        self.shop = sell_numbers.List()
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2027-02-01','listed','p1','https://s.gumroad.com/l/1','x','Calm')")

    def read(self, *rows, now=NOW):
        self.shop.rows = list(rows)
        gumroad_sales.watch(self.db, now, self.shop, lambda _t: True)

    def test_every_page_says_the_same_in_random_months(self):
        found = [f for n in range(5) for f in sell_numbers.month(500 + n) if not any(f': {name}' in f for name in sell_numbers.WAITS)]
        self.assertEqual(found, [])

    def test_not_known_is_not_nothing(self):
        self.assertIsNone(money_count.sales(None, None, self.db))
        self.assertIsNone(money_count.views('2027-03-14', '2027-03-20', self.db))
        self.read()
        self.assertEqual(money_count.sales(None, None, self.db), 0)

    def test_our_own_visits_are_taken_away(self):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for aid, first, last in ((1, 10, 40), (2, 5, 25)):
                conn.executemany('INSERT INTO pack_numbers VALUES(?,?,?,0)', [(aid, '2027-03-13', first), (aid, '2027-03-20', last)])
        for _ in range(7):
            robot_visits.note('https://s.gumroad.com/l/1', 'check', self.db, NOW)
        week = money_count.window(7, NOW)
        self.assertEqual([money_count.views(*week, self.db), money_count.views(*week, self.db, aid=1), money_count.views(*week, self.db, own=False)], [43, 26, 50])

    def test_the_sell_test_does_not_add_running_totals(self):
        with mock.patch.object(selltest, '_auto_stat_rows', return_value=[dict(id=1, day=f'2027-03-0{d}', views=v, sales=0, views_known=1, source='x') for d, v in ((1, 10), (2, 20), (3, 30))]):
            self.assertEqual(sum(r['views'] for r in selltest.stats(self.db)), 30)

    def test_undo_takes_only_what_the_owner_typed(self):
        self.read(sale(1))
        self.assertIsNone(sales_ledger.undo_last_sale(self.db))
        sales_ledger.record_sale(1, 'Etsy', 1, db_path=self.db)
        self.assertEqual(sales_ledger.undo_last_sale(self.db)['store'], 'Etsy')
        self.assertEqual(sum(r['count'] for r in sales_ledger.get_sales('all', NOW, self.db)), 1)

    def test_a_paid_custom_order_is_in_the_money_card(self):
        rec = order_desk.add('A weekly cleaning list in Excel please', self.db, NOW)
        rec = rec if isinstance(rec, dict) else order_desk.get(rec, self.db)
        rec.update(state='paid', paid=NOW.isoformat())
        order_desk.save(rec, self.db, NOW)
        self.assertEqual(money_card.others('2027-03-01', '2027-03-20', self.db).get('Custom'), 1)

    def test_the_accountants_files(self):
        april = NOW + dt.timedelta(days=20)
        self.read(sale(1, '2027-02-20'), sale(2), sale(3, price=0), sale(4, test=True), sale(5, currency='jpy', gumroad_fee=None))
        self.read(sale(1, '2027-02-20', refunded=True), sale(2, partially_refunded=True), sale(3, price=0), sale(4, test=True), sale(5, currency='jpy', gumroad_fee=None), now=april)
        rows = {(r['month'], r['currency']): r for r in money_accountant.months(self.db)}
        self.assertEqual((rows['2027-02', 'USD']['sales'], rows['2027-02', 'USD']['back']), (1, 0))
        self.assertEqual((rows['2027-04', 'USD']['sales'], rows['2027-04', 'USD']['back'], rows['2027-04', 'USD']['part'], rows['2027-04', 'USD']['back_amount']), (0, 1, 1, None))
        self.assertIsNone(rows['2027-03', 'JPY']['fees'])
        got = []

        def send(path, caption=''):
            with open(path, encoding='utf-8-sig', newline='') as stream:
                got.append((path, list(csv.reader(stream))))
            return True
        ctx = {'chat_id': '12345', 'db_path': self.db, 'send_document': send}
        with mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': '12345'}):
            self.assertIsNone(tg_salesfile.handle('/salesfile', dict(ctx, chat_id='9')))
            words = tg_salesfile.handle('/salesfile', ctx)['text']
        self.assertEqual(sell_words(words), [])
        self.assertEqual([len(rows) for _p, rows in got], [5, 4])
        self.assertFalse([p for p, _r in got if os.path.exists(p)])                       # nothing stays on the disk
        self.assertEqual(got[1][1][0][-1], 'Product number')
        self.assertEqual({row[-1] for row in got[1][1][1:]}, {'1'})
        text = str(got)
        self.assertIn('not known', text)
        self.assertNotIn('invalid', text)                                                 # no buyer
        self.assertFalse([cell for _p, rows in got for row in rows for cell in row if cell[:1] == '='])


def sell_words(text):
    from tools import sell_doors
    return sell_doors.lines_wrong(text, 5)


if __name__ == '__main__':
    unittest.main()
