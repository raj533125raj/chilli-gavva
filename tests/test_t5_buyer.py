"""T5-F and T5-H: words after buying, START-HERE, and the owner's refund choice, on a fake store."""
import copy
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import os
import zipfile

import gumroad_autolist as auto
import listing_repairs as repairs
import receipts
import refund_choice
import store_write
import tg_buyer
from gumroad_api import APIError

NOW = dt.datetime(2026, 12, 23, 7, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
CHAT = '12345'


class Store:
    """Answers like the store: a shop-wide refund rule that may or may not be in effect, and products."""
    def __init__(self, count=5, in_effect=False):
        self.items = {f'p{n}': dict(id=f'p{n}', name=f'Budget Sheet {n}', published=True, price=1, files=[dict(id='f')], covers=[],
                                    custom_receipt_text=None, custom_view_content_button_text=None,
                                    refund_policy=dict(refund_period='inherit', inherited=True)) for n in range(1, count + 1)}
        self.policy = dict(refund_period='30', in_effect=in_effect)
        self.writes, self.lose = [], False

    def get_product(self, pid):
        return copy.deepcopy(self.items[pid])

    def _request(self, method, endpoint, data=None):
        if method == 'PUT':
            self.writes.append((endpoint, data))
            if self.lose:
                raise APIError('API timeout leda network ledu')
        if endpoint == '/refund_policy':
            if method == 'PUT':
                self.policy.update(data)
            return {'refund_policy': dict(self.policy)}
        item = self.items[endpoint.rsplit('/', 1)[1]]
        for key, value in data.items():
            if key == 'refund_period':
                item['refund_policy'] = dict(refund_period=value, inherited=False)
            else:
                item[key] = value
        return {'product': item}


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        with auto.connect(self.db) as conn:
            for n in range(1, 6):
                conn.execute('INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                             (n, 1, '2026-12-01', 'listed', f'p{n}', f'https://gumroad.com/l/p{n}', 'sheets', f'Budget Sheet {n}'))
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        self.enterContext(patch.object(receipts, 'names_of', return_value=['budget.xlsx', 'README.md']))
        self.enterContext(patch.dict(os.environ, {'TELEGRAM_CHAT_ID': CHAT}))

    def say(self, text):
        reply = tg_buyer.handle(text, {'chat_id': CHAT, 'db_path': self.db, 'now': NOW})['text']
        self.assertLessEqual(len(reply.splitlines()), 5, reply)
        self.assertEqual(reply.count('Next:'), 1, reply)
        return reply


class Receipts(Base):
    def test_words_are_true_short_and_only_about_real_files(self):
        for names in (['a.xlsx'], ['a-A4.pdf', 'a-US-Letter.pdf', 'README.txt'], ['resume.docx', 'log.csv'], []):
            text, button = receipts.receipt('Monthly Budget Sheet for Couples', names)
            self.assertLessEqual(len(text), 500)
            self.assertLessEqual(len(button), 26)
            self.assertEqual('.xlsx' in text, names == ['a.xlsx'])
            page = receipts.start_here('Monthly Budget Sheet', names)
            self.assertEqual('PRINT' in page, any(n.endswith('.pdf') for n in names))
            self.assertEqual('US Letter' in page, 'a-A4.pdf' in names)
            for word in ('OPEN', 'COPY', 'HELP', 'RATING'):
                self.assertIn(word, page)

    def test_off_by_default_three_a_day_readback_and_undo(self):
        store = Store()
        store.items['p2']['custom_receipt_text'] = 'My own words'
        self.assertEqual(receipts.run(self.db, NOW, store), [])
        self.assertEqual(store.writes, [])
        self.say('/receipt on')
        self.assertEqual(receipts.run(self.db, NOW, store), [1, 3, 4])
        self.assertEqual(receipts.run(self.db, NOW, store), [])
        self.assertEqual(receipts.run(self.db, NOW + DAY, store), [5])
        self.assertEqual(store.items['p2']['custom_receipt_text'], 'My own words')
        self.assertIn('4 products', self.say('/receipt'))
        self.assertIn('4 products', receipts.evening_line(self.db))
        receipts.mark_reported(self.db)
        self.assertEqual(receipts.evening_line(self.db), '')
        self.say('/receipt undo 1')
        self.say('/receipt off')
        self.assertEqual(receipts.run(self.db, NOW + 2 * DAY, store), [1])
        self.assertFalse(store.items['p1']['custom_receipt_text'])

    def test_products_already_changed_today_go_first_and_share_the_three(self):
        with repairs.connect(self.db) as conn:
            for pid in ('p4', 'p5', 'x'):
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,'done','{}')", (pid, pid, auto.local_day(NOW)))
        auto.put(receipts.SWITCH, True, self.db)
        self.assertEqual(receipts.run(self.db, NOW, Store()), [4, 5])

    def test_unclear_write_is_never_repeated_and_unknown_field_writes_nothing(self):
        auto.put(receipts.SWITCH, True, self.db)
        store = Store()
        store.lose = True
        self.assertEqual(receipts.run(self.db, NOW, store), [])
        self.assertEqual(receipts.run(self.db, NOW, store), [])
        self.assertEqual(len(store.writes), 1)
        other = Store()
        for item in other.items.values():
            item.pop('custom_receipt_text')
        with repairs.connect(self.db) as conn:
            conn.execute("UPDATE listing_repairs SET state='owner'")
        self.assertEqual(receipts.run(self.db, NOW + DAY, other), [])
        self.assertEqual(other.writes, [])

    def test_pause_and_autolist_off(self):
        auto.put(receipts.SWITCH, True, self.db)
        auto.put('owner_off', True, self.db)
        store = Store()
        self.assertEqual(receipts.run(self.db, NOW, store), [])
        self.assertEqual(store.writes, [])


class Refund(Base):
    def test_no_choice_changes_nothing(self):
        store = Store()
        card = self.say('/refund')
        self.assertTrue(all(w in card for w in ('/refund no', '/refund 14', '/refund 30')))
        self.assertEqual(refund_choice.run(self.db, NOW, store), 'none')
        self.assertEqual((store.writes, refund_choice.public_text(self.db)), ([], ''))

    def test_shop_wide_rule(self):
        store = Store(in_effect=True)
        self.say('/refund 14')
        self.assertEqual(refund_choice.public_text(self.db), '')
        self.assertEqual(refund_choice.run(self.db, NOW, store), 'done')
        self.assertEqual(store.writes, [('/refund_policy', {'refund_period': '14'})])
        self.assertIn('14 days', refund_choice.public_text(self.db))
        self.assertIn('✅', self.say('/refund'))
        self.assertIn('14', refund_choice.evening_line(self.db))
        refund_choice.mark_reported(self.db)
        self.assertEqual(refund_choice.evening_line(self.db), '')

    def test_per_product_three_a_day_until_the_whole_shop_says_the_same(self):
        store = Store()
        self.say('/refund no')
        self.assertEqual(refund_choice.run(self.db, NOW, store), 'part')
        self.assertIn('inka 2', self.say('/refund'))
        self.assertEqual(refund_choice.public_text(self.db), '')
        self.assertEqual(refund_choice.run(self.db, NOW + DAY, store), 'done')
        self.assertEqual({i['refund_policy']['refund_period'] for i in store.items.values()}, {'none'})

    def test_lost_answer_waits(self):
        store = Store()
        store.lose = True
        self.say('/refund 30')
        self.assertEqual(refund_choice.run(self.db, NOW, store), 'part')
        self.assertEqual(refund_choice.run(self.db, NOW, store), 'none')
        self.assertEqual(len(store.writes), 1)

    def test_stop_and_strangers(self):
        self.say('/refund 30')
        self.say('/refund stop')
        self.assertEqual(refund_choice.run(self.db, NOW, Store()), 'none')
        self.assertIsNone(tg_buyer.handle('/refund 14', {'chat_id': '9', 'db_path': self.db}))


if __name__ == '__main__':
    unittest.main()
