"""T5-B: 30 planned posts, the album first, at most every third post a product, the page only after a yes."""
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import channel_check
import channel_page
import channel_plan as plan
import channel_queue
import guardrails
import gumroad_autolist as auto
import public_channel
import tg_channel

OWNER = str(int('1234' '5678'))
NAME = '@calm_templates'
NOW = dt.datetime(2026, 12, 24, 6, tzinfo=dt.timezone.utc)
BASE = 'https://raj533125raj.github.io/chilli-gavva'


def goods(*_a, **_k):
    return [dict(kind='product', ref=f'pack:{n}', text=f'Budget sheet {n}\nLook at the real pages here. The full file list is on the product page.',
                 link=f'https://gumroad.com/l/pack-{n}?utm_source=channel', picture='') for n in range(1, 13)]


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.db = str(self.tmp / 'robot.db')
        guardrails.connect(self.db).close()
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        auto.put('site_health', {'state': 'live'}, self.db)
        self.enterContext(patch.dict(os.environ, {'TELEGRAM_CHAT_ID': OWNER, 'TELEGRAM_BOT_TOKEN': ''}))
        self.enterContext(patch('channel_plan.products', side_effect=goods))
        self.enterContext(patch.object(guardrails, '_TEST_DATABASE', self.db))
        self.sent, self.albums = [], []

    def images(self, item, *_a):
        path = self.tmp / f"{item['n']}.png"
        path.write_bytes(b'x')
        return [str(path)] * (3 if item['kind'] == 'product' else 1)

    def day(self, n, **kw):
        with patch('channel_plan.images', side_effect=self.images):
            return plan.run(self.db, NOW + dt.timedelta(days=n), send=lambda *a: self.sent.append(a) or True,
                            send_album=lambda *a: self.albums.append(a) or True, env={}, **kw)

    def on(self):
        auto.put('connected_public_channel', NAME, self.db)
        auto.put('public_channel', NAME, self.db)
        with patch('channel_plan.images', side_effect=self.images):
            return plan.start(self.db, None, NOW, lambda *a: self.albums.append(a) or True)


class Plan(Base):
    def test_thirty_different_posts_in_season_with_the_right_mix(self):
        self.assertEqual(plan.make(self.db, None, NOW), 30)
        items = plan.rows(self.db)
        kinds = [i['kind'] for i in items]
        self.assertEqual((kinds.count('product'), kinds.count('free')), (10, 15))      # U4-H: 12 printables, then the tools
        for a, b, c in zip(kinds, kinds[1:], kinds[2:]):
            self.assertLessEqual([a, b, c].count('product'), 1)
        self.assertEqual(len({i['ref'] for i in items}), 30)
        tips = [i['text'] for i in items if i['kind'] == 'tip']
        for n, text in enumerate(tips):
            self.assertTrue(channel_queue.truth_ok(text), text)
            self.assertFalse(any(plan.near(text, other) for other in tips[:n]), text)
        self.assertTrue(all(i['link'].startswith((BASE + '/tools/', BASE + '/printables/')) for i in items if i['kind'] == 'free'))
        import free_printables
        links = {i['link'] for i in items}
        self.assertTrue(all(f"{BASE}/printables/{p['slug']}/" in links for p in free_printables.PRINTABLES))

    def test_season_words(self):
        for text, month, ok in (('Start your year-end money check', 12, True), ('Start your year-end money check', 2, False),
                                ('Name files like budget-2027-01', 1, True), ('Name files like budget-2027-01', 3, False),
                                ('Write three tasks', 6, True)):
            self.assertEqual(plan.in_season(text, dt.date(2026 if month == 12 else 2027, month, 5)), ok, text)

    def test_shared_items_only_from_our_live_site(self):
        path = self.tmp / 'share_items.json'
        path.write_text(json.dumps([
            {'title': 'Weekly planner page', 'line': 'Print one page and plan your week.', 'link': BASE + '/printables/week/'},
            {'title': 'Other place', 'line': 'A page somewhere else.', 'link': 'https://example.com/x'},
            {'title': 'Bad words', 'line': 'You will earn $50 a day.', 'link': BASE + '/x/'}, 'junk']))
        self.assertEqual([i['text'] for i in plan.free_items(self.db, (path,))],
                         ['Free: Weekly planner page. Print one page and plan your week.'])
        auto.put('site_health', {'state': 'missing'}, self.db)
        self.assertEqual(plan.free_items(self.db, (path,)), [])

    def test_album_first_then_one_a_day(self):
        self.assertIn('repati', self.on())
        self.assertEqual(len(self.albums), 1)
        self.assertEqual(len(self.albums[0][0]), 7)
        self.assertLessEqual(len(self.albums[0][1].splitlines()), 5)
        self.assertEqual(self.albums[0][1].count('Next:'), 1)
        self.assertIsNone(self.day(0))                       # the album day itself stays quiet
        for n in range(1, 10):
            self.assertIsNotNone(self.day(n), n)
            self.assertIsNone(self.day(n))                   # one a day
        self.assertEqual([len(paths) for _c, paths, _t in self.sent], [1, 1, 3] * 3)
        self.assertEqual(len({text for _c, _p, text in self.sent}), 9)
        self.assertEqual(len(self.albums), 1)

    def test_failed_album_sends_nothing_and_is_tried_again(self):
        auto.put('public_channel', NAME, self.db)
        plan.start(self.db, None, NOW, None)
        with patch('channel_plan.images', side_effect=self.images):
            self.assertIsNone(plan.run(self.db, NOW, send=self.fail, send_album=lambda *a: False, env={}))
        self.assertIsNone(self.day(1))
        self.assertEqual((len(self.albums), self.sent), (1, []))
        self.assertIsNotNone(self.day(2))

    def test_new_listing_takes_the_product_place(self):
        self.on()
        self.assertFalse(plan.product_allowed(self.db))
        self.day(1), self.day(2)
        self.assertTrue(plan.product_allowed(self.db))
        plan.log(True, self.db, NOW)                         # a new listing was announced by the other sender
        self.day(3), self.day(4)
        self.assertEqual([len(p) for _c, p, _t in self.sent], [1, 1, 1, 1])
        self.day(5)
        self.assertEqual(len(self.sent[-1][1]), 3)

    def test_guards(self):
        self.on()
        self.assertIsNone(self.day(1.8))                     # owner night
        auto.put('enabled', False, self.db)
        self.assertIsNone(self.day(1))
        auto.put('enabled', True, self.db)
        with patch('public_channel.claim', return_value='cap'):
            self.assertIsNone(self.day(1))
        with patch('channel_plan.images', side_effect=self.images):
            self.assertIsNone(plan.run(self.db, NOW + dt.timedelta(days=1), send=lambda *a: False, send_album=self.fail, env={}))
        self.assertIsNone(self.day(1))                       # unclear delivery: never again
        self.assertIsNotNone(self.day(2))
        auto.put('public_channel', '', self.db)
        self.assertIsNone(self.day(3))

    def test_product_that_is_no_longer_listed_is_not_sent(self):
        self.on()
        self.day(1), self.day(2)
        with patch('channel_plan.products', return_value=[]):
            self.day(3)
        self.assertEqual(len(self.sent[-1][1]), 1)

    def test_older_queues_rest_while_the_plan_is_on(self):
        import channel_tips
        self.on()
        with patch('channel_plan.run', return_value=5) as run:
            self.assertEqual(channel_queue.run(self.db, NOW, self.fail, env={}), [])
        run.assert_called_once()
        self.assertIsNone(channel_tips.run(self.db, NOW, self.fail, env={}))


