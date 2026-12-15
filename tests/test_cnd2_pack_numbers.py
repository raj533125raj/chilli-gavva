"""CND-2: per listed pack Gumroad views/sales and clicks by UTM channel; Sunday keep/change price advice."""
import datetime as dt
import os
import tempfile
import unittest

import gumroad_autolist as auto
import guardrails
import tg_listed
from marketing import analytics, pack_numbers

NOW = dt.datetime(2026, 12, 6, 13, 0, tzinfo=dt.timezone.utc)       # Sunday evening (owner time)


class FakeClient:
    def __init__(self, views):
        self.views = views

    def get_product(self, product_id):
        value = self.views.get(product_id)
        if isinstance(value, Exception):
            raise value
        return {} if value is None else {'views_count': value}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()

    def listed(self, aid, days_ago):
        when = NOW - dt.timedelta(days=days_ago)
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, status) VALUES "
                         "(?, '2026-11-01T00:00:00', 'public_draft', 'Draft: x', 'PRODUCT NAME: x', 'approved')", (aid,))
        tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, when)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,'pack',?)",
                         (aid, when.date().isoformat(), f'prod{aid}', f'https://example.gumroad.com/l/p{aid}', f'Pack {aid}'))

    def sale(self, sale_id, aid, day, referrer):
        with auto.connect(self.db) as conn:
            analytics.record_sale(conn, sale_id, aid, day, referrer)
            pack_numbers.schema(conn)
            conn.execute('INSERT INTO pack_numbers VALUES(?,?,NULL,1) ON CONFLICT(aid,day) DO UPDATE SET sales=sales+1',
                         (aid, day))


class Numbers(Base):
    def test_views_only_when_the_api_gives_a_number(self):
        self.listed(12, 10)
        self.listed(22, 10)
        stored = pack_numbers.refresh(self.db, NOW, FakeClient({'prod12': 140, 'prod22': None}))
        self.assertEqual(stored, 2)
        self.assertEqual(pack_numbers.totals(12, self.db, NOW)['views'], 140)
        self.assertIsNone(pack_numbers.totals(22, self.db, NOW)['views'])           # unknown, never 0
        pack_numbers.refresh(self.db, NOW, FakeClient({'prod12': RuntimeError('down')}))
        self.assertEqual(pack_numbers.totals(12, self.db, NOW)['views'], 140)       # outage keeps the number

    def test_clicks_by_utm_channel_per_pack(self):
        self.listed(12, 10)
        self.sale('s1', 12, '2026-12-03', 'https://www.pinterest.com/pin/1/')
        self.sale('s2', 12, '2026-12-04', 'https://example.com/p?utm_source=telegram')
        self.sale('s3', 13, '2026-12-04', 'https://t.me/x')
        numbers = pack_numbers.totals(12, self.db, NOW)
        self.assertEqual(numbers['channels'], {'pinterest': 1, 'telegram': 1})
        self.assertEqual(numbers['sales'], 2)


class Advice(Base):
    def test_rules(self):
        self.listed(1, 3)                                    # too new
        self.listed(2, 10)                                   # 2 sales this week
        self.listed(3, 10)                                   # many views, no sales
        self.listed(4, 20)                                   # views unknown, 14+ days, no sales
        self.listed(5, 10)                                   # few views
        self.sale('a', 2, '2026-12-04', '')
        self.sale('b', 2, '2026-12-05', '')
        pack_numbers.refresh(self.db, NOW, FakeClient({'prod3': 150, 'prod5': 12}))
        verdicts = {aid: pack_numbers.advice(aid, tg_listed.get_listed(aid, self.db)['listed_ts'], self.db, NOW)[0]
                    for aid in (1, 2, 3, 4, 5)}
        self.assertEqual(verdicts, {1: 'wait', 2: 'keep', 3: 'change', 4: 'change', 5: 'keep'})
        line = pack_numbers.sunday_line(self.db, NOW)
        self.assertTrue(line.startswith('Price: '))
        self.assertNotIn('#1 ', line)
        self.assertNotRegex(line, r'[$₹€£]|\d+\.\d\d')         # never an amount


class SundayCard(Base):
    def test_sunday_evening_card_has_price_and_best_channel_lines_within_five(self):
        import message_diet
        from unittest import mock
        self.listed(3, 10)
        pack_numbers.refresh(self.db, NOW, FakeClient({'prod3': 150}))
        with mock.patch('notification_hours.local_now', side_effect=lambda now=None: NOW):
            card = message_diet.card('evening', self.db, NOW)
            extras = message_diet.sunday_details(self.db, NOW)
        # B11-E-1: Sunday extras (price lines) moved to /more sunday; the card points there
        self.assertIn('Price: #3 change (150 views, 0 sales', extras)
        self.assertIn('/more sunday', card)
        self.assertLessEqual(len(card.splitlines()), 5)
        self.assertEqual(card.count('Next:'), 1)

    def test_daily_analytics_job_refreshes_pack_numbers(self):
        self.listed(4, 2)
        analytics.count({'db_path': self.db, 'now': NOW, 'env': {}, 'gumroad_client': FakeClient({'prod4': 7})})
        self.assertEqual(pack_numbers.totals(4, self.db, NOW)['views'], 7)


if __name__ == '__main__':
    unittest.main()
