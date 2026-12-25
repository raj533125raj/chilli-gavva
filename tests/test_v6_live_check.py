"""V6-F: the daily walk through our shop and website, with a fake internet."""
import datetime as dt
import html
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import gumroad_autolist as auto
import live_check
import run_failure

NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)
SHOP = 'https://maker.gumroad.com'
SITE = 'https://planners.example.com/'
PNG = b'\x89PNG' + b'x' * 2000
NAMES = ['Garden Budget Sheet', 'Music Lesson Log Sheet', 'Student Rent Sheet', 'Pickup Schedule for Home Bakers',
         'Resume Pack for Nurses', 'Weekly Meal Plan Sheet', 'Wedding Guest List Sheet']


def product(n, **more):
    # The shape of the shop's public data address, read on 24 Dec 2026.
    return dict({'name': NAMES[n], 'permalink': f'pack-{n}', 'is_published': True, 'price_cents': 1, 'price_formatted': 'x',
                 'display_price': {'price': 'x'}, 'covers': [{'url': f'https://files.gumroad.com/c{n}', 'type': 'image'}],
                 'description_html': '<p>A sheet with 4 tabs.</p>', 'attributes': [{'name': 'Size', 'value': '5.96 KB'}]}, **more)


class Net:
    """Pages by address. change[address] = (status, type, bytes) or an exception."""

    def __init__(self, products=len(NAMES), pages=12):
        self.calls, self.change = [], {}
        cards = [{'name': name, 'thumbnail_url': 'https://files.gumroad.com/t', 'id': 'S' + name[:3],
                  'url': f'{SHOP}/l/pack-{n}?layout=profile'} for n, name in enumerate(NAMES)]
        data = {'props': {'sections': [{'search_results': {'total': 7, 'products': cards}}]}}
        self.data = data
        self.pages = {SHOP + '/': f'<div data-page="{html.escape(json.dumps(data))}">'.encode(),
                      SHOP + '/robots.txt': b'User-agent: *\nDisallow: /checkout',
                      'https://t.me/s/ourchannel': b'<div class="tgme_widget_message">',
                      SITE + 'feed.xml': b'<rss version="2.0"><channel/></rss>',
                      SITE + 'free/budget.xlsx': b'PK' + b'x' * 100, SITE + 'free/january.pdf': b'%PDF' + b'x' * 100}
        for n in range(products):
            self.pages[f'{SHOP}/l/pack-{n}.json'] = json.dumps(product(n)).encode()
            self.pages[f'https://files.gumroad.com/c{n}'] = PNG
        self.pages[SITE] = (f'<link rel="alternate" type="application/rss+xml" href="feed.xml"><img src="home.png">'
                            f'<a href="{SHOP}/l/pack-1?utm_source=site">Buy</a><a href="free/budget.xlsx">Free</a>').encode()
        self.pages[SITE + 'home.png'] = PNG
        for n in range(pages):
            self.pages[f'{SITE}p{n:02d}/'] = (f'<img src="p.png"><a href="{SHOP}/l/pack-2">Buy</a>'
                                              '<a href="../free/january.pdf">Free</a>').encode()
            self.pages[f'{SITE}p{n:02d}/p.png'] = PNG
        self.pages[SITE + 'sitemap.xml'] = ''.join(f'<loc>{SITE}p{n:02d}/</loc>' for n in range(pages)).encode()

    def __call__(self, url):
        self.calls.append(url)
        if url in self.change:
            answer = self.change[url]
            if isinstance(answer, Exception):
                raise answer
            return answer
        if url in self.pages:
            return 200, 'image/png' if self.pages[url] is PNG else 'text/html', self.pages[url]
        return 404, '', b''


