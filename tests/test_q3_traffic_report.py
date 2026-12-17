"""Q3-H-1: weekly traffic report by source (site, pins, channel, sample): counts only, unknown visits stay '?',
sample sales are their own source, store views from two Gumroad readings, one Sunday line (no money)."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest

import gumroad_autolist as auto
from marketing import analytics, pack_numbers, traffic_report
import sell_ready

NOW = dt.datetime(2026, 12, 20, 12, tzinfo=dt.timezone.utc)   # a Sunday
BASE = 'https://owner.github.io/shop'


class Report(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'agent.db')
        self.today = auto.local_day(NOW)

    def day(self, back):
        return (dt.date.fromisoformat(self.today) - dt.timedelta(days=back)).isoformat()

    def sale(self, conn, sale_id, referrer, back=1):
        analytics.record_sale(conn, sale_id, 51, self.day(back), referrer, BASE)
        conn.execute('CREATE TABLE IF NOT EXISTS gumroad_sales (sale_id TEXT PRIMARY KEY, active INTEGER)')
        conn.execute('INSERT OR REPLACE INTO gumroad_sales(sale_id, active) VALUES(?,1)', (sale_id,))

    def test_nothing_known_means_no_line(self):
        self.assertEqual(traffic_report.sunday_line(self.db, NOW), '')
        data = traffic_report.weekly(self.db, NOW)
        self.assertEqual([k for k, _ in traffic_report.SOURCES], list(data['sources']))
        self.assertTrue(all(v['visits'] is None for v in data['sources'].values()))

    def test_sample_utm_is_its_own_source(self):
        self.assertEqual(analytics.channel_of('https://x.gumroad.com/l/p?utm_source=sample', BASE), 'sample')
        self.assertEqual(analytics.channel_of('https://x.gumroad.com/l/p?utm_source=pins', BASE), 'pinterest')
        self.assertEqual(analytics.channel_of('https://x.gumroad.com/l/p?utm_source=channel', BASE), 'telegram')

    def test_week_by_source_with_clicks_sales_and_views(self):
        with auto.connect(self.db) as conn:
            analytics.schema(conn)
            conn.execute('INSERT INTO channel_visits VALUES(?,?,?,?)', (self.day(2), 'pinterest', 'pinterest_api', 30))
            conn.execute('INSERT INTO channel_visits VALUES(?,?,?,?)', (self.day(9), 'pinterest', 'pinterest_api', 99))
            self.sale(conn, 's1', 'https://x.gumroad.com/l/p?utm_source=sample')
            self.sale(conn, 's2', BASE + '/listed-51/')
            self.sale(conn, 's3', 'https://news.example.org/')
            self.sale(conn, 's4', 'https://x.gumroad.com/l/p?utm_source=pins', back=8)   # last week: not counted
            pack_numbers.schema(conn)
            for back, views in ((6, 100), (3, 130), (0, 160)):
                conn.execute('INSERT INTO pack_numbers(aid, day, views, sales) VALUES(51,?,?,0)', (self.day(back), views))
        data = traffic_report.weekly(self.db, NOW)
        self.assertEqual(data['sources']['pinterest'], {'visits': 30, 'sales': 0})
        self.assertEqual(data['sources']['sample']['sales'], 1)
        self.assertEqual(data['sources']['site']['sales'], 1)
        self.assertIsNone(data['sources']['site']['visits'])
        self.assertEqual(data['other_sales'], 1)
        self.assertEqual(data['store_views'], 60)
        line = traffic_report.sunday_line(self.db, NOW)
        self.assertTrue(line.startswith('Traffic 7 rojulu: Site ? visits/1 sales · Pins 30 clicks/0 sales'), line)
        self.assertIn('Sample ? visits/1 sales', line)
        self.assertIn('store views 60', line)
        self.assertLessEqual(len(line), 220)
        self.assertEqual(len(line.splitlines()), 1)
        self.assertFalse(sell_ready.check_money_text(line))

    def test_one_view_reading_is_not_a_weekly_number(self):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            conn.execute('INSERT INTO pack_numbers(aid, day, views, sales) VALUES(51,?,?,0)', (self.day(1), 500))
        self.assertIsNone(traffic_report.store_views(self.db, NOW))


if __name__ == '__main__':
    unittest.main()
