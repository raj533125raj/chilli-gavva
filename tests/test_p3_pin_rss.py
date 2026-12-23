"""P3-A-1: Pinterest auto-publish RSS feeds (one per board) built with the website, no token."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import gumroad_autolist as auto
import pinterest_rss
import site_seo

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

NOW = dt.datetime(2026, 12, 16, 7, tzinfo=dt.timezone.utc)
BASE = 'https://owner.github.io/shop'
MEDIA = '{http://search.yahoo.com/mrss/}content'


def model(aid, title, desc='A printable weekly planner with undated pages. Plan your week in one place.'):
    return {'pack_id': aid, 'title': title, 'description': desc, 'url': f'{BASE}/listed-{aid}/', 'format': 'planner'}


@unittest.skipUnless(HAS_PIL, 'Pillow needed')
class Feeds(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name) / 'site'
        self.db = str(Path(temp.name) / 'robot.db')
        auto.put('probe', {'ok': True}, self.db)
        for aid in (51, 52, 53):
            folder = self.site / f'listed-{aid}'
            folder.mkdir(parents=True)
            Image.new('RGB', (800, 800), (20, 90, 70)).save(folder / 'cover.png')
        self.enterContext(patch('pin_designs._approved', return_value=[]))
        self.hidden = set()
        self.enterContext(patch('pin_designs._hidden', side_effect=lambda aid, db=None: aid in self.hidden))

    def build(self, models, now=NOW):
        return pinterest_rss.build(self.site, models, BASE, self.db, now=now)

    def test_valid_rss_per_board_with_real_1000x1500_images_and_utm_links(self):
        models = [model(51, 'Weekly Planner Printable Pages'), model(52, 'Monthly Habit Tracker Sheets'),
                  model(53, 'Household Expense Tracker Log')]
        feeds = self.build(models)
        self.assertGreaterEqual(len(feeds), 2)
        seen = set()
        for slug, url, count in feeds:
            self.assertEqual(url, f'{BASE}/pins/{slug}.xml')
            root = ET.parse(self.site / 'pins' / f'{slug}.xml').getroot()
            self.assertEqual(root.tag, 'rss')
            self.assertEqual(root.get('version'), '2.0')
            channel = root.find('channel')
            self.assertTrue(channel.findtext('title'))
            items = channel.findall('item')
            self.assertEqual(len(items), count)
            for item in items:
                link = item.findtext('link')
                self.assertTrue(link.startswith(BASE + '/listed-'), link)     # claimed domain, not Gumroad
                self.assertIn('utm_source=pins', link)
                self.assertLessEqual(len(item.findtext('title')), 100)
                self.assertLessEqual(len(item.findtext('description')), 500)
                self.assertIn('Digital download for personal use', item.findtext('description'))
                enclosure = item.find('enclosure')
                self.assertEqual(enclosure.get('type'), 'image/png')
                self.assertEqual(item.find(MEDIA).get('url'), enclosure.get('url'))
                name = enclosure.get('url').rsplit('/', 1)[1]
                path = self.site / 'pins' / name
                self.assertEqual(int(enclosure.get('length')), path.stat().st_size)
                with Image.open(path) as pic:
                    self.assertEqual(pic.size, (1000, 1500))
                seen.add(link.split('/listed-')[1].split('/')[0])
        self.assertEqual(seen, {'51', '52', '53'})
        self.assertEqual(site_seo.check_site(self.site, BASE), [])           # feeds never break the page check

    def test_only_visible_products(self):
        self.hidden.add(52)
        no_page = model(54, 'Weekly Planner Printable Pages Two')                # listed but no built page
        feeds = self.build([model(51, 'Weekly Planner Printable Pages'), model(52, 'Daily Planner Printable'), no_page])
        text = ''.join((self.site / 'pins' / f'{s}.xml').read_text() for s, _u, _n in feeds)
        self.assertIn('listed-51', text)
        self.assertNotIn('listed-52', text)
        self.assertNotIn('listed-54', text)
        self.assertEqual(sorted(p.name for p in (self.site / 'pins').glob('*.png')), ['51.png'])
        self.build([])                                                         # product gone: feed + image gone
        self.assertFalse((self.site / 'pins').exists())

    def test_unsafe_text_is_dropped_and_never_reaches_the_feed(self):
        bad = model(51, 'Weekly Planner Printable Pages',
                    'Guaranteed to get hired fast. It costs $10. A clean weekly planner page for your week.')
        self.build([bad, model(52, 'Treats ADHD Planner Cure')])
        text = ''.join(p.read_text() for p in (self.site / 'pins').glob('*.xml'))
        for word in ('Guaranteed', '$', 'costs', 'ADHD', 'Cure'):
            self.assertNotIn(word, text)
        self.assertIn('clean weekly planner page', text)
        self.assertNotIn('ADHD Productivity', text)                            # the ADHD board never gets a feed

    def test_pub_date_and_guid_are_stable_between_builds(self):
        m = [model(51, 'Weekly Planner Printable Pages')]
        slug = self.build(m)[0][0]
        first = (self.site / 'pins' / f'{slug}.xml').read_text()
        self.build(m, now=NOW + dt.timedelta(days=3))
        self.assertEqual((self.site / 'pins' / f'{slug}.xml').read_text(), first)

    def test_todo_row_only_after_site_is_live(self):
        self.build([model(51, 'Weekly Planner Printable Pages')])
        self.assertEqual(pinterest_rss.todo_rows(self.db), [])
        auto.put(site_seo.RESULT_KEY, {'state': 'live', 'day': '2026-12-16'}, self.db)
        self.assertEqual(pinterest_rss.todo_rows(self.db), [])     # S1-G-1: not before the feed itself opens
        pinterest_rss.live_check(self.db, lambda url: (200, '<rss><channel><item></item></channel></rss>'))
        rows = pinterest_rss.todo_rows(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['yes'], '/pinterest rss')
        steps = pinterest_rss.owner_steps(self.db)
        self.assertIn('Create Pins in bulk', steps)
        self.assertIn('Connect RSS feed', steps)
        self.assertIn(f'{BASE}/pins/', steps)


class NoPillow(unittest.TestCase):
    def test_board_never_adhd(self):
        self.assertNotEqual(pinterest_rss.board_for('ADHD focus planner energy planner')[0], 'adhd-productivity-tools')

    def test_pin_link_keeps_own_domain(self):
        self.assertEqual(pinterest_rss.pin_link(BASE + '/listed-5/'),
                         BASE + '/listed-5/?utm_source=pins&utm_medium=social&utm_campaign=rss')


@unittest.skipUnless(HAS_PIL, 'Pillow needed')
class RealSiteFeeds(__import__('tests.test_cxcd_listing', fromlist=['x']).ReadyPacksFixture):
    """The real listed_site.build writes the feeds next to the pages; the page check stays clean."""
    def test_listed_site_build_publishes_feed_for_listed_packs_only(self):
        import listed_site
        import tg_listed
        tg_listed.set_listed(51, 'https://example.gumroad.com/l/p51', self.db, NOW)
        site = self.products / 'public'
        built = listed_site.build(self.db, site, self.products)
        self.assertEqual(built, ['listed-51'])
        base = listed_site.selltest_site.base_url(self.db)
        feeds = pinterest_rss.feeds(self.db)
        self.assertEqual(sum(f['items'] for f in feeds), 1)
        text = (site / 'pins' / (feeds[0]['slug'] + '.xml')).read_text()
        self.assertIn(base + '/listed-51/?utm_source=pins', text)
        self.assertNotIn('listed-52', text)
        self.assertNotIn('gumroad.com', text)
        self.assertEqual(site_seo.check_site(site, base), [])


if __name__ == '__main__':
    unittest.main()
