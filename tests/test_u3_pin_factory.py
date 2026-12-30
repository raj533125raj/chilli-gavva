"""U3-B / C: 300 pins with their own words and pictures, and six feeds that grow a little every day."""
from collections import Counter
import datetime as dt
import itertools
import json
import re
import unittest
import xml.etree.ElementTree as ET

import gumroad_autolist as auto
import pin_factory as pf
import pin_ready
import pin_words
import pinterest_rss
from tests.test_t4_a_extras import BASE, MODELS, Site

MEDIA = '{http://search.yahoo.com/mrss/}'


def grams(text):
    words = re.findall(r'[a-z0-9]+', text.lower())
    return {tuple(words[i:i + 3]) for i in range(len(words) - 2)}


def day(n):
    return dt.datetime(2026, 12, 26, 9, tzinfo=dt.timezone.utc) + dt.timedelta(days=n)


class Pins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = pf.pins()

    def test_300_pins_and_every_picture_is_there(self):
        self.assertGreaterEqual(len(self.rows), 300)
        self.assertEqual({p.stem for p in pf.ASSETS.glob('*.jpg')}, {r['id'] for r in self.rows})
        self.assertEqual(set(pin_words.BOARDS), {r['board'] for r in self.rows})
        self.assertGreaterEqual(min(r['least'] for r in self.rows), 44)
        self.assertLess(max(r['bytes'] for r in self.rows), 130 * 1024)
        for r in self.rows:
            self.assertEqual((pf.ASSETS / (r['id'] + '.jpg')).stat().st_size, r['bytes'], r['id'])

    def test_the_file_is_made_from_the_words_of_today(self):
        keys = ('id', 'page', 'board', 'season', 'headline', 'title', 'description')
        self.assertEqual([{k: r[k] for k in keys} for r in self.rows], [{k: e[k] for k in keys} for e in pin_words.entries()])

    def test_lengths_and_no_empty_promise(self):
        for r in self.rows:
            for key, limit in (('title', 100), ('description', 500), ('headline', 90)):
                self.assertEqual(pin_ready.text_problems(r[key], key, limit), [], r['id'])
            self.assertGreater(len(r['description']), 120, r['id'])
            self.assertNotRegex(r['title'] + r['description'], r'(?i)guarantee|best.?selling|get rich|cure|[$€£₹]')

    def test_no_two_pins_read_the_same(self):
        for key in ('title', 'headline', 'description'):
            self.assertEqual([t for t, n in Counter(r[key].lower() for r in self.rows).items() if n > 1], [], key)
        sets = [(r['id'], grams(r['description'])) for r in self.rows]
        for (a, x), (b, y) in itertools.combinations(sets, 2):
            self.assertLess(len(x & y) / len(x | y), 0.7, (a, b))

    def test_no_two_pins_look_the_same(self):
        try:
            from PIL import Image, ImageChops
        except ImportError:
            self.skipTest('Pillow is needed')
        small = []
        for r in self.rows:
            with Image.open(pf.ASSETS / (r['id'] + '.jpg')) as image:
                self.assertEqual(image.size, (1000, 1500))
                image.draft('RGB', (250, 375))
                small.append((r['id'], image.convert('RGB').resize((12, 18)).getchannel('R').tobytes()))
        # every Pin against all the ones after it, one Pin per line of a picture: the same sums, counted by Pillow
        for n, (a, one) in enumerate(small[:-1]):
            rest = small[n + 1:]
            lines = Image.frombytes('L', (216, len(rest)), b''.join(dots for _, dots in rest))
            away = ImageChops.difference(lines, Image.frombytes('L', (216, len(rest)), one * len(rest)))
            for (b, _), mean in zip(rest, away.convert('F').resize((1, len(rest)), Image.Resampling.BOX).getdata()):
                self.assertGreater(mean, 1.0, (a, b))


