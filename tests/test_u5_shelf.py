"""U5-E/H/I/J: partner page and kit, Notion shelf, first ratings, one public answer a day."""
import datetime as dt
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import notion_shelf
import owner_lines_check
import partner_page
import partners
import review_start
import sell_ready
import tg_reviews
from marketing import community
from tests.test_t4_a_extras import BASE, Site
from tests.test_u5_partners import NOW, Base

DAY = dt.timedelta(days=1)


class Page(Site):
    def test_only_with_the_owners_link_and_percent_only_after_his_yes(self):
        self.assertNotIn(BASE + '/partners/', self.build())
        partners.set_signup_link('https://example.gumroad.com/affiliates', self.db)
        self.assertIn(BASE + '/partners/', self.build())
        text = (self.site / 'partners' / 'index.html').read_text()
        self.assertIn('https://example.gumroad.com/affiliates', text)
        self.assertNotIn('percent', text[text.index('<main>'):])
        self.assertIsNone(sell_ready.check_money_text(text))
        partners.set_percent(30, self.db)
        self.build()
        self.assertIn('30 percent', (self.site / 'partners' / 'index.html').read_text())


class Kit(unittest.TestCase):
    def test_ten_pictures_five_texts_and_the_rules(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Pillow missing')
        with tempfile.TemporaryDirectory() as temp:
            packs = []
            for n in range(4):
                folder = Path(temp) / f'pack{n}'
                folder.mkdir()
                for i, name in enumerate(('cover', 'preview-1', 'preview-2')):
                    Image.new('RGB', (1280, 720), (30 * n, 60 * i, 120)).save(folder / f'{name}.png')
                packs.append((f'Family Budget Sheet {n}', folder))
            with zipfile.ZipFile(partner_page.build_kit(packs, Path(temp) / 'kit.zip')) as z:
                names = z.namelist()
                self.assertEqual(sum(n.startswith('pictures/') for n in names), 10)
                texts = [z.read(n).decode() for n in names if n.startswith('texts/')]
                self.assertIn('PLEASE DO NOT', z.read('READ-ME-FIRST.txt').decode())
            self.assertEqual(len(texts), 5)
            for text in texts:
                self.assertIn(partner_page.DISCLOSURE, text)
                self.assertIn('[your partner link]', text)
            with self.assertRaises(ValueError):
                partner_page.build_kit(packs[:2], Path(temp) / 'kit.zip')
        self.assertIsNone(partner_page.kit_path(None))


class Shelf(unittest.TestCase):
    def test_all_four_texts_follow_the_rules_we_read(self):
        for kind in notion_shelf.SHELF:
            sheet = notion_shelf.page(kind)
            self.assertEqual(notion_shelf.problems(sheet), [], kind)
            self.assertEqual(len(sheet['inside']), 4)
        bad = dict(sheet, full='The best official template, one-click. Get a coupon at https://x.example')
        self.assertGreaterEqual(len(notion_shelf.problems(bad)), 4)


class Ratings(Base):
    def ask(self, text):
        self.sent = []
        reply = tg_reviews.handle(text, self.ctx())['text']
        self.assertLessEqual(len(reply.splitlines()), 5, reply)
        self.assertEqual(reply.count('Next:'), 1, reply)
        self.assertEqual([p for p in owner_lines_check.problems(reply)], [], reply)
        return reply

    def test_words_never_ask_for_stars_or_pay(self):
        for text in (review_start.INVITE, review_start.FORM, review_start.THANKS):
            self.assertIsNone(review_start.BANNED.search(text))
        self.assertIn('good or bad', review_start.INVITE)
        self.assertIn('copy was free', review_start.INVITE)
        self.assertEqual(sum(review_start.FORM.count(f'\n{n}. ') for n in range(1, 9)), 4)

    def test_twenty_copies_ten_a_day_and_repairs_for_the_lead(self):
        self.assertIn('0/20', self.ask('/reviews start'))
        self.ask('/reviews start 17 https://example.gumroad.com/l/p17/TEST2027')
        self.assertEqual(len(self.sent), 2)
        self.assertIn('p17/TEST2027', self.sent[0][0])
        self.assertIn('store lo undali', self.ask('/reviews start 999 https://example.gumroad.com/l/p17/TEST2027'))
        self.assertIn('10 copies', self.ask('/reviews sent 17 15 budget group'))
        self.assertIn('Note cheyyaledu', self.ask('/reviews sent 17 5 budget group'))
        self.assertIn('printing', self.ask('/reviews answer 17 The page is cut off when I print it'))
        self.assertEqual(self.sent[0][0], review_start.THANKS)
        self.assertEqual(review_start.repairs(self.db)[0], (17, 'printing', 1))
        self.now = NOW + DAY
        self.assertIn('10 copies', self.ask('/reviews sent 17 15 budget group'))
        self.now = NOW + 2 * DAY
        self.assertIn('Note cheyyaledu', self.ask('/reviews sent 17 1 budget group'))
        self.assertIsNone(tg_reviews.handle('/reviews start', dict(self.ctx(), chat_id='99')))


class Answers(unittest.TestCase):
    def test_thirty_days_thirty_answers_with_a_read_rule(self):
        rules = json.loads(community.RULES.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(rules), 12)
        for rule in rules:
            self.assertRegex(rule['rules_url'], r'^https://')
            self.assertEqual(rule['date_read'], '2026-12-24')
            self.assertFalse(owner_lines_check.english_only(rule['rule_te']), rule['rule_te'])
        with tempfile.TemporaryDirectory() as temp:
            db, seen = str(Path(temp) / 'robot.db'), []
            for day in range(30):
                row = community.daily(db, NOW + day * DAY)
                self.assertEqual(row, community.daily(db, NOW + day * DAY))
                self.assertNotIn('http', row['answer'])              # no place we read allows a link to our own shop there
                seen.append(row['question'])
            self.assertEqual(len(set(seen)), 30)
            self.assertIsNone(community.daily(db, NOW + 30 * DAY))


del Base, Site      # shared set-ups, not tests of this module
if __name__ == '__main__':
    unittest.main()
