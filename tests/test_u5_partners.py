"""U5-A/B/C/K/L: the places, one message each, /partners in the chat, reply drafts and numbers. No network."""
import datetime as dt
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gumroad_autolist as auto
import message_diet
import owner_lines_check
import partner_replies
import partner_words as words
import partners
import sell_ready
import telegram_inbox as inbox
import tg_listed
import tg_partners

CHAT = str(int('1234' '5678'))
NOW = dt.datetime(2026, 12, 25, 7, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
ROWS = partners.load()
DEMO = 'https://shop.example.com/page/'


class List(unittest.TestCase):
    def test_every_place_is_complete_new_enough_and_there_once(self):
        self.assertGreaterEqual(len(ROWS), 125)
        for field in ('key', 'home', 'page_url'):
            self.assertEqual(len({r[field] for r in ROWS}), len(ROWS), field)
        for r in ROWS:
            self.assertIn(r['group'], ('budget', 'jobs', 'business', 'students', 'lists'))
            self.assertIn(r['offer'], words.OFFERS, r['site'])
            for field in ('home', 'page_url', 'contact_url'):
                self.assertRegex(r[field], r'^https?://[^\s@]+$')
            self.assertGreaterEqual(r['page_date'], '2023-12', r['site'])
            self.assertRegex(r['date_read'], r'^2026-12-2\d$')
            self.assertNotRegex(json.dumps(r, ensure_ascii=False), r'[\w.+-]+@[\w-]+\.\w')            # no e-mail address
            self.assertIsNone(sell_ready.check_money_text(r['detail'] + ' ' + r['why']), r['site'])


def own_words(row, text):
    """Our part of the message: without the site's name, title and detail."""
    for part in (words.short_title(row['page_title']), row['detail'].rstrip('.'), row['site']):
        text = text.replace(part, '')
    return text


class Words(unittest.TestCase):
    def different(self, messages):
        split = [set(words.sentences(m)) for m in messages]
        for i, a in enumerate(split):
            for b in split[i + 1:]:
                self.assertLessEqual(len(a & b), min(len(a), len(b)) / 2, (a, b))

    def test_all_messages_are_short_name_the_page_and_differ(self):
        for r in ROWS:
            for offer in {words.offer_for(r)[0], *words.PACK_FOR.get(r['group'], ())}:
                text = words.message(r, DEMO, offer)
                self.assertTrue(words.LOW <= words.words(text) <= words.HIGH, (r['site'], words.words(text)))
                self.assertEqual(text.count('http'), 1)
                self.assertIn(words.short_title(r['page_title']), text)
                self.assertIn(r['detail'].rstrip('.'), text)
                self.assertIsNone(words.BANNED.search(own_words(r, text)), text)
                self.assertIsNone(sell_ready.check_money_text(own_words(r, text)), text)
            again = words.reminder(r, DEMO)
            self.assertLess(words.words(again), 75)
            self.assertIn(DEMO, again)
        self.different([words.message(r, DEMO) for r in ROWS])

    def test_the_same_pack_for_a_whole_group_still_gives_different_messages(self):
        for group, packs in words.PACK_FOR.items():
            self.different([words.message(r, DEMO, packs[0]) for r in ROWS if r['group'] == group])


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        with auto.connect(self.db) as conn:
            for n in (13, 16, 17, 56):
                conn.execute('INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,?,?,?,?)', (n, NOW.isoformat(), 'public_draft', f'Pack {n}', '{}', 'approved'))
        for n in (13, 16, 17, 56):
            assert tg_listed.set_listed(n, f'https://example.gumroad.com/l/p{n}', self.db, NOW)['ok']
        self.sent, self.now = [], NOW
        self.enterContext(patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.enterContext(patch.object(inbox, 'record_plugin_crash', side_effect=AssertionError('plugin crashed')))
        self.enterContext(patch.object(inbox, 'build_plugin_ctx', side_effect=lambda *a, **k: self.ctx()))

    def ctx(self):
        return {'chat_id': CHAT, 'db_path': self.db, 'now': self.now, 'products_dir': None,
                'send_text': lambda text, keyboard=None: self.sent.append((text, keyboard)) or True}

    def say(self, text):
        self.sent = []
        handled, reply = inbox.call_plugins(text, 't', CHAT, db_path=self.db, now=self.now)
        self.assertTrue(handled, text)
        card = reply.get('text') or self.sent[-1][0]
        self.assertLessEqual(len(card.splitlines()), 5, card)
        self.assertEqual(card.count('Next:'), 1, card)
        self.assertTrue(card.splitlines()[-1].startswith('Next:'), card)
        self.assertEqual(owner_lines_check.problems(card), [], card)
        return card


class Chat(Base):
    def first(self):
        return partners.today(self.db, self.now)[0][0]['n']

    def online(self, offer):
        partners.refresh_online(self.db, NOW, is_up=lambda url: url == partners.free_url(offer, self.db))

    def test_five_messages_to_copy_with_the_contact_page(self):
        self.assertIn('Ee roju'.lower(), self.say('/partners').lower())
        self.assertEqual(len(self.sent), 6)
        for (text, keys), (row, _what) in zip(self.sent, partners.today(self.db, NOW)):
            self.assertTrue(text.startswith('Hello ' + row['site']))
            self.assertEqual(keys['inline_keyboard'][0][0]['url'], row['contact_url'])
            self.assertLessEqual(len(keys['inline_keyboard'][1][0]['copy_text']['text']), 256)
            self.assertIn(f"utm_campaign=partner-{row['n']}", text)           # free pages offline: a listed pack to test
        button = self.sent[-1][1][0][0]
        self.assertEqual(button, '/partners sent ' + ' '.join(str(r['n']) for r, _w in partners.today(self.db, NOW)))
        self.assertIn('5 note chesanu', self.say(button))
        self.assertIn('5 ayipoyayi', self.say('/partners'))

    def test_a_message_never_links_to_a_page_that_is_not_online(self):
        row = next(r for r in ROWS if not r['offer'].startswith('pack-') and r['group'] != 'lists')
        self.assertTrue(partners.offer_link(row, self.db)[0].startswith('pack-'))
        self.assertIsNone(partners.offer_link(next(r for r in ROWS if r['group'] == 'lists'), self.db))   # free lists never get a paid pack
        url = partners.free_url(row['offer'], self.db)
        self.assertEqual(partners.refresh_online(self.db, NOW, is_up=lambda u: u == url), [url])
        self.assertEqual(partners.offer_link(row, self.db)[2], url)
        self.assertEqual(partners.refresh_online(self.db, NOW, is_up=lambda u: True), [url])              # looks once a day

    def test_one_reminder_after_seven_days_and_never_again(self):
        n = self.first()
        self.assertEqual(partners.sent([n, n, 9999], self.db, NOW), [n])
        self.assertEqual(partners.sent([n], self.db, NOW + 2 * DAY), [])
        self.assertEqual(partners.due_reminders(self.db, NOW + 6 * DAY), [])
        self.now = NOW + 7 * DAY
        self.assertIn('reminder', partners.evening_line(self.db, self.now))
        self.assertIn('Reminder', self.say('/partners'))
        self.assertIn('Last week I wrote', self.sent[0][0])
        self.assertIn('1 note chesanu', self.say(f'/partners sent {n}'))
        self.assertEqual(partners.due_reminders(self.db, NOW + 60 * DAY), [])
        self.assertEqual(partners.sent([n], self.db, NOW + 60 * DAY), [])

    def test_skip_and_answer_stop_the_reminder(self):
        rows = [r['n'] for r, _w in partners.today(self.db, NOW)]
        partners.sent(rows[:2], self.db, NOW)
        self.assertIn('note chesanu', self.say(f'/partners skip {rows[2]}'))
        self.assertIn('/partners listed', self.say(f'/partners reply {rows[0]} Yes, we will add it.'))
        self.assertTrue(self.sent[0][0].startswith('Hello,'))
        self.assertEqual([r['n'] for r in partners.due_reminders(self.db, NOW + 9 * DAY)], [rows[1]])
        self.assertIn('undali', self.say(f'/partners reply {rows[3]} hello'))

    def test_a_list_page_comes_with_its_rule_and_our_picture(self):
        lists = [r for r in ROWS if r['group'] == 'lists']
        for r in lists:
            self.assertFalse(owner_lines_check.english_only(r['rule_te']), r['rule_te'])
            self.assertTrue(r['suggest'] and r['suggest_url'].startswith('http'))
            self.assertTrue(tg_partners._picture(partners.free_url(r['offer'], self.db)), r['offer'])
        photos = []
        ctx = dict(self.ctx(), send_photo=lambda path, caption='': photos.append((path, caption)))
        self.online(lists[0]['offer'])
        tg_partners.handle('/partners', ctx)
        self.assertIn(lists[0]['site'], photos[0][1])

    def test_link_share_and_foreign_chat(self):
        self.assertIn('laaga ledu', self.say('/partners link https://evil.example.com/x'))
        self.assertIn('save chesanu', self.say('/partners link https://example.gumroad.com/affiliates'))
        self.assertIn('30 percent', self.say('/partners share 30'))
        self.assertIn('1 nunchi 75', self.say('/partners share 90'))
        self.assertIn('Inka evariki', self.say('/partners numbers'))
        self.assertIn('dorakaledu', self.say('/partners kit'))
        self.assertIsNone(tg_partners.handle('/partners', dict(self.ctx(), chat_id='99')))
        self.assertIsNone(tg_partners.handle('/partnership', self.ctx()))

    def test_free_place_of_the_day(self):
        import site_seo
        self.assertIn('live kaadu', self.say('/partners place'))
        auto.put(site_seo.RESULT_KEY, {'state': 'live', 'ts': '2026-12-17T06:00:00Z', 'day': '2026-12-17'}, self.db)
        self.assertIn('Free place 1/30', self.say('/partners place'))
        self.assertIn('1/30', self.say('/partners place done'))
        self.assertIn('Free place 2/30', self.say('/partners place'))

    def test_numbers_count_only_our_own_tag_and_say_when_it_is_early(self):
        import sale_sources
        n = self.first()
        partners.sent([n], self.db, NOW)
        self.assertTrue(partners.listed(n, 'https://blog.example.com/post', self.db))
        with auto.connect(self.db) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY, ts TEXT, count INTEGER, pack_id INTEGER)')
            for sale, campaign in enumerate((f'partner-{n}', 'store'), 1):
                conn.execute('INSERT INTO sales(id,ts,count) VALUES(?,?,1)', (sale, NOW.isoformat()))
                sale_sources.record(conn, f's{sale}', sale, {'url_params': {'utm_source': 'community', 'utm_campaign': campaign}})
        self.assertEqual(partners.sales(self.db), {n: 1})
        self.assertIn('1 pampincharu, 0 answers, 1 link pettaru, 1 sales (inka early', partners.weekly_line(self.db))
        self.assertIn('Clicks teliyavu', self.say('/partners numbers'))

    def test_plug_points_are_quiet_and_short(self):
        partners.run(self.db, NOW)                                             # no network in tests
        self.assertEqual(len(partners.evening_line(self.db, NOW).splitlines()), 1)
        self.assertIn('partners', message_diet.evening_parts(self.db, NOW))
        message_diet.parts_reported(['partners'], self.db, NOW)
        self.assertEqual(partners.evening_line(self.db, NOW), '')
        self.assertEqual(partners.evening_line(self.db, NOW + DAY), '')


class Replies(unittest.TestCase):
    CASES = {'yes': 'Sure, happy to add it to our page', 'price': 'How much does it cost?', 'sample': 'Please send me a sample', 'article': 'Could you write a guest post for us?',
             'no': 'No thanks, not interested', 'who': 'Who are you?', 'swap': 'Can we swap links?', 'logo': 'Can you make it with our logo?', 'paid_place': 'Our fee for a sponsored post is high',
             'terms': 'What commission do partners get?', 'problem': "The link doesn't work", 'later': 'Maybe later, we are busy', 'unclear': 'Hmm.'}

    def test_twelve_kinds_and_one_question_when_unclear(self):
        self.assertEqual(set(self.CASES), set(partner_replies.TEXTS))
        for kind, text in self.CASES.items():
            self.assertEqual(partner_replies.kind_of(text), kind, text)
            draft, note = partner_replies.draft(kind, ROWS[0], DEMO, None)
            self.assertNotRegex(draft + note, r'\{\w+\}')
            self.assertIsNone(sell_ready.check_money_text(draft))
            self.assertIsNone(words.BANNED.search(draft), draft)
            self.assertFalse(owner_lines_check.english_only(note), note)

    def test_more_answers_people_really_give(self):
        for text, kind in (('Yes, how much is it?', 'price'), ('No problem, we will add it', 'yes'), ('We don’t accept guest suggestions', 'no'),
                           ('I have to pass on this one', 'no'), ('Is there an affiliate program?', 'terms'), ('Can I get a free copy to look at?', 'sample')):
            self.assertEqual(partner_replies.kind_of(text), kind, text)

    def test_articles_are_ready_to_print(self):
        text = (Path(partners.LIST).parent / 'docs' / 'U5-GUEST-ARTICLES.md').read_text(encoding='utf-8')
        parts = text.split('\n---\n')[1:]
        self.assertEqual(len(parts), 3)
        for part in parts:
            self.assertTrue(600 <= len(re.findall(r"[A-Za-z0-9’'-]+", part)) <= 900)
            self.assertEqual(part.count('[free page]'), 1)
            self.assertIsNone(sell_ready.check_money_text(part))


if __name__ == '__main__':
    unittest.main()
