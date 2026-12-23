"""T3-L-1: once a day the public shop is looked at like a visitor (fake network); T3-M-1: three pins per product and a
pin for a free printable or tool."""
import datetime as dt
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cover_shop
import gumroad_autolist as auto
import pin_designs
import pin_ready
import shop_pictures as sp
from tests import test_t3_b_live_pictures as live
from tests import test_t3_d_shop_art as art
from tests.test_t3_a_before_publish import READY

NOW = live.NOW


class Web:
    """The public pages: what a visitor gets, taken from the fake store (changes = what is different there)."""

    def __init__(self, store, changes=None, robots='User-agent: *\nAllow: /'):
        self.store, self.changes, self.robots, self.asked = store, changes or {}, robots, []

    def __call__(self, url, timeout=15):
        self.asked.append(url)
        if url.endswith('/robots.txt'):
            return self.robots
        assert url.startswith('https://shop.gumroad.com/l/pack-') and url.endswith('.json'), url
        pid = 'p' + url.split('pack-')[1][:-5]
        product = self.store.products[pid]
        data = {'name': product['name'], 'covers': product['covers'], 'thumbnail_url': product['thumbnail_url'], 'attributes': []}
        change = self.changes.get(pid, {})
        if change == 'down':
            raise OSError('x')
        return json.dumps(dict(data, **change))


@unittest.skipUnless(READY, 'needs Pillow + poppler')
class PhotoCheck(unittest.TestCase):
    setUp = live.LivePictures.setUp
    shop = live.LivePictures.shop

    def check(self, store, web, day=0):
        return sp.photo_check(store.list_products(), self.db, NOW + dt.timedelta(days=day), web, wait=0)

    def test_gaps_and_equal_names_are_found_once_a_day(self):
        store = self.shop((32,), (7,), (20, 21))
        for pid in ('p20', 'p21'):
            store.products[pid]['covers'] = [{'id': str(i), 'type': 'image', 'url': 'https://x.gumroad.com/a'} for i in range(4 if pid == 'p20' else 2)]
        store.products['p21']['name'] = store.products['p20']['name']
        web = Web(store)
        seen = self.check(store, web)
        self.assertEqual((seen['seen'], seen['none'], seen['square'], seen['few'], seen['names']), (4, [32], [7], [21], [[20, 21]]))
        asked = len(web.asked)
        self.check(store, web)
        self.assertEqual(len(web.asked), asked)                                        # one look a day
        line = sp.evening_line(self.db)
        self.assertIn('okate peru: #20, #21', line)
        self.assertNotIn('\n', line)
        sp.mark_reported(self.db)
        self.assertEqual(sp.evening_line(self.db), '')
        self.check(store, web, 1)
        self.assertEqual(sp.evening_line(self.db), '')                                 # the same list is not said again
        web.changes['p20'] = {'covers': []}
        self.check(store, web, 2)
        self.assertIn('photo ledu: #20, #32', sp.evening_line(self.db))

    def test_unreadable_pages_and_robots_claim_nothing(self):
        store = self.shop((32, 35))
        self.assertEqual(self.check(store, Web(store, {'p32': 'down', 'p35': {'covers': None}}))['none'], [])
        web = Web(store, robots='User-agent: *\nDisallow: /')
        self.assertEqual(self.check(store, web)['seen'], 0)
        self.assertEqual(len(web.asked), 1)
        self.assertEqual(sp.public_json('https://evil.example/l/a'), '')

    def test_run_repairs_first_then_looks_and_a_test_run_never_uses_the_network(self):
        store = self.shop((32,))
        with patch('public_store.http_get', side_effect=AssertionError('network')):
            self.assertEqual(sp.run(self.db, self.root, NOW, store), [32])
        web = Web(store)
        with patch('time.sleep'):
            sp.run(self.db, self.root, NOW, store, fetch=web)
        self.assertEqual(auto.get(sp.CHECK_KEY, {}, self.db)['none'], [])


@unittest.skipUnless(READY, 'needs Pillow + poppler')
class Pins(unittest.TestCase):
    setUpClass = classmethod(art.Pictures.setUpClass.__func__)
    tearDownClass = classmethod(art.Pictures.tearDownClass.__func__)

    def test_three_pins_with_large_words_pass_the_posting_check(self):
        for key, pack in self.packs.items():
            folder = self.root / f'{key}-live'
            cover_shop.write(pack, folder / 'premium')
            data = pin_designs.write(folder, 'Calm Daily Planner', 'https://shop.gumroad.com/l/calm')
            self.assertEqual(data['check'], {'ok': True, 'problems': []}, key)
            self.assertEqual([p['file'] for p in data['pins']], list(pin_designs.FILES))
            for pin in data['pins']:
                self.assertEqual(pin_ready.check_ready_pin(pin, folder / 'premium' / 'pins' / pin['file']), [])
                self.assertGreaterEqual(min(b['size'] for b in pin['layout']), 40, (key, pin['file']))
            third = data['pins'][2]
            stamped = 'EXAMPLE' in [b['text'] for b in third['layout']]
            self.assertEqual(stamped, 'filled in' in third['description'], key)          # the words match the picture
        self.assertEqual(data['look'], cover_shop.STYLE)

    def test_words_never_promise_printing_for_files_that_are_not_printed(self):
        words = json.dumps(pin_designs.texts('Client Tracker', 'https://shop.gumroad.com/l/x', printable=False, filled=False)).lower()
        self.assertNotIn('print', words)
        self.assertNotIn('filled', words)

    def test_free_pin(self):
        page = self.root / 'page.png'
        art.Image.new('RGB', (900, 1200), 'white').save(page)
        made = cover_shop.make_free_pin('Weekly Meal Planner', page, self.root / 'free.png')
        self.assertEqual(pin_ready.check_layout(made['layout'], 1000, 1500, 'free'), [])
        with art.Image.open(made['file']) as im:
            self.assertEqual(im.size, (1000, 1500))
        self.assertGreaterEqual(min(b['size'] for b in made['layout']), 40)
        self.assertLess(Path(made['file']).stat().st_size, 500 * 1024)
        self.assertEqual(' '.join(b['text'] for b in made['layout'] if b['role'] == 'title'), 'Weekly Meal Planner')


if __name__ == '__main__':
    unittest.main()