class Days(unittest.TestCase):
    def test_60_days_without_a_repeat_or_an_empty_day(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            db, rows, before = root + '/r.db', pf.pins(), {}
            for n in range(60):
                state = pf.release(rows, db, day(n))
                self.assertEqual(pf.release(rows, db, day(n)), state)      # a second run on the same day adds nothing
                new = {i for i in state if i not in before}
                self.assertTrue(1 <= len(new) <= 10, (n, len(new)))
                self.assertEqual({k: state[k] for k in before}, before)
                before = state
            known = {r['id']: r for r in rows}
            season = [i for i, d in before.items() if d <= pf.SEASON_END and known[i]['season']]
            other = [i for i, d in before.items() if d <= pf.SEASON_END and not known[i]['season']]
            self.assertGreater(len(season), 100)
            left = [r['id'] for r in rows if r['season'] and before.get(r['id'], '9') > pf.SEASON_END]
            self.assertTrue(not left or len(other) < 7, (left, other))      # seasonal first; else at most a board's first pin
            first = [known[i] for i, d in before.items() if d == '2026-12-26']
            self.assertEqual(len({r['page'] for r in first}), 10)
            self.assertEqual({r['board'] for r in first}, set(pin_words.BOARDS))

    def test_a_small_stock_goes_slowly(self):
        self.assertEqual([pf.quota(n) for n in (500, 151, 150, 60, 12, 1, 0)], [10, 10, 10, 4, 1, 1, 0])


class Feeds(Site):
    def items(self, board):
        return ET.parse(self.site / 'boards' / (board + '.xml')).getroot().findall('channel/item')

    def test_the_feeds_follow_the_official_rules(self):
        self.build()
        self.check(10)
        auto.put(pf.STATE_KEY, {r['id']: '2026-12-26' for r in pf.pins()}, self.db)      # and later, when all are out
        pf.build(self.site, MODELS, BASE, self.db, None, self.products)
        self.check(sum(1 for r in pf.pins() if (self.site / r['page'] / 'index.html').is_file()))

    def check(self, expected):
        total = 0
        for board, (name, _about) in pin_words.BOARDS.items():
            root = ET.parse(self.site / 'boards' / (board + '.xml')).getroot()
            self.assertEqual((root.tag, root.get('version'), root.findtext('channel/title')), ('rss', '2.0', name))
            for it in self.items(board):
                total += 1
                link, image = it.findtext('link'), it.find('enclosure')
                self.assertTrue(link.startswith(BASE + '/'))
                self.assertTrue((self.site / link[len(BASE) + 1:].split('?')[0] / 'index.html').is_file(), link)
                self.assertIn('utm_source=pinterest', link)
                file = self.site / image.get('url')[len(BASE) + 1:]
                self.assertEqual((file.stat().st_size, image.get('type')), (int(image.get('length')), 'image/jpeg'))
                self.assertEqual(it.find(MEDIA + 'content').get('url'), image.get('url'))
                self.assertLessEqual(len(it.findtext('title')), 100)
                self.assertLessEqual(len(it.findtext('description')), 500)
        self.assertEqual(total, expected)
        self.assertEqual(len(list((self.site / 'boards').glob('*.jpg'))), expected)      # only released pictures go online

    def test_the_next_day_adds_at_the_end_and_keeps_the_old(self):
        self.build()
        pf.build(self.site, MODELS, BASE, self.db, day(400), self.products)
        first = {b: [i.findtext('guid') for i in self.items(b)] for b in pin_words.BOARDS}
        pf.build(self.site, MODELS, BASE, self.db, day(401), self.products)
        for b in pin_words.BOARDS:
            now = [i.findtext('guid') for i in self.items(b)]
            self.assertEqual(now[:len(first[b])], first[b])
            self.assertEqual(len(now), len(set(now)))
        self.assertGreaterEqual(sum(len(self.items(b)) for b in pin_words.BOARDS), 30)

    def test_the_clean_up_keeps_the_feeds_and_a_lost_page_leaves_the_feed(self):
        import shutil
        import site_extras
        self.build()
        self.assertIn('boards', site_extras.owned_names())
        page = self.items('budget')[0].findtext('link')[len(BASE) + 1:].split('?')[0]
        shutil.rmtree(self.site / page)
        pf.build(self.site, MODELS, BASE, self.db, None, self.products)
        self.assertFalse([i for i in self.items('budget') if page in i.findtext('link')])

    def test_the_owner_gets_the_six_new_links(self):
        self.build()
        auto.put(pinterest_rss.LIVE_KEY, [r['url'] for r in pf.status(self.db)['feeds']], self.db)
        self.assertEqual([r['board'] for r in pinterest_rss.live_feeds(self.db)], [n for n, _a in pin_words.BOARDS.values()])

    def test_the_evening_line_comes_once(self):
        self.assertEqual(pf.evening_line(self.db), '')
        self.build()
        line = pf.evening_line(self.db)
        self.assertIn('10 kotha pins', line)
        self.assertNotIn('\n', line)
        pf.mark_reported(self.db)
        self.assertEqual(pf.evening_line(self.db), '')

    def test_a_problem_with_the_pins_never_stops_the_site(self):
        from unittest.mock import patch
        with patch.object(pf, 'build', side_effect=ValueError('x')), self.assertLogs('site_extras', 'WARNING'):
            self.build()
        self.assertTrue((self.site / 'sitemap.xml').is_file())


class Packs(Site):
    def test_three_pins_for_a_pack_and_no_drawing_in_the_publishing_job(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow is needed')
        import builtins
        from unittest.mock import patch
        for number in (1, 2):
            for name, color in (('cover', '#335566'), ('preview-1', '#ffffff'), ('preview-2', '#eeeeee')):
                Image.new('RGB', (1280, 720), color).save(self.site / f'listed-{number}' / (name + '.png'))
        rows = pf.pack_pins(self.site, MODELS, self.products)
        self.assertEqual(Counter(r['page'] for r in rows), {'listed-1': 3, 'listed-2': 3})
        self.assertEqual(len({r['title'] for r in rows}), 6)
        self.assertEqual(len({r['description'] for r in rows}), 6)
        real = builtins.__import__

        def no_pillow(name, *args, **kw):
            if name == 'PIL' or name.startswith('PIL.'):
                raise ImportError(name)
            return real(name, *args, **kw)
        with patch.object(builtins, '__import__', no_pillow):
            again = pf.pack_pins(self.site, MODELS, self.products)
        self.assertEqual(json.dumps(again), json.dumps(rows))


if __name__ == '__main__':
    unittest.main()
