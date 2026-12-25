"""T4-B: the shop look. OFF changes nothing; ON gives every page the header, menu and footer, a product page whose
first part is picture, name, 3 lines and the button, and a home page without a product twice."""
import os
import re
import unittest
from unittest.mock import patch

import landing_page
import site_look
import site_seo
import tg_sitelook
from tests.test_t4_a_extras import BASE, MODELS, Site, model

LONG = ('A home budget spreadsheet with 5 tabs. Keep your home in shape. It lets you plan repairs, log costs and see totals. '
        'Personal use only. Files included: plain text; spreadsheet (.xlsx); tabs: Instructions, Dashboard, Repairs, Costs, Calendar. '
        'Download files total 781 KB. How to use: Open the file. Type your tasks in Repairs. Log each cost in Costs. '
        'Personal use only; do not resell or share the files.')


class Facts(unittest.TestCase):
    def test_long_text_becomes_short_pieces_and_nothing_is_cut(self):
        facts = landing_page.pack_facts(model(1, 'Home Budget', description=LONG))
        self.assertEqual(facts['lines'], ['1 spreadsheet', 'Tabs: Dashboard, Repairs, Costs and 1 more', 'Instant download for personal use'])
        self.assertEqual(facts['how'], ['Open the file.', 'Type your tasks in Repairs.', 'Log each cost in Costs.'])
        self.assertEqual(len(facts['about']), 2)
        self.assertNotIn('...', str(facts))
        self.assertNotIn('Files included', str(facts['about']))

    def test_unknown_text_still_gives_a_page(self):
        facts = landing_page.pack_facts(model(1, 'Thing', description='', files=['a.pdf']))
        self.assertEqual(facts['lines'][0], '1 printable PDF')
        self.assertTrue(facts['inside'])


class Look(Site):
    def test_default_is_off_and_off_changes_nothing(self):
        self.assertFalse(site_look.is_on(self.db))
        self.build()
        before = {p: p.read_bytes() for p in self.site.rglob('*.html')}
        self.assertNotIn(b'site-head', b''.join(before.values()))
        site_look.set_on(True, self.db)
        self.build()
        self.assertIn('site-head', (self.site / 'index.html').read_text())
        site_look.set_on(False, self.db)
        self.fresh()
        self.build()
        self.assertEqual({p: p.read_bytes() for p in self.site.rglob('*.html')}, before)

    def look(self):
        site_look.set_on(True, self.db)
        return self.build()

    def test_style_is_small_and_on_every_page(self):
        self.assertLessEqual(len(site_look.STYLE.encode()), 15 * 1024)
        self.look()
        for path in self.site.rglob('*.html'):
            if path.name == 'app.html':
                continue                # an offline app is one closed file to save, not a page of the site
            text = path.read_text()
            self.assertEqual(text.count('<style>'), 1, path)
            self.assertEqual(text.count('class="site-head"'), 1, path)
            self.assertEqual(text.count('class="site-foot"'), 1, path)
            self.assertEqual(text.count('<h1'), 1, path)

    def test_home_has_no_product_twice_and_no_cut_text(self):
        self.look()
        home = (self.site / 'index.html').read_text()
        body = home[home.index('<main>'):home.index('</main>')]
        for m in MODELS:
            self.assertEqual(body.count('href="' + m['url'] + '"'), 1, m['title'])
        self.assertNotIn('...', body)
        self.assertLess(body.index('id="free-tools"'), body.index('id="packs"'))
        self.assertLessEqual(len(site_look.HOME_TITLE), 60)
        self.assertLessEqual(len(site_look.HOME_TEXT), 155)

    def test_product_page_order_and_kept_links(self):
        path = self.site / 'listed-1' / 'index.html'
        text = path.read_text().replace('</main>', '<section class="guides"><h2>Guides that use this pack</h2></section></main>').replace(
            '</body>', '<p><a href="https://example.gumroad.com/l/b">Also in a bundle: All money packs</a></p></body>')
        path.write_text(text)
        self.look()
        text = path.read_text()
        main = text[text.index('<main>'):]
        order = [main.index(x) for x in ('<img', '<h1>', 'class="points"', 'class="button"', 'What is inside', 'How it works', 'Questions', 'More packs')]
        self.assertEqual(order, sorted(order))
        self.assertEqual(main[:main.index('class="button"')].count('<li>'), 3)
        self.assertIn('Guides that use this pack', main)
        self.assertIn('Also in a bundle: All money packs', main)
        related = main[main.index('More packs'):]
        self.assertEqual(len(re.findall(r'href="' + BASE + r'/listed-\d+/"', related)), 2)
        self.assertNotIn(BASE + '/listed-1/"', related)

    def test_small_picture_without_pillow_comes_from_the_kept_copy(self):
        from PIL import Image
        folder = self.root
        Image.effect_noise((1280, 720), 90).convert('RGB').save(folder / 'cover.png')
        self.assertTrue(site_look.small_picture(folder / 'cover.png', folder / 'a.jpg', (640, 360), self.products))
        self.assertLessEqual((folder / 'a.jpg').stat().st_size, site_look.CARD_MAX)
        with patch.object(landing_page, 'HAS_PILLOW', False):
            self.assertTrue(site_look.small_picture(folder / 'cover.png', folder / 'b.jpg', (640, 360), self.products))
            self.assertFalse(site_look.small_picture(folder / 'cover.png', folder / 'c.jpg', (100, 50), self.products))
        self.assertEqual((folder / 'a.jpg').read_bytes(), (folder / 'b.jpg').read_bytes())

    def test_product_name_is_the_one_on_gumroad(self):
        import gumroad_autolist as auto
        import selltest_site
        self.assertEqual(selltest_site.gumroad_title(9, self.db), '')
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(9,1,'2026-12-23','listed','p',?,'sheets','Pet Cost Sheet')", ('https://x.gumroad.com/l/p',))
            conn.execute("INSERT INTO gumroad_attempts VALUES(8,1,'2026-12-23','failed','q',?,'sheets','Old name')", ('https://x.gumroad.com/l/q',))
        self.assertEqual(selltest_site.gumroad_title(9, self.db), 'Pet Cost Sheet')
        self.assertEqual(selltest_site.gumroad_title(8, self.db), '')

    def test_owner_command(self):
        ctx = {'chat_id': '7', 'db_path': self.db}
        with patch.dict(os.environ, TELEGRAM_CHAT_ID='7'):
            self.assertIsNone(tg_sitelook.handle('/sitelook on', dict(ctx, chat_id='8')))
            self.assertIsNone(tg_sitelook.handle('/site status', ctx))
            for text, state in (('/sitelook', False), ('/sitelook on', True), ('/sitelook', True), ('/sitelook off', False), ('/sitelook abc', False)):
                reply = tg_sitelook.handle(text, ctx)['text']
                self.assertEqual(site_look.is_on(self.db), state)
                self.assertLessEqual(len(reply.splitlines()), 5)
                self.assertEqual([l.startswith('Next:') for l in reply.splitlines()].count(True), 1)
                self.assertTrue(reply.splitlines()[-1].startswith('Next:'))


if __name__ == '__main__':
    unittest.main()