class Words(Base):
    def say(self, text, **more):
        ctx = dict(chat_id=OWNER, db_path=self.db, now=NOW, products_dir=None,
                   send_media_group=lambda paths, caption='': self.albums.append((paths, caption)) or True,
                   send_photo=lambda path, caption='': self.albums.append(path) or True, **more)
        with patch('channel_plan.images', side_effect=self.images):
            return tg_channel.handle(text, ctx)['text']

    def test_on_skip_preview_status(self):
        auto.put('connected_public_channel', NAME, self.db)
        reply = self.say('/channel on')
        self.assertEqual(len(self.albums), 1)
        third = plan.rows(self.db)[2]['text']
        for text in (reply, self.say('/channel skip 3'), self.say('/channel skip 40'), self.say('/channel status')):
            self.assertLessEqual(len(text.splitlines()), 5, text)
            self.assertEqual(text.count('Next:'), 1, text)
        self.assertNotIn(third, self.say('/channel preview'))

    def test_page_needs_a_yes_and_the_right(self):
        calls = []
        call = lambda method, fields, photo=None: calls.append(method) or True   # noqa: E731
        self.assertIn('/channel page yes', self.say('/channel page'))
        self.assertEqual(channel_page.apply(self.db, NOW, call), [])
        found = dict(state='ready', name=NAME, id=-1, members=2, pin=True, info=False, photo=False, about='')
        channel_check._save(found, self.db)
        self.assertIn('Change Channel Info', self.say('/channel page yes', page_call=call))
        self.assertEqual(calls, [])
        channel_check._save(found | {'info': True}, self.db)
        self.assertIn('pettanu', self.say('/channel page yes', page_call=call))
        self.assertEqual(calls, ['setChatDescription', 'setChatPhoto'])
        self.say('/channel page yes', page_call=call)
        self.assertEqual(len(calls), 2)                      # never set twice
        self.assertLessEqual(len(channel_page.ABOUT), 255)   # Telegram's limit
        self.assertTrue(channel_queue.channel_tips._clean(channel_page.ABOUT) if hasattr(channel_queue, 'channel_tips') else True)


if __name__ == '__main__':
    unittest.main()
