"""Q3-G-1: free places to submit the store / site — one owner /todo row, one place at a time, real URLs filled in,
never a login or a post by the robot, nothing before the site is LIVE."""
import datetime as dt
from pathlib import Path
import re
import tempfile
import unittest

import gumroad_autolist as auto
from marketing import directories
import site_seo

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)


class Directories(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / 'agent.db')
        import selltest_site
        self.site = selltest_site.base_url(self.db).rstrip('/') + '/'

    def live(self):
        auto.put(site_seo.RESULT_KEY, {'state': 'live', 'ts': '2026-12-17T06:00:00Z', 'day': '2026-12-17'}, self.db)
        import partners                                   # U5-G-1: places that link to a free page wait until it is online
        auto.put(partners.ONLINE, {'day': '2026-12-17', 'urls': [self.site + 'tools/a/', self.site + 'printables/b/']}, self.db)

    def test_every_place_is_free_https_and_says_what_to_paste(self):
        self.assertGreaterEqual(len(directories.PLACES), 5)
        keys = [p[0] for p in directories.PLACES]
        self.assertEqual(len(keys), len(set(keys)))
        for line in directories.steps(self.db):
            self.assertRegex(line, r' — https://')
            self.assertNotRegex(line.lower(), r'\$|usd|paid plan|password|token')
        joined = '\n'.join(directories.steps(self.db))
        self.assertIn(self.site + 'sitemap.xml', joined)
        self.assertNotIn('{site}', joined)

    def test_thirty_read_places_and_no_link_to_a_missing_page(self):
        self.assertEqual(len(directories.PLACES), 30)
        for row in directories.ROWS:
            self.assertRegex(row['read_page'], r'^https://')
            self.assertEqual(row['date_read'], '2026-12-24')
            self.assertTrue(row['free'] and row['allowed'] and row['note'])
        auto.put(site_seo.RESULT_KEY, {'state': 'live', 'ts': '2026-12-17T06:00:00Z', 'day': '2026-12-17'}, self.db)
        seen = 0
        while (entry := directories.today(self.db)) is not None:
            self.assertNotRegex(entry['paste'], r'/(?:tools|printables)/')
            directories.mark_done(self.db)
            seen += 1
        self.assertTrue(0 < seen < 30)
        self.live()
        self.assertTrue(directories.today(self.db)['picture'].endswith('.jpg'))

    def test_no_row_before_the_site_is_live(self):
        self.assertEqual(directories.todo_rows(self.db), [])

    def test_one_row_at_a_time_then_nothing_when_all_done(self):
        self.live()
        seen = []
        for n in range(1, len(directories.PLACES) + 1):
            rows = directories.todo_rows(self.db)
            self.assertEqual(len(rows), 1)
            row = rows[0]
            self.assertTrue(row['what'].startswith(f'Free place {n}/{len(directories.PLACES)}:'), row['what'])
            self.assertEqual(row['no'], 'Todo done dirs')
            self.assertFalse(row['auto'])
            for field in ('what', 'why', 'yes', 'yes_does', 'no_does'):
                self.assertLessEqual(len(row[field].splitlines()), 1)
            seen.append(row['what'])
            self.assertEqual(directories.mark_done(self.db), n)
        self.assertEqual(len(set(seen)), len(directories.PLACES))
        self.assertEqual(directories.todo_rows(self.db), [])
        self.assertEqual(directories.mark_done(self.db), len(directories.PLACES))   # nothing left: no change
        self.assertTrue(all(line.startswith('✅') for line in directories.steps(self.db)))

    def test_store_link_uses_the_real_profile_when_a_product_is_listed(self):
        from unittest.mock import patch
        with patch('site_trust._gumroad_profile', return_value='https://seller.gumroad.com/'):
            gumroad = [line for line in directories.steps(self.db) if 'Gumroad profile' in line][0]
        self.assertIn('https://seller.gumroad.com/', gumroad)

    def test_module_never_opens_the_network(self):
        source = Path(directories.__file__).read_text()
        self.assertNotRegex(source, r'urlopen|requests\.|http\.client|socket')
        self.assertFalse(re.search(r'def (?:submit|post|login)', source))
