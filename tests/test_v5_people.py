"""V5 endless list: buyers' messages, the first sale day, thirty "the site shows something else" cases, five more accounts, the family card."""
import datetime as dt
import re
import unittest

import accounts_guide
import owner_lines_check
import today_buyer
import today_family
import today_other_page as other
from tests.test_v5_today import Chat

MONEY = re.compile(r'[$€£₹]\s?\d|\b\d+\s?(?:dollars|rupees|usd|inr)\b', re.I)


class Shape(unittest.TestCase):
    def good(self, text):
        self.assertLessEqual(len(text.splitlines()), 5, text)
        self.assertEqual(text.count('Next:'), 1, text)
        self.assertTrue(text.splitlines()[-1].startswith('Next: '), text)
        self.assertEqual(owner_lines_check.problems(text), [], text)
        self.assertNotRegex(text, MONEY)


class Pages(Shape):
    def test_thirty_cases_one_thing_to_do(self):
        self.assertEqual(len(other.CASES), 30)
        for words, title, _do in other.CASES:
            for w in words:
                self.assertEqual(other.find(f'page lo {w}')[1], title, w)
            self.good(other.answer(words[0]))

    def test_money_and_secrets_never_go_on(self):
        for said in ('card details adugutundi', 'virus warning'):
            self.assertIn('close', other.answer(said))
        for said in ('password marchipoya', 'aadhaar adugutundi', 'bank reject'):
            self.assertIn('ikkada', other.answer(said))
        self.assertIsNone(other.find('sales enni'))


class Buyers(Shape):
    def test_each_kind_of_message(self):
        for message, key in (('Hi, I want a refund please', 'refund'), ("Thank you but the file won't open", 'open'), ('I did not receive the email', 'missing'),
                             ('Can you make a version for my salon?', 'custom'), ('How do I edit the month?', 'use'), ('Can I resell this?', 'rights'), ('Love it, thank you!', 'thanks'),
                             ('Hello are you there today', 'other')):
            self.assertEqual(today_buyer.find('buyer: ' + message), key, message)
            text, english = today_buyer.answer('buyer: ' + message)
            self.good(text)
            self.assertEqual(bool(english), key != 'other')

    def test_no_promise_about_money_and_no_begging_for_stars(self):
        for _w, _t, english, _d in today_buyer.KINDS.values():
            self.assertNotRegex(english.lower(), r'will refund|refunded|guarantee|5 stars|five stars|free gift|discount')
            self.assertNotRegex(english, MONEY)

    def test_his_own_sentence_and_not_every_sentence(self):
        self.assertEqual(today_buyer.find('buyer refund adugutunnaru'), 'refund')
        self.assertEqual(today_buyer.find('konna vaallu custom file kavali anta'), 'custom')
        for text in ('refund rule enti', 'sale vachinda', '/refund', 'pack 3 sell chey', 'x' * 3000):
            self.assertIsNone(today_buyer.answer(text), text)

    def test_the_first_sale_day_ends(self):
        for n in range(1, len(today_buyer.FIRST_SALE) + 1):
            self.good(today_buyer.first_sale(n))
        self.assertTrue(today_buyer.first_sale(99).endswith('Next: /today'))


class Accounts(Shape):
    def test_five_more_with_sources(self):
        for key in ('facebook', 'linkedin', 'fabrica', 'kofi', 'behance'):
            guide = accounts_guide.guide(key)
            self.assertTrue(guide['sources'] and guide['steps'])
            self.assertLessEqual(max(s['minutes'] for s in guide['steps']), 5)
            for s in guide['steps']:
                self.assertEqual(owner_lines_check.problems(s['say']), [], s['say'])
        self.assertIn('check cheyaledu', accounts_guide.guide('kofi')['steps'][1]['say'])          # India pay-out: not proven, so said


class Family(Shape):
    def test_a_safe_job_for_every_day(self):
        seen = set()
        for n in range(5):
            card, how = today_family.card(dt.date(2026, 12, 28) + dt.timedelta(days=n))
            seen.add(card.split('\n')[0])
            self.good(how)
            self.assertIn('Password', card)
            self.assertIn('stars ivvakandi', card)
            self.assertNotIn('http', card)
        self.assertEqual(len(seen), 5)


class InTheChat(Chat):
    def test_buyer_message_gives_text_to_copy(self):
        self.shop()
        answer = self.say('buyer: I did not get the file, where is my download?')
        self.assertIn('Resend receipt', answer)
        self.assertIn('1/5', self.say('/today sale'))
        self.assertIn('4/5', self.say('/today sale 4'))
        self.assertIn('forward', self.say('/today family'))

    def test_words_about_a_page_only_while_a_step_is_open(self):
        import today_card as card
        import tg_today
        self.shop()
        self.assertIsNone(tg_today.handle('verification code raledu', self.ctx()))
        card.set_on(True, self.db)
        self.say('/accounts contra')
        self.assertIn('Resend', self.say('verification code raledu'))

    def test_only_two_minutes(self):
        import today_card as card
        import today_short
        from unittest import mock
        self.shop()
        for text in ('/today short', '2 nimishalu matrame', 'naaku 2 nimishale undi'):
            self.assertIn('2 nimishala pani', self.say(text))
        for text in ('2 nimishallo post chey', 'pack 2', '/today'):
            self.assertIsNone(today_short.ASKS.fullmatch(text))
        row = card.open_tasks(self.db, self.now, self.home)[0]
        long = dict(row, key='account:kdp', words='Account: Amazon', steps=[dict(row['steps'][0], minutes=8)])
        with mock.patch.object(card, 'open_tasks', return_value=[long]):
            text = self.say('/today short')
        self.assertIn('passbook', text)
        self.assertIn('tick pettaledu', text)
        self.assertNotIn('done', card.memory('account:kdp', self.db))

    def test_every_open_task_can_be_called_by_its_name(self):
        import today_card as card
        import tg_today
        self.shop()
        rows = card.open_tasks(self.db, self.now, self.home)
        self.assertGreaterEqual(len(rows), 8)
        for row in rows:
            word = row['key'].split(':')[-1]
            self.assertTrue(self.say(f'{word} pani cheddam'), word)
            self.assertEqual(card.state(self.db)['current']['key'].split(':')[-1], word)
        self.assertIsNone(tg_today.handle('zebra pani cheddam', self.ctx()))

    def test_spoken_words_press_the_buttons(self):
        import today_card as card
        self.shop()
        card.set_on(True, self.db)
        self.say('/accounts contra')
        self.assertIn('2/5', self.say('ayipoyindi andi'))
        self.assertIn('1/5', self.say('venakki vellu'))
        self.assertIn('photo', self.say('page vere ga undi'))
        self.assertTrue(self.say('repu chestanu'))
        after = card.current(self.db, self.now, self.home)[0]                  # the next small task, not the one he put off
        self.assertNotEqual((after or {}).get('key'), 'account:contra')


if __name__ == '__main__':
    unittest.main()
