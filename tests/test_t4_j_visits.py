"""T4-J: sales that came from a free page, from Gumroad's own words only; 'data ledu' when there are none."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import guardrails
import sale_sources
import site_visits

NOW = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)


class Visits(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')

    def sale(self, number, medium, page, days=1, source='site', nested=False, **more):
        with guardrails.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, ts TEXT, count INTEGER)')
            conn.execute('INSERT INTO sales(id,ts,count) VALUES(?,?,1)', (number, (NOW - dt.timedelta(days=days)).isoformat()))
            tags = {'utm_source': source, 'utm_medium': medium, 'utm_campaign': page}
            sale_sources.record(conn, f's{number}', number, dict({'url_params': tags} if nested else tags, price=500, **more))

    def test_no_number_says_so(self):
        self.assertEqual(site_visits.sales_line(self.db, NOW), 'Free pages nunchi sales (7 rojulu): data ledu')

    def test_only_real_recent_sales_of_free_pages_count(self):
        self.sale(1, 'tool', 'debt-payoff-calculator')
        self.sale(2, 'tool', 'debt-payoff-calculator', nested=True)
        self.sale(3, 'printable', 'habit-grid')
        self.sale(4, 'tool', 'old-page', days=9)
        self.sale(5, 'website', 'store')
        self.sale(6, 'tool', 'from-pins', source='pins')
        self.sale(7, 'tool', 'test-sale', test=True)
        self.sale(8, 'tool', 'bad name <b>')
        self.assertEqual(site_visits.rows(self.db, NOW), {('tool', 'debt-payoff-calculator'): 2, ('printable', 'habit-grid'): 1})
        self.assertEqual(site_visits.sales_line(self.db, NOW),
                         'Free pages nunchi sales (7 rojulu): debt-payoff-calculator tool 2, habit-grid printable 1')

    def test_reach_uses_only_saved_numbers(self):
        import gumroad_autolist as auto
        import pin_factory
        import site_finish
        self.assertEqual(site_visits.weekly_line(self.db, NOW),
                         'Site pages: data ledu, Pinterest pins: data ledu. Free pages nunchi sales (7 rojulu): data ledu. Gumroad clicks: data ledu')
        auto.put(site_finish.DATES_KEY, {'a': ['x', '2026-12-24'], 'b': ['y', '2026-12-24']}, self.db)
        auto.put(pin_factory.PAGES_KEY, {'released': 30}, self.db)
        self.assertTrue(site_visits.weekly_line(self.db, NOW).startswith('Site 2 pages, Pinterest feeds lo 30 pins. '))

    def test_every_shop_link_of_a_free_page_has_its_tag(self):
        import re
        from pathlib import Path
        import site_extras
        import utm
        root = Path(site_extras.__file__).parent
        for name in ('free_tools', 'free_printables', 'calendar_pages', 'calendar_2028', 'january_kit'):
            for medium in re.findall(r'product_card\(.*, "(\w+)", (?:slug|stem|ROOT|"[\w-]+"), "', (root / (name + '.py')).read_text()):
                self.assertIn(medium, utm.SITE_MEDIUMS, name)

    def test_once_a_week(self):
        self.assertTrue(site_visits.evening_line(self.db, NOW))
        site_visits.mark_reported(self.db, NOW)
        self.assertEqual(site_visits.evening_line(self.db, NOW + dt.timedelta(days=6)), '')
        self.assertTrue(site_visits.evening_line(self.db, NOW + dt.timedelta(days=7)))


if __name__ == '__main__':
    unittest.main()
