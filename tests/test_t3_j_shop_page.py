"""T3-J / T3-K: the shop's own home page: rules, switch (default OFF), publish with read-back, the way back, owner words."""
import copy
import datetime as dt
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cover_shop
import guardrails
import gumroad_autolist as auto
import shop_page
from gumroad_api import APIError
from tests.t3_store import Store

NOW = dt.datetime(2026, 12, 23, 9, tzinfo=dt.timezone.utc)
CHAT = int('1234' '5678')
NAMES = ['Family Monthly Budget Spreadsheet', 'ATS Resume and Cover Letter Kit', 'Client CRM Template for Freelancers',
         'Exam and Study Planner Printable', 'Energy-Based Daily Planner Printable', 'Free sample: Teacher Planner', 'Money Starter Bundle']


class PageStore(Store):
    """The fake store plus the shop page calls. scope=False = the token lacks edit_profile."""

    def __init__(self, products, page=None, scope=True, clean=True, change=lambda t: t):
        super().__init__(products)
        self.page, self.scope, self.clean, self.change, self.puts = page, scope, clean, change, 0

    def _request(self, method, path, data=None, **kw):
        if not path.startswith('/user/'):
            return super()._request(method, path, data, **kw)
        if not self.scope:
            raise APIError('scope ledu (403)', 403)
        if path == '/user/preview_custom_html':
            n = 0 if self.clean else 2
            return {'success': True, 'custom_html': data['custom_html'],
                    'sanitization_report': {'removed_tags': [], 'removed_attributes': [], 'total_removed': n, 'truncated': False}}
        assert path == '/user/custom_html'
        old = self.page
        if method == 'PUT':
            self.puts += 1
            self.page = self.change(data['custom_html']) if data['custom_html'] else None
        return {'success': True, 'custom_html': self.page, 'previous_custom_html': old}


def products():
    return [{'id': f'p{i}', 'name': n, 'description': 'd', 'price': 500, 'published': True, 'short_url': f'https://shop.gumroad.com/l/code{i}',
             'thumbnail_url': f'https://public-files.gumroad.com/t{i}.png' if i % 2 else None,
             'covers': [{'id': 'c', 'url': f'https://public-files.gumroad.com/c{i}.png', 'type': 'image'}] if i < 4 else []}
            for i, n in enumerate(NAMES)]