class LiveCheck(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.db = str(self.home / 'robot.db')
        for patch in (mock.patch('selltest_site.base_url', return_value=SITE.rstrip('/')),
                      mock.patch.object(live_check, 'channel_name', return_value='@ourchannel'),
                      mock.patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': str(self.home / 'products')})):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop('RUNNER_TEMP', None)
        with auto.connect(self.db) as conn:
            for n, name in enumerate(NAMES):
                conn.execute("INSERT INTO gumroad_attempts(aid,tries,day,state,product_id,url,kind,title) VALUES(?,1,'2026-12-01',"
                             "'listed',?,?,'sheets',?)", (n + 1, f'id{n}', f'{SHOP}/l/pack-{n}', name))
        self.net = Net()

    def day(self, plus=0):
        waits = []
        row = live_check.run(self.db, NOW + dt.timedelta(days=plus), self.net, sleep=waits.append)
        self.assertLessEqual(row['requests'], live_check.MAX_REQUESTS)
        if waits:
            self.assertGreaterEqual(min(waits), 1)
        return row

    def problems(self, row):
        return sorted({p[0] for p in row['open']})

    def test_a_healthy_shop_is_silent_and_polite(self):
        row = self.day()
        self.assertEqual((row['open'], row['unknown']), ([], 0))
        self.assertEqual(live_check.evening_line(self.db), '')
        self.assertEqual(len(self.net.calls), len(set(self.net.calls)))
        for kind in ('/l/pack-', 'sitemap', 'feed.xml', 't.me', '.pdf', '.xlsx'):
            self.assertTrue([c for c in self.net.calls if kind in c], kind)
        before = len(self.net.calls)
        self.day()
        self.assertEqual(len(self.net.calls), before)       # once a day

    def test_everything_gets_its_turn(self):
        for n in range(2):
            self.day(n)
        self.assertEqual({c for c in self.net.calls if c.endswith('.json')}, {f'{SHOP}/l/pack-{n}.json' for n in range(7)})
        self.assertEqual(len({c for c in self.net.calls if c.startswith(SITE + 'p') and c.endswith('/')}), 12)

    def test_what_a_buyer_stumbles_over(self):
        cases = {'picture': {'covers': []}, 'hidden': {'is_published': False},
                 'price': {'price_cents': None, 'price_formatted': None, 'display_price': None},
                 'other': {'description_html': '<p>Pickup Schedule for Home Bakers has 9 tabs.</p>'},
                 'name': {'name': 'Something Else Entirely'}}
        for problem, change in cases.items():
            with self.subTest(problem):
                net = Net()
                net.pages[f'{SHOP}/l/pack-0.json'] = json.dumps(product(0, **change)).encode()
                rows = live_check.walk_once(self.db, NOW, net, sleep=lambda _s: None)['problems']
                self.assertEqual([r[0] for r in rows], [problem])
        net = Net()
        net.pages[f'{SHOP}/l/pack-0.json'] = json.dumps(product(0, description_html='<p>More: <a href="x">'
                                                                'Pickup Schedule for Home Bakers</a></p>')).encode()
        self.assertEqual(live_check.walk_once(self.db, NOW, net, sleep=lambda _s: None)['problems'], [])

    def test_website_and_shop_problems(self):
        gone = (404, '', b'')
        cases = {'shop_closed': (SHOP + '/', gone), 'shop_empty': (SHOP + '/', (200, '', b'<html>nothing</html>')),
                 'site_closed': (SITE, gone), 'page_closed': (SITE + 'p03/', gone), 'page_picture': (SITE + 'home.png', gone),
                 'feed': (SITE + 'feed.xml', (200, '', b'<html>')), 'file': (SITE + 'free/budget.xlsx', (200, '', b'<html>not a sheet</html>')),
                 'channel': ('https://t.me/s/ourchannel', (200, '', b'<html>')), 'picture': ('https://files.gumroad.com/c0', gone),
                 'button': (SITE + 'p02/', (200, '', b'<a href="https://other.gumroad.com/l/x">Buy</a>'))}
        for problem, (url, answer) in cases.items():
            with self.subTest(problem):
                net = Net()
                net.change[url] = answer
                found = live_check.walk_once(self.db, NOW, net, sleep=lambda _s: None)
                self.assertEqual({p[0] for p in found['problems']}, {problem})
                self.assertIn(problem, live_check.WORDS)
        for problem, (_words, who) in live_check.WORDS.items():
            self.assertEqual(who == 'owner', problem in live_check.STEPS, problem)

    def test_a_product_page_that_is_gone(self):
        self.net.change[f'{SHOP}/l/pack-0.json'] = self.net.change[f'{SHOP}/l/pack-0'] = (404, '', b'')
        self.assertEqual(self.problems(self.day()), ['closed'])
        self.assertIn('Garden Budget Sheet', live_check.evening_line(self.db))

    def test_wrong_file_size_is_for_the_robot_only(self):
        pack = self.home / 'products' / 'upload' / '1-garden'
        pack.mkdir(parents=True)
        (pack / 'product.zip').write_bytes(b'x' * 6100)
        self.assertEqual(self.day()['open'], [])
        (pack / 'product.zip').write_bytes(b'x' * 90000)
        row = live_check.walk_once(self.db, NOW, self.net, sleep=lambda _s: None)
        self.assertEqual([p[0] for p in row['problems']], ['size'])
        self.assertEqual([live_check.size_bytes(w) for w in ('5.96 KB', '1.5 MB', '700 Bytes', 'big', None)],
                         [6103, 1572864, 700, None, None])

    def test_network_trouble_is_never_called_broken(self):
        """Down, too many requests, a bot wall: the walk leaves that place alone and claims nothing."""
        for answer in (OSError('down'), (429, '', b''), (503, '', b''), (200, 'text/html', b'<title>Just a moment...</title>')):
            net = Net()
            for url in list(net.pages):
                if 'gumroad' in url:
                    net.change[url] = answer
            found = live_check.walk_once(self.db, NOW, net, sleep=lambda _s: None)
            self.assertEqual(found['problems'], [], answer)
            self.assertGreater(found['unknown'], 0)
            if not isinstance(answer, Exception):
                self.assertLessEqual(len([c for c in net.calls if c.startswith(SHOP)]), 1)

    def test_said_once_and_again_only_when_it_comes_back(self):
        url = f'{SHOP}/l/pack-0.json'
        good = self.net.pages[url]
        self.net.pages[url] = json.dumps(product(0, covers=[])).encode()
        self.day()
        line = live_check.evening_line(self.db)
        self.assertIn('picture ledu (Garden Budget Sheet)', line)
        self.assertNotIn('\n', line)
        self.assertEqual(live_check.wanted(self.db), ['id0'])
        live_check.mark_reported(self.db)
        self.assertEqual(live_check.evening_line(self.db), '')
        self.day(1)                                          # pack 0 is seen again: 7 products, five a day
        self.assertEqual((live_check.evening_line(self.db), live_check.wanted(self.db)), ('', ['id0']))
        self.net.pages[url] = good
        for n in range(2, 5):
            self.day(n)
        self.assertEqual(live_check.wanted(self.db), [])
        self.net.pages[url] = json.dumps(product(0, covers=[])).encode()
        for n in range(5, 8):
            self.day(n)
        self.assertIn('Garden Budget Sheet', live_check.evening_line(self.db))

    def test_owner_step_comes_first_and_old_news_ends(self):
        self.net.change[SITE + 'p03/'] = (404, '', b'')
        self.net.change['https://t.me/s/ourchannel'] = (200, '', b'')
        self.day()
        self.assertRegex(live_check.evening_line(self.db), r'Telegram channel.*\+ 1 more.*/channel check')
        self.net.change = {url: OSError('down') for url in self.net.pages}
        for n in range(1, live_check.KEEP_DAYS + 2):
            row = self.day(n)
        self.assertEqual(row['open'], [])

    def test_lines_kept_by_the_last_run_are_delivered_first(self):
        with mock.patch.dict(os.environ, {'RUNNER_TEMP': str(self.home)}):
            state = self.home / 'robot-failure-state.json'
            state.write_text(json.dumps({'card_notes': [run_failure.FIXED]}))
            self.day()
            self.assertNotIn('card_notes', json.loads(state.read_text()))
        import message_diet
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM message_events').fetchone()[0], 1)

    def test_no_real_network_in_tests_and_the_robot_finds_it(self):
        import cowork_channel
        import message_diet
        with mock.patch.object(live_check, 'http_get', side_effect=AssertionError('network')):
            live_check.run(self.db, NOW)
        self.assertIn(('live_check', 'run'), cowork_channel.PARTS)
        self.assertIn('live_check', message_diet.EVENING_PARTS)

    def test_a_bundle_without_a_picture_in_the_shop(self):
        """24 Dec 2026, seen in the real shop: both bundles stood there as an empty folder sign."""
        cards = self.net.data['props']['sections'][0]['search_results']['products']
        cards.append({'name': 'Student Bundle: 3 Packs', 'thumbnail_url': None, 'id': 'bundle==', 'url': SHOP + '/l/pack-167?layout=profile'})
        self.net.pages[SHOP + '/'] = f'<div data-page="{html.escape(json.dumps(self.net.data))}">'.encode()
        self.day()
        self.assertEqual(live_check.wanted(self.db), ['bundle=='])
        self.assertIn('picture leni product undi (Student Bundle: 3 Packs)', live_check.evening_line(self.db))
        cards[-1]['thumbnail_url'] = 'https://files.gumroad.com/t'
        self.net.pages[SHOP + '/'] = f'<div data-page="{html.escape(json.dumps(self.net.data))}">'.encode()
        self.day(1)
        self.assertEqual(live_check.wanted(self.db), [])

    def test_pictures_once_a_week_and_the_shop_card(self):
        drawn = []

        def draw(url, target):
            drawn.append(url)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'jpg')
            return True
        for n in (0, 1, 6, 7):
            live_check.weekly_pictures(self.db, NOW + dt.timedelta(days=n), draw=draw)
        self.assertEqual(drawn, [SHOP + '/', SITE] * 2)
        import tg_health
        sent, photos = [], []
        ctx = {'db_path': self.db, 'now': NOW, 'send_text': lambda text, **_k: sent.append(text),
               'send_photo': lambda path, caption='': photos.append(path)}
        tg_health.handle('/health shop', ctx)
        self.assertIn('inka jaragaledu', sent[-1])
        self.net.pages[f'{SHOP}/l/pack-0.json'] = json.dumps(product(0, covers=[], price_cents=None, price_formatted=None,
                                                                     display_price=None)).encode()
        self.day()
        tg_health.handle('/health shop', ctx)
        self.assertEqual(len(photos), 4)
        self.assertIn('price ledu (Garden Budget Sheet)', sent[-1])
        for text in sent:
            self.assertLessEqual(len(text.splitlines()), 5)
            self.assertEqual(text.count('Next:'), 1)

    def test_without_a_browser_nothing_is_drawn(self):
        with mock.patch('shop_page._chrome', return_value=None):
            self.assertEqual(live_check.weekly_pictures(self.db, NOW), [])
            self.assertFalse(live_check.phone_picture(SITE, self.home / 'x.jpg'))

    def test_an_empty_shop_and_a_broken_database_row(self):
        empty = str(self.home / 'empty.db')
        found = live_check.walk_once(empty, NOW, self.net, sleep=lambda _s: None)
        self.assertEqual([c for c in self.net.calls if c.startswith(SHOP)], [])
        self.assertEqual([p for p in found['problems'] if p[0] != 'button'], [])


if __name__ == '__main__':
    unittest.main()
