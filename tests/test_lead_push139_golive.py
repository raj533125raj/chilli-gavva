"""Lead push139: /golive - one card, one yes; every part goes through its own owner command."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import design_review
import golive
import gumroad_autolist as auto
import guardrails
import owner_todo
import public_channel
import receipts
import site_articles
import site_look
import tg_golive
import tg_shorts

CHAT = '4242'
NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)


class GoLive(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = str(Path(temp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        self.enterContext(mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.sent, self.albums = [], []
        self.ctx = {'chat_id': CHAT, 'db_path': self.db, 'now': NOW, 'products_dir': temp.name,
                    'send_text': lambda text, keyboard=None, **_k: self.sent.append((text, keyboard)),
                    'send_media_group': lambda paths, caption='', **_k: self.albums.append(list(paths)) or True,
                    'send_photo': lambda *a, **k: True, 'channel_call': self.telegram}
        self.may_post = True

    def telegram(self, method, _params=None):
        """The read-only questions channel_check asks Telegram: (ok, result, code, words)."""
        if method == 'getChat':
            return True, {'id': -100, 'type': 'channel', 'title': 'Planners', 'username': 'chilligavvaplanners'}, 200, ''
        if method == 'getMe':
            return True, {'id': 7}, 200, ''
        if method == 'getChatMemberCount':
            return True, 2, 200, ''
        return True, {'status': 'administrator' if self.may_post else 'left', 'can_post_messages': self.may_post}, 200, ''

    def ready(self):
        """A shop where the style sheet, the shop page and articles are waiting for the owner."""
        import cover_shop
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-12-20','listed','p1','https://gumroad.com/l/p1','sheets','Pack')")
        auto.put(design_review.STYLE_KEY, {'version': cover_shop.STYLE, 'state': 'waiting'}, self.db)
        auto.put(site_articles.STATE_KEY, {'ready': 9, 'titles': ['How to plan a month']}, self.db)
        patcher = mock.patch('shop_page.saved', side_effect=lambda db=None: dict(rows=[1], **(auto.get('t_shop', {}, db) or {})))
        patcher.start(); self.addCleanup(patcher.stop)
        saver = mock.patch('shop_page._save', side_effect=lambda db, **f: auto.put('t_shop', dict(auto.get('t_shop', {}, db) or {}, **f), db))
        saver.start(); self.addCleanup(saver.stop)

    def states(self):
        return {key: state for _n, key, _w, state in golive.states(self.db)}

    def ask(self, text):
        answer = tg_golive.handle(text, self.ctx)
        return (answer or {}).get('text', '')

    def test_everything_starts_off_and_only_the_owner_is_heard(self):
        self.assertEqual(set(self.states().values()), {'off', 'wait'})
        self.assertIsNone(tg_golive.handle('/golive yes', dict(self.ctx, chat_id='99')))
        self.assertIsNone(tg_golive.handle('hello', self.ctx))
        self.assertNotIn('on', self.states().values())

    def test_the_card_shows_pictures_first_and_one_button(self):
        self.ready()
        self.assertEqual(tg_golive.handle('/golive', self.ctx).get('handled'), True)
        self.assertEqual(len(self.albums), 1)
        self.assertGreaterEqual(len(self.albums[0]), 3)
        text, keyboard = self.sent[-1]
        self.assertLessEqual(len(text.splitlines()), 12)
        self.assertEqual(text.count('Next:'), 1)
        self.assertEqual(keyboard[0], [golive.BUTTON])
        self.assertNotIn('on', self.states().values())          # looking changes nothing

    def test_one_yes_switches_all_parts_through_their_own_commands(self):
        self.ready()
        with mock.patch('channel_plan.start', return_value='7 posts ready.'):
            text = self.ask(golive.BUTTON)
        self.assertEqual(set(self.states().values()), {'on'}, text)
        self.assertIn('files, photos, website, shop page, channel, roju video, thank-you words, articles', text)     # V5-K: names, not numbers
        self.assertTrue(site_look.is_on(self.db) and tg_shorts.is_on(self.db) and receipts.is_on(self.db))
        self.assertTrue(public_channel.username(self.db))
        self.assertEqual(owner_todo._golive(self.db), [])
        self.assertIn('already', self.ask('/golive yes'))

    def test_a_channel_without_the_right_stays_off_with_the_reason_and_the_rest_goes_on(self):
        self.ready()
        self.may_post = False
        text = self.ask('/golive yes')
        now = self.states()
        self.assertEqual(now.pop('channel'), 'off')
        self.assertEqual(set(now.values()), {'on'})
        self.assertRegex(text, r'5\. ⚠️')

    def test_parts_that_are_not_ready_wait_and_are_said_so(self):
        text = self.ask('/golive yes 2')
        self.assertIn('⏳', text)
        self.assertEqual(self.states()['photos'], 'wait')

    def test_no_and_off(self):
        self.ready()
        self.ask('/golive no 6')
        self.assertEqual(self.states()['video'], 'no')
        with mock.patch('channel_plan.start', return_value=''):
            self.ask('/golive yes')
        now = self.states()
        self.assertEqual(now.pop('video'), 'no')
        self.assertEqual(set(now.values()), {'on'})
        self.ask('/golive off')
        self.assertNotIn('on', self.states().values())
        self.assertIn('Number 1', self.ask('/golive yes 12'))

    def test_one_todo_row_replaces_the_rows_it_covers(self):
        self.ready()
        rows = owner_todo._all(self.db, NOW)
        kinds = [r['kind'] for r in rows]
        self.assertEqual(kinds.count('golive'), 1)
        self.assertEqual(rows[0]['kind'], 'golive')
        self.assertNotIn('articles', kinds)
        golive.refuse(self.ctx, (3,))
        kinds = [r['kind'] for r in owner_todo._all(self.db, NOW)]
        self.assertNotIn('golive', kinds)                       # answered: never asked again as one row
        self.assertIn('articles', kinds)

    def test_a_robot_that_sells_nothing_yet_asks_nothing(self):
        self.assertEqual(golive.todo_rows(self.db), [])
        self.assertIsNone(golive.morning_album(self.db, NOW))

    def test_morning_album_once_then_one_reminder(self):
        self.ready()
        first = golive.morning_album(self.db, NOW)
        self.assertEqual(first['kind'], 'golive')
        self.assertTrue(first['paths'])
        golive.mark_album_sent(first, self.db, NOW)
        self.assertIsNone(golive.morning_album(self.db, NOW + dt.timedelta(days=1)))
        again = golive.morning_album(self.db, NOW + dt.timedelta(days=3))
        self.assertEqual(again['paths'], [])
        golive.mark_album_sent(again, self.db, NOW + dt.timedelta(days=3))
        self.assertIsNone(golive.morning_album(self.db, NOW + dt.timedelta(days=9)))

    def test_nothing_here_touches_price_name_link_or_refund(self):
        text = (Path(golive.__file__)).read_text(encoding='utf-8')
        for word in ('set_price', 'update_listing', 'refund_choice', 'newyear_offer', 'delete'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
