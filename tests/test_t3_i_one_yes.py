"""T3-C-1 / T3-I-1: ONE sheet with every live product (packs, bundles, free samples) before | after, one yes / no for
the whole look; T3-H-1: the new cover first, the old pictures leave only after the new ones are confirmed; undo."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cover_shop
import design_review
import gumroad_autolist as auto
import shop_front
import shop_pictures as sp
from gumroad_api import APIError
from tests import test_t3_b_live_pictures as live
from tests.t3_store import Store
from tests.test_t3_a_before_publish import READY

NOW = live.NOW
CHAT = int('1234' '5678')


def fake_write(folder, out, name='', members=(), sample=False):
    """The shape of cover_shop.write with quick plain pictures (the drawing itself: test_t3_d_shop_art)."""
    from PIL import Image
    out, n = Path(out), int(Path(folder).name.split('-')[0])
    (out / 'previews').mkdir(parents=True, exist_ok=True)
    made = []
    for i, file in enumerate([cover_shop.FILES['cover']] + ['previews/' + x for x in cover_shop.NAMES]):
        Image.new('RGB', (1280, 720), (n % 250, 10 * i, 90 + sample)).save(out / file)
        made.append(out / file)
    for kind, size in (('thumb', (1200, 1200)), ('pin', (1000, 1500))):
        Image.new('RGB', size, (n % 250, 200, 90)).save(out / cover_shop.FILES[kind])
    return {'style': cover_shop.STYLE, 'covers': made, 'thumb': out / cover_shop.FILES['thumb'], 'pin': out / cover_shop.FILES['pin']}


@unittest.skipUnless(READY, 'needs Pillow + poppler')
class OneYes(live.LivePictures):
    # only the helpers of the parent are used here; its own tests run in their module
    for _name in [n for n in dir(live.LivePictures) if n.startswith('test_')]:
        locals()[_name] = None
    del _name

    def setUp(self):
        super().setUp()
        for target, kw in ((('cover_shop.write'), {'side_effect': fake_write}),
                           (('cover_shop.read'), {'side_effect': lambda folder, name, *a: {'title': name, 'short': name}}),
                           (('cover_shop.square'), {'side_effect': lambda p: type('B', (), {'done': lambda s: __import__('PIL.Image').Image.new('RGB', (1200, 1200), 'navy')})()})):
            one = patch(target, **kw)
            one.start()
            self.addCleanup(one.stop)
        env = patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def yes(self):
        auto.put(design_review.STYLE_KEY, {'version': cover_shop.STYLE, 'state': 'approved'}, self.db)

    # ---- the sheet

    def test_one_sheet_has_all_25_products_and_is_asked_once(self):
        store = self.shop(live.NONE, live.NO_SQUARE, live.CUT)
        self.assertEqual(design_review.prepare(self.db, self.root, NOW), [])          # the store was not read yet
        self.go(store)
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews (aid,digest,folder,state,created) VALUES (1,'d','f','pending','x')")
        made = design_review.prepare(self.db, self.root, NOW)
        self.assertEqual(sorted(made), sorted(live.NONE + live.NO_SQUARE + live.CUT))
        self.assertEqual(design_review.pending(self.db), [])                           # the old questions left
        self.assertEqual(design_review.prepare(self.db, self.root, NOW), [])
        album = design_review.morning_album(self.db, NOW)
        self.assertEqual((album['kind'], len(album['paths'])), ('new', 1))
        self.assertEqual(album['keyboard'], [['/pics sheet approve', '/pics sheet reject']])
        lines = album['caption'].splitlines()
        self.assertLessEqual(len(lines), 5)
        self.assertEqual([l.startswith('Next:') for l in lines].count(True), 1)
        design_review.mark_album_sent(album, self.db, NOW)
        self.assertIsNone(design_review.morning_album(self.db, NOW + dt.timedelta(days=6)))
        late = design_review.morning_album(self.db, NOW + dt.timedelta(days=7))
        self.assertEqual((late['kind'], late['paths']), ('reminder', []))
        design_review.mark_album_sent(late, self.db, NOW + dt.timedelta(days=7))
        self.assertIsNone(design_review.morning_album(self.db, NOW + dt.timedelta(days=30)))

    def test_buttons_through_the_real_command_way(self):
        import telegram_inbox
        import tg_pictures
        say = lambda text: telegram_inbox.call_plugins(text, 't', CHAT, db_path=self.db, now=NOW, plugins=[tg_pictures])[1]
        with patch.dict(os.environ, {'TELEGRAM_CHAT_ID': str(CHAT)}):
            self.assertIn('inka tayaru kaaledu', say('/pics sheet approve')['text'])
            self.go(self.shop((32,)))
            design_review.prepare(self.db, self.root, NOW)
            self.assertIn('Approve ayyindi', say('/pics sheet approve')['text'])
            self.assertEqual(design_review.style_state(self.db), 'approved')
            self.assertIn('Reject chesanu', say('/pics sheet reject')['text'])
            self.assertEqual(design_review.style_state(self.db), 'rejected')
        self.assertEqual(tg_pictures.parse_pics('/pics styles'), ('list', None, None))    # still cover_styles' own word

    def test_only_a_new_look_asks_again_and_a_no_keeps_todays_pictures(self):
        store = self.shop((), (7,))
        self.go(store)
        design_review.prepare(self.db, self.root, NOW)
        design_review.decide_style(False, self.db, NOW)
        before = store.products['p7']['covers'][:]
        self.assertEqual(self.go(store, 1), [])
        self.assertEqual(store.products['p7']['covers'], before)
        self.assertEqual(design_review.prepare(self.db, self.root, NOW), [])
        with patch.object(cover_shop, 'STYLE', 'shelf-2'):
            self.assertEqual(design_review.prepare(self.db, self.root, NOW), [7])

    # ---- the swap

    def test_after_the_yes_every_product_follows_three_a_day_without_questions(self):
        aids = live.NONE + live.NO_SQUARE + live.CUT
        store = self.shop(live.NONE, live.NO_SQUARE, live.CUT)
        self.yes()
        text = {p['id']: [p[k] for k in ('name', 'description', 'price', 'short_url', 'files')] for p in store.list_products()}
        days = [self.go(store, d) for d in range(9)]
        self.assertTrue(all(len(d) <= 3 for d in days))
        self.assertEqual(sorted(a for d in days for a in d), sorted(aids))
        for p in store.list_products():
            self.assertEqual(len(p['covers']), 6)
            self.assertFalse([c for c in p['covers'] if c['id'].startswith('old')])
            self.assertEqual(text[p['id']], [p[k] for k in ('name', 'description', 'price', 'short_url', 'files')])
            self.assertEqual(sp.gap(p, self.db), 9)
        self.assertIsNone(design_review.morning_album(self.db, NOW))
        self.assertTrue(design_review.new_look(7, self.db))
        pack = self.root / 'upload' / '7-pack'
        self.assertEqual(shop_front.cover_source(7, pack, self.db), pack / 'premium' / 'cover-premium.png')

    def test_a_break_at_any_step_never_leaves_fewer_pictures_and_heals(self):
        for how in ('before', 'lost'):
            for at in (1, 4, 6, 7):
                with self.subTest(how=how, at=at):
                    self.setUp()
                    store = self.shop((), (), (20,), fail_at={at: how})
                    store.products['p20']['covers'] += [{'id': f'old20-{i}', 'url': f'https://x.gumroad.com/{i}', 'type': 'image'} for i in range(4)]
                    self.yes()
                    self.assertEqual(self.go(store), [])
                    self.assertGreaterEqual(len(store.products['p20']['covers']), 5)
                    self.assertEqual(store.products['p20']['covers'][0]['id'], 'old20')        # the old cover still leads
                    self.assertEqual(self.go(store, 1), [20])
                    self.assertEqual(len(store.products['p20']['covers']), 6)                  # nothing twice, no old one

    def test_never_more_than_the_limit_and_new_cover_is_first(self):
        store = self.shop((), (), (20,))
        store.products['p20']['covers'] += [{'id': f'old20-{i}', 'url': f'https://x.gumroad.com/{i}', 'type': 'image'} for i in range(5)]
        self.yes()
        most, normal = [], store.upload_image

        def upload(pid, path, **kw):
            out = normal(pid, path, **kw)
            most.append(len(store.products[pid]['covers']))
            return out
        with patch.object(store, 'upload_image', side_effect=upload):
            self.assertEqual(self.go(store), [20])
        self.assertLessEqual(max(most), sp.STORE_MAX)
        self.assertGreaterEqual(min(most), 6)
        order = [i for i, e in enumerate(store.log) if e[0] == 'PUT'][0]
        self.assertGreaterEqual(sum(e[0] == 'DELETE' for e in store.log[order:]), 1)
        self.assertEqual([c['id'] for c in store.products['p20']['covers']][0], 'c1')

    def test_store_that_ignores_the_order_keeps_the_old_pictures(self):
        store = self.shop((), (7,))
        self.yes()
        normal = store._request
        with patch.object(store, '_request', side_effect=lambda m, p, d=None: {'success': True} if m == 'PUT' else normal(m, p, d)):
            self.assertEqual(self.go(store), [])
        self.assertIn('old7', [c['id'] for c in store.products['p7']['covers']])

    def test_undo_brings_the_own_pictures_back_first(self):
        store = self.shop((), (7,))
        self.yes()
        self.assertEqual(self.go(store), [7])
        new = [c['id'] for c in store.products['p7']['covers']]
        self.assertTrue(sp.undo(store, 'p7', self.db, NOW, self.root))
        left = [c['id'] for c in store.products['p7']['covers']]
        self.assertGreaterEqual(len(left), 4)
        self.assertFalse(set(new) & set(left))
        self.assertEqual(self.go(store, 1), [])

    def test_older_file_on_the_store_waits_and_a_new_page_brings_new_pictures(self):
        import zipfile
        store = self.shop((), (7,))
        folder = self.root / 'upload' / '7-pack'

        def fill(text):
            with zipfile.ZipFile(folder / 'product.zip', 'w') as z:
                z.writestr('a.txt', text)
        fill('one')
        self.yes()
        store.products['p7']['files'][0]['size'] = 5
        self.go(store)                                                       # own square first (nothing new is promised)
        store.products['p7']['files'][0]['size'] = (folder / 'product.zip').stat().st_size
        self.go(store, 1)
        self.assertTrue(design_review.new_look(7, self.db))
        self.assertEqual(self.go(store, 2), [])
        fill('one and two')
        self.assertEqual(self.go(store, 3), [])                              # the store still sells the older file
        self.assertIn('kotha file kosam', sp.evening_line(self.db))
        sp.mark_reported(self.db)
        self.assertEqual(sp.evening_line(self.db), '')
        store.products['p7']['files'][0]['size'] = (folder / 'product.zip').stat().st_size
        self.assertEqual(self.go(store, 4), [7])

    def test_new_pack_gets_the_new_look_before_it_goes_live(self):
        from types import SimpleNamespace
        from tests.test_t3_a_before_publish import pictures
        self.yes()
        folder = pictures(self.root / 'upload' / '60-pack')
        store = Store([{'id': 'n1', 'published': False, 'covers': [{'id': 'link', 'url': 'https://x.gumroad.com/a', 'type': 'image'}]}])
        pack = SimpleNamespace(aid=60, pack=folder, name='Calm Planner', cover_url='https://x', bundle_members=(), sample_parent=0)
        self.assertEqual(sp.before_publish(store, 'n1', pack, self.db, self.root, NOW), 6)
        self.assertNotIn('link', [c['id'] for c in store.products['n1']['covers']])
        self.assertTrue((folder / 'premium' / 'pin-premium.png').is_file())
        with patch('cover_shop.write', side_effect=ValueError('x')):                  # not drawn: its own pictures
            store = Store([{'id': 'n2', 'published': False}])
            self.assertEqual(sp.before_publish(store, 'n2', pack, self.db, self.root, NOW), 4)


if __name__ == '__main__':
    unittest.main()