class ShopPage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.db = Path(tmp.name), str(Path(tmp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        auto.put('probe', {'ok': True}, self.db)
        auto.put('enabled', True, self.db)
        env = patch.dict(os.environ, {'GUMROAD_ACCESS_TOKEN': 'test-one', 'TELEGRAM_CHAT_ID': str(CHAT)})
        env.start()
        self.addCleanup(env.stop)

    def go(self, store, day=0):
        return shop_page.run(self.db, self.root, NOW + dt.timedelta(days=day), store)

    def say(self, text):
        import telegram_inbox
        import tg_shoppage
        return telegram_inbox.call_plugins(text, 't', CHAT, db_path=self.db, now=NOW, plugins=[tg_shoppage])[1]

    def test_page_keeps_the_rules_and_shows_every_product(self):
        items = shop_page.rows(products(), self.db)
        text = shop_page.page(items)
        self.assertEqual(shop_page.check(text, items), [])
        self.assertLessEqual(len(text.encode()), 150 * 1024)
        self.assertEqual(text.count('<a class="card"'), len(NAMES))
        for r in items:
            self.assertEqual(text.count(f'href="{r["link"]}"'), 1)
            self.assertIn(f'data-gumroad-product="{r["code"]}" data-gumroad-field="price"', text)
        self.assertIn('id="free"', text)                                             # samples strip first
        self.assertLess(text.index('id="free"'), text.index('id="money"'))
        for part in ('prefers-color-scheme:dark', 'data-gumroad-follow', 'data-gumroad-follow-message', 'products_total', 'How it works', 'Short answers'):
            self.assertIn(part, text)
        self.assertNotIn('Excel', text)
        big = shop_page.rows([dict(p, id=f'x{n}{p["id"]}', short_url=p['short_url'] + f'x{n}') for n in range(14) for p in products()], self.db)
        self.assertLessEqual(len(shop_page.page(big).encode()), 150 * 1024)          # 98 products still fit

    def test_bad_things_are_found(self):
        for bad in ('<p>Only $5</p>', '<img src="https://evil.example/x.png">', '<a href="https://evil.example/">x</a>', '<a href="#nowhere">x</a>',
                    '<form action="https://evil.example/">', '<script>fetch("x")</script>', '<p>5 dollars</p>'):
            self.assertTrue(shop_page.check(bad), bad)
        odd = dict(products()[0], name='<script>alert(1)</script> Budget', thumbnail_url='javascript:x')
        self.assertNotIn('<script>alert', shop_page.page(shop_page.rows([odd], self.db)))
        self.assertEqual(shop_page.rows([dict(products()[0], short_url='https://evil.example/l/a')], self.db), [])

    def test_colours_are_readable(self):
        for name, look in cover_shop.SHELVES.items():
            if name != 'Free samples':                    # that strip has its own dark brown words
                self.assertGreaterEqual(cover_shop.contrast(look[0], (255, 255, 255)), 4.5)
        rgb = lambda t: tuple(int(t[i:i + 2], 16) for i in (1, 3, 5))
        for ink, paper in (('#1b2028', '#fbfaf7'), ('#4b5563', '#fbfaf7'), ('#4b5563', '#ffffff'), ('#f3f4f6', '#14171c'), ('#c3c8d0', '#1e232b'),
                           ('#2a2205', '#ffe08a'), ('#4d3f0c', '#ffe08a')):
            self.assertGreaterEqual(cover_shop.contrast(rgb(ink), rgb(paper)), 4.5, (ink, paper))

    def test_default_off_then_yes_then_back(self):
        store = PageStore(products(), page='<p>the owner page</p>')
        self.assertEqual(self.go(store), 'off')
        self.assertEqual((store.page, store.puts), ('<p>the owner page</p>', 0))
        self.assertIn('ON', self.say('/shoppage on')['text'])
        self.assertEqual(self.go(store), 'live')
        self.assertIn('Family Monthly Budget', store.page)
        self.assertIn('live ayyindi', shop_page.evening_line(self.db))
        shop_page.mark_reported(self.db)
        self.assertEqual(shop_page.evening_line(self.db), '')
        self.assertEqual(self.go(store, 1), 'same')
        self.assertEqual(store.puts, 1)
        store.products['new'] = dict(products()[0], id='new', name='Pet Care Planner', short_url='https://shop.gumroad.com/l/pets')
        self.assertEqual(self.go(store, 2), 'live')                                   # a new product joins the page
        self.assertIn('OFF', self.say('/shoppage off')['text'])
        self.assertEqual(self.go(store, 3), 'back')
        self.assertEqual(store.page, '<p>the owner page</p>')
        self.assertEqual(self.go(store, 4), 'off')

    def test_no_page_before_means_gumroads_normal_page_after_off(self):
        store = PageStore(products(), change=lambda t: t + '\n')                      # the store may keep it slightly different
        self.say('/shoppage on')
        self.assertEqual(self.go(store), 'live')
        self.assertEqual(self.go(store, 1), 'same')
        self.say('/shoppage off')
        self.assertEqual(self.go(store, 2), 'back')
        self.assertIsNone(store.page)

    def test_missing_permission_is_told_once(self):
        store = PageStore(products(), scope=False)
        self.say('/shoppage on')
        self.assertEqual(self.go(store), 'scope')
        line = shop_page.evening_line(self.db)
        self.assertIn('edit_profile', line)
        self.assertNotIn('\n', line)
        shop_page.mark_reported(self.db)
        for day in range(1, 5):
            self.assertEqual(self.go(store, day), 'scope')
            self.assertEqual(shop_page.evening_line(self.db), '')
        store.scope = True
        with patch.dict(os.environ, {'GUMROAD_ACCESS_TOKEN': 'test-two'}):            # a new token is tried by itself
            self.assertEqual(self.go(store, 6), 'live')

    def test_unclean_check_or_a_page_the_owner_changed_is_left_alone(self):
        store = PageStore(products(), clean=False)
        self.say('/shoppage on')
        self.assertEqual(self.go(store), 'not_clean')
        self.assertEqual(store.puts, 0)
        store.clean = True
        self.assertEqual(self.go(store, 1), 'live')
        store.page = '<p>my own new page</p>'
        store.products['new'] = dict(products()[0], id='new', short_url='https://shop.gumroad.com/l/pets')
        self.assertEqual(self.go(store, 2), 'owner_page')
        self.assertEqual(self.go(store, 3), 'off')
        self.assertEqual(store.page, '<p>my own new page</p>')

    def test_products_are_never_changed(self):
        store = PageStore(products())
        before = copy.deepcopy(store.products)
        self.say('/shoppage on')
        self.go(store)
        self.assertEqual(store.products, before)

    def test_command_pictures_words_and_other_chats(self):
        import owner_lines_check as words
        import telegram_inbox
        import tg_shoppage
        self.assertIn('inka ledu', self.say('/shoppage')['text'])
        self.go(PageStore(products()))
        sent = []
        real = telegram_inbox.build_plugin_ctx
        with patch.object(telegram_inbox, 'build_plugin_ctx', side_effect=lambda *a, **k: dict(
                real(*a, **k), send_media_group=lambda p, caption='': sent.append(len(p)) or True,
                send_text=lambda t, keyboard=None: sent.append((t, keyboard)) or True)), \
                patch.object(shop_page, 'pictures', return_value=['a.png', 'b.png']):
            self.say('/shoppage')
        self.assertEqual(sent[0], 2)
        self.assertEqual(sent[1][1], [['/shoppage on', '/shoppage off']])
        self.assertIn('owner chat', telegram_inbox.call_plugins('/shoppage on', 't', 999, db_path=self.db, now=NOW, plugins=[tg_shoppage])[1]['text'])
        self.assertIsNone(shop_page.saved(self.db).get('wish'))
        for line in shop_page.LINES.values():
            self.assertFalse(words.english_only(line), line)

    def test_one_product_page_passes_the_check_call(self):
        product = {'title': 'Family Monthly Budget', 'fact': '12 tabs · dashboard', 'type': 'sheet', 'sample': False, 'members': [],
                   'facts': {'files': ['a.xlsx', 'README.md'], 'books': ['a.xlsx'], 'formulas': True, 'sizes': []}}
        links = [f'https://public-files.gumroad.com/{i}.png' for i in range(6)]
        text = shop_page.product_page(product, links, 'budget')
        self.assertEqual(shop_page.check(text), [])
        self.assertEqual(text.count('data-gumroad-action="buy"'), 2)
        self.assertEqual(len(re.findall('<img', text)), 6)
        store = PageStore(products())
        store._request = lambda m, p, d=None: {'success': True, 'custom_html': d['custom_html'], 'sanitization_report':
                                               {'removed_tags': [], 'removed_attributes': [], 'total_removed': 0, 'truncated': False}} \
            if (m, p) == ('POST', '/products/p0/preview_custom_html') else self.fail((m, p))
        self.assertTrue(shop_page.preview(store, text, '/products/p0/preview_custom_html'))

    def test_drawn_pictures_when_there_is_no_browser(self):
        if not cover_shop.mockups.available():
            self.skipTest('needs Pillow')
        self.go(PageStore(products()))
        with patch.object(shop_page, '_chrome', return_value=None):
            paths = shop_page.pictures(self.db, self.root, self.root)
        self.assertEqual([Path(p).name for p in paths], ['phone.png', 'computer.png'])


if __name__ == '__main__':
    unittest.main()
