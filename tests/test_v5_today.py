"""V5: the one card of the day, its tasks, buttons, learning and the accounts guide. Fake shop, fake chat, no clock, no network."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import accounts_guide
import golive
import gumroad_autolist as auto
import guardrails
import message_diet
import owner_lines_check
import owner_setup
import tg_setup
import tg_today
import today_card as card
import today_tasks as tasks

CHAT = '4242'
MORNING = dt.datetime(2026, 12, 28, 4, tzinfo=dt.timezone.utc)          # Monday 09:30 in India


class Chat(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = temp.name
        self.db = str(Path(temp.name) / 'robot.db')
        guardrails.connect(self.db).close()
        self.enterContext(mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=CHAT))
        self.now, self.sent, self.media = MORNING, [], []

    def ctx(self, **more):
        return dict({'chat_id': CHAT, 'db_path': self.db, 'now': self.now, 'products_dir': self.home,
                     'send_text': lambda text, keyboard=None, **_k: self.sent.append((str(text), keyboard)) or True,
                     'send_photo': lambda path, caption='': self.media.append(path) or True, 'send_document': lambda path, caption='': self.media.append(path) or True,
                     'send_media_group': lambda paths, caption='': self.media.extend(paths) or True}, **more)

    def shop(self):
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-12-20','listed','p1','https://gumroad.com/l/p1','sheets','Pack')")

    def only(self, *names):
        """Just these parts of the list (the others have their own tests)."""
        parts = tuple(p for p in tasks.PARTS if p.__name__ in names)
        self.enterContext(mock.patch.object(tasks, 'PARTS', parts))

    def fake(self, *rows):
        self.enterContext(mock.patch.object(tasks, 'collect', side_effect=lambda *a, **k: [dict(r) for r in rows]))

    def say(self, text, **more):
        self.sent.clear()
        found = tg_today.handle(text, self.ctx(**more))
        if found and found.get('text'):
            self.sent.append((found['text'], found.get('keyboard')))
        for words, _k in self.sent[-1:]:
            self.assertLessEqual(len(words.splitlines()), 5, words)
            self.assertEqual(sum(x.startswith('Next:') for x in words.splitlines()), 1, words)
            self.assertTrue(words.splitlines()[-1].startswith('Next:'), words)
        return self.sent[-1][0] if self.sent else ''

    def buttons(self):
        return [b for row in self.sent[-1][1] or [] for b in row] if isinstance(self.sent[-1][1], list) else []

    def morning(self):
        out = []
        kind = card.run(self.db, self.now, send=lambda text, keyboard: out.append((text, keyboard)) or True, products_dir=self.home)
        return kind, out


def simple(key, value=3, minutes=2, steps=1, **more):
    return tasks.task(key, 'Pani ' + key, value, [tasks.step(f'{key} step {i + 1} cheyandi.', minutes=minutes) for i in range(steps)], **more)


class Card(Chat):
    def test_off_until_the_owner_says_yes_and_asked_only_once(self):
        self.assertEqual(self.morning(), ('', []))                        # no shop yet: nobody is asked
        self.shop()
        kind, out = self.morning()
        self.assertEqual(kind, 'ask')
        self.assertEqual(out[0][1], [[card.YES], [card.NO]])
        self.assertFalse(card.is_on(self.db))
        self.now += dt.timedelta(days=1)
        self.assertEqual(self.morning(), ('', []))

    def test_one_message_three_tasks_ten_minutes(self):
        self.shop()
        card.set_on(True, self.db)
        self.fake(simple('aa', 5, 4), simple('bb', 4, 5), simple('cc', 3, 3), simple('dd', 2, 1), simple('ee', 1, 1))
        kind, out = self.morning()
        self.assertEqual(kind, 'card')
        text, keyboard = out[0]
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertEqual([k for k in ('aa', 'bb', 'cc', 'dd') if 'Pani ' + k in text], ['aa', 'bb', 'dd'])     # cc would make 12 minutes
        self.assertIn('10 nimishalu', text)
        self.assertEqual(keyboard[0], [card.START])
        self.assertEqual(self.morning(), ('', []))                        # never twice a day

    def test_it_takes_the_place_of_the_old_morning_card(self):
        self.shop()
        card.set_on(True, self.db)
        self.fake(simple('aa'))
        old, mine = [], []
        with mock.patch.object(card, '_sender', return_value=lambda text, keyboard=None: mine.append(text) or True):
            message_diet.scheduled(lambda text: old.append(text) or True, self.db, self.now)
            message_diet.scheduled(lambda text: old.append(text) or True, self.db, self.now + dt.timedelta(hours=1))
        self.assertEqual((len(mine), len(old)), (1, 0))
        message_diet.scheduled(lambda text: old.append(text) or True, self.db, self.now + dt.timedelta(hours=11))
        self.assertEqual(len(old), 1)                                     # the evening card still comes
        self.assertLessEqual(len(old[0].splitlines()), 5)

    def test_steps_one_after_the_other_and_the_place_is_kept(self):
        self.fake(simple('long', 5, 4, 5), simple('aa', 1))
        self.assertIn('step 1/5', self.say('/today'))
        self.assertIn('step 2/5', self.say('✅ Ayyindi (1/5)'))
        text = self.say('✅ Ayyindi (2/5)')                               # 8 minutes are used: step 3 waits for tomorrow
        self.assertIn('Repu step 3 nunchi', text)
        self.now += dt.timedelta(days=1)
        self.assertIn('step 3/5', self.say('ivala emi cheyali?'))

    def test_an_old_button_ticks_nothing(self):
        self.fake(simple('long', 5, 1, 4))
        self.say('/today')
        self.say('✅ Ayyindi (1/4)')
        self.assertIn('step 2/4', self.say('✅ Ayyindi (1/4)'))
        self.assertIn('step 1/4', self.say(card.BACK))

    def test_put_off_three_times_means_every_two_weeks(self):
        self.fake(simple('aa', 5), simple('bb', 1))
        for wait in (1, 2, 14):
            self.say('/today')
            self.say(card.LATER)
            rest = card.memory('aa', self.db)['rest']
            self.assertEqual((dt.date.fromisoformat(rest) - card._date(self.now)).days, wait)
            self.now += dt.timedelta(days=wait)
            card.save(self.db, current={})

    def test_never_is_kept_and_can_be_taken_back(self):
        self.fake(simple('aa', 5))
        self.say('/today')
        self.say(card.NEVER)
        self.now += dt.timedelta(days=90)
        self.assertNotIn('Pani aa', self.say('/today'))
        self.assertIn('Pani aa', self.say('/today list'))
        self.assertIn('🔁 Pani aa', self.buttons())
        self.say('🔁 Pani aa')
        self.assertIn('Pani aa', self.say('/today'))

    def test_a_task_he_likes_comes_sooner(self):
        row = simple('aa', 3, every=2)
        self.fake(row)
        gaps = []
        for _round in range(5):
            self.say('/today')
            self.say('✅ Ayyindi')
            gaps.append((dt.date.fromisoformat(card.memory('aa', self.db)['rest']) - card._date(self.now)).days)
            self.now += dt.timedelta(days=gaps[-1])
        self.assertEqual(gaps, [2, 2, 1, 1, 1])

    def test_no_answer_means_fewer_cards(self):
        self.shop()
        card.set_on(True, self.db)
        self.fake(simple('aa', every=1))
        days = []
        for day in range(28):
            if self.morning()[0]:
                days.append(day)
            self.now += dt.timedelta(days=1)
        self.assertEqual(days, [0, 1, 2, 5, 8, 11, 14, 21])
        self.say('/today')
        self.assertEqual(card.gap(self.db), 1)

    def test_only_the_owner_and_only_his_words(self):
        self.assertIsNone(tg_today.handle('/today', self.ctx(chat_id='1')))
        for text in ('hello', 'drafts', 'next', 'pending drafts entha', 'vaddu', '✅ 91', '❌ 91', 'em cheyali ippudu?', 'inka drafts unnaya'):
            self.assertIsNone(tg_today.handle(text, self.ctx()), text)

    def test_a_different_page_is_never_a_dead_end(self):
        row = simple('aa', 5)
        row['steps'][0].update(link='https://example.com', taps=('Settings', 'Claim'))
        self.fake(row, simple('bb', 1))
        self.say('/today')
        self.assertEqual(len(self.media), 1)                              # the drawing of the taps
        self.assertIn('Claim', self.say(card.HELP))
        text = self.say('', message={'photo': [{'file_id': 'f1'}]})
        self.assertIn('Photo vachindi', text)
        self.assertIn('Pani bb', text)

    def test_the_buttons_reach_the_plugin_and_never_reject_a_draft(self):
        import owner_talk
        import telegram_inbox as inbox
        labels = [card.START, card.DONE, card.DONE + ' (2/5)', card.BACK, card.ALL, card.LATER, card.NEVER, card.HELP, card.MORE, card.YES, card.NO, '📋 Naa panulu', '🔁 Pinterest',
                  '👍 Avunu', '👎 Ila unchu', '14 rojulu', 'Refund ledu', '✅ Pettanu', 'Ee site oddu', '1 matrame pampanu', '✅ 2 pampanu', 'ivala emi cheyali?', 'pani cheppu', 'tarvata?']
        for label in labels:
            self.assertIsNone(owner_talk.action_hint(label), label)
            self.assertIsNone(inbox.parse_command(label)[0], label)


    def test_the_old_posts_list_and_a_bare_link(self):
        self.assertTrue(tg_today.handle('/today posts', self.ctx())['text'])
        self.assertFalse(tg_today.waits_for_link('https://example.com', self.db))
        self.assertIsNone(tg_today.handle('https://example.com', self.ctx()))
        row = simple('aa')
        row['steps'][0]['paste'] = '/order link {}'
        self.fake(row)
        self.say('/today')
        self.assertTrue(tg_today.waits_for_link('https://example.com', self.db))
        self.assertFalse(tg_today.waits_for_link('look https://example.com', self.db))


class Tasks(Chat):
    def test_every_part_is_well_made_and_no_part_breaks(self):
        self.shop()
        problems = []
        rows = tasks.collect(self.db, self.now, self.home, problems)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(rows), 10)
        bad = []
        for key in accounts_guide.ORDER:                                  # also the accounts that are not open yet
            rows.append(tasks.task('x:' + key, key, 1, accounts_guide.guide(key)['steps']))
        for row in rows:
            for n, _step in enumerate(row['steps']):
                text = card.step_text(row, n)
                self.assertLessEqual(len(text.splitlines()), 5, text)
                self.assertEqual(sum('Next:' in x for x in text.splitlines()), 1, text)
                bad += owner_lines_check.problems(text.split('\n', 1)[1])                  # the first line is the name of the task
        self.assertEqual(bad, [], "\n".join(bad))

    def test_a_task_whose_parts_are_missing_is_not_offered(self):
        self.shop()
        keys = {r['key'] for r in card.open_tasks(self.db, self.now, self.home)}
        self.assertNotIn('pinterest', keys)                               # website is not live
        self.assertNotIn('partners', keys)                                # no link of ours is online
        self.assertNotIn('book:1', keys)                                  # no Amazon account yet
        self.assertNotIn('thanks_code', keys)                             # the thank-you words are off
        self.assertIn('setup:site', keys)

    def test_one_tap_runs_the_real_command(self):
        import refund_choice
        self.shop()
        self.only('refund')
        self.say('/today')
        self.assertIn('14 rojulu', self.buttons())
        self.say('14 rojulu')
        self.assertEqual(refund_choice.state(self.db)['want'], '14')
        self.assertEqual(card.open_tasks(self.db, self.now, self.home), [])

    def test_golive_yes_from_the_card(self):
        self.shop()
        self.only('golive')
        self.say('/today')
        self.assertIn(golive.BUTTON, self.buttons())
        self.say(golive.BUTTON)
        self.assertTrue(golive.saved(self.db)['answered'])

    def test_setup_and_card_show_the_same_truth(self):
        self.shop()
        for key in ('bio', 'bing', 'channel', None):
            open_setup = {r['key'] for r in owner_setup.steps(self.db) if r['key'] in tasks.SETUP and not r['done'] and r.get('ready', True)}
            mine = {r['key'][6:] for r in tasks.collect(self.db, self.now, self.home) if r['key'].startswith('setup:') and not r['done']}
            self.assertEqual(mine, open_setup)
            if key == 'bio':
                tg_setup.handle('setup done bio', self.ctx())             # done there -> closed here
            elif key == 'channel':
                auto.put('connected_public_channel', 'testchannel', self.db)

    def test_done_on_the_card_closes_setup(self):
        self.shop()
        self.enterContext(mock.patch.dict(tasks.SETUP, {'bio': ('Store lo mana gurinchi rayadam', 6, 2)}))
        self.only('setup')
        self.assertIn('mana gurinchi', self.say('/today'))
        self.assertIn(owner_setup.BIO, [t for t, _k in self.sent])        # the text to copy stands alone
        self.say('✅ Ayyindi')
        self.assertTrue(next(r for r in owner_setup.steps(self.db) if r['key'] == 'bio')['done'])

    def test_todo_rows_and_their_buttons(self):
        import owner_todo
        self.shop()
        row = owner_todo._item('designs', 1, 70, 'Pack #1: kotha cover', 'manchi photos', '/pics approve 1', 'ok', '/pics reject 1', 'no')
        self.enterContext(mock.patch.object(owner_todo, 'items', return_value=[row]))
        self.only('todo')
        found = tasks.collect(self.db, self.now, self.home)[0]
        self.assertEqual([c for _l, c in found['steps'][0]['choices']], ['/pics approve 1', '/pics reject 1'])

    def test_other_chats_can_add_tasks(self):
        import sys
        import types
        module = types.ModuleType('india_desk')
        module.__spec__ = mock.Mock()
        module.owner_tasks = lambda db, now: [dict(key='india:one', words='India page chudadam', minutes=2, ready=True, first='Page teravandi.', done=False),
                                              dict(key='india:two', words='Inka ready kaadu', minutes=2, ready=False, first='x'), dict(words='no key')]
        with mock.patch.dict(sys.modules, india_desk=module), mock.patch.object(tasks, 'PARTS', ()):
            self.assertEqual([r['key'] for r in tasks.collect(self.db, self.now)][:1], ['india:one'])


class Accounts(Chat):
    def test_one_account_at_a_time_best_first(self):
        found = [r['key'] for r in accounts_guide.tasks(self.db, self.now) if not r['done']]
        self.assertEqual(found, ['account:kdp'])
        accounts_guide.mark('kdp', self.db, self.now)
        self.assertEqual([r['key'] for r in accounts_guide.tasks(self.db, self.now) if not r['done']], ['account:contra'])
        card.remember('account:contra', self.db, never=True)
        self.assertEqual([r['key'] for r in accounts_guide.tasks(self.db, self.now) if not r['done']], ['account:youtube'])

    def test_every_guide_has_steps_links_and_a_source(self):
        for key in accounts_guide.ORDER:
            row = accounts_guide.guide(key)
            self.assertTrue(2 <= len(row['steps']) <= 8 and row['sources'], key)     # a small account has few steps
            self.assertTrue(any(s['link'].startswith('https://') for s in row['steps']))
            for s in row['steps']:
                self.assertLessEqual(s['minutes'], 10)
                self.assertLessEqual(len(s['say'].splitlines()), 3)
                if accounts_guide._SECRET.search(s['say']):
                    self.assertIn('matrame', s['say'])                    # said at that step: on the site only

    def test_the_whole_amazon_guide_step_by_step_over_days(self):
        self.only('accounts')
        for _day in range(6):
            text = self.say('/today')
            while 'step' in text.splitlines()[0]:
                button = next(b for b in self.buttons() if b.startswith(card.DONE))
                text = self.say(button)
                if 'Repu' in text or 'KDP' not in text:
                    break
            if accounts_guide.finished('kdp', self.db):
                break
            self.now += dt.timedelta(days=1)
        self.assertTrue(accounts_guide.finished('kdp', self.db))

    def test_link_ends_contra_and_starts_made_for_you(self):
        accounts_guide.mark('kdp', self.db, self.now)
        self.only('accounts')
        row = accounts_guide.tasks(self.db, self.now)[-1]
        card.remember('account:contra', self.db, step=len(row['steps']) - 1, words=row['words'])
        self.assertIn('/link', self.say('/today'))
        self.say('/link https://contra.com/someone')
        self.assertTrue(accounts_guide.finished('contra', self.db))


if __name__ == '__main__':
    unittest.main()
