"""V5-J-1: his most asked questions get a true, short answer from the saved data; V5-H: a card he ignores does not repeat itself for weeks."""
import unittest

import gumroad_autolist as auto
import owner_lines_check
import today_answers
import today_card as card
from tests.test_v5_today import Chat


class Answers(Chat):
    def ask(self, text):
        return today_answers.answer(text, self.db, self.now, self.home)

    def test_sixty_questions_short_and_clean_before_and_after_the_shop(self):
        questions = [q for _f, qs in today_answers.QUESTIONS for q in qs]
        self.assertGreaterEqual(len({today_answers.norm(q) for q in questions}), 60)
        for live in (False, True):
            if live:
                self.shop()
            for _f, qs in today_answers.QUESTIONS:
                text = self.ask(qs[0])
                with self.subTest(live=live, q=qs[0]):
                    self.assertLessEqual(len(text.splitlines()), 5)
                    self.assertEqual(text.count('Next:'), 1)
                    self.assertTrue(text.splitlines()[-1].startswith('Next: '))
                    self.assertEqual(owner_lines_check.problems(text), [])

    def test_answers_follow_the_data(self):
        self.assertIn('teliyadu', self.ask('ee vaaram sales enni?'))          # nobody counted: never a made-up 0
        self.assertIn('inka connect avvaledu', self.ask('channel connect ayyinda?'))
        auto.put('public_channel', '@testchannel', self.db)
        self.assertIn('✅', self.ask('Channel connect ayyindaa'))
        self.assertIn('ON lo undi', self.ask('robot nadustonda?'))
        import guardrails
        guardrails.set_paused(True, self.db)
        self.assertIn('aagi undi', self.ask('robot nadustonda?'))
        import site_health
        self.assertNotIn('✅', self.ask('website unda?'))
        auto.put(site_health.STATE_KEY, {'state': 'live'}, self.db)
        self.assertIn('✅', self.ask('website unda?'))

    def test_only_whole_questions(self):
        for text in ('pack 3 sell chey', 'sales week', 'pending enni drafts reject chey', '', 'x' * 500, '/today'):
            self.assertIsNone(self.ask(text), text)

    def test_through_the_chat(self):
        self.assertIn('Mee OK kosam', self.say('pending enni?'))


class NoNagging(Chat):
    def test_an_ignored_card_changes_and_an_opened_one_stays(self):
        self.shop()
        card.set_on(True, self.db)
        import datetime as dt
        plans = []
        for n in range(30):
            now = self.now + dt.timedelta(days=n)
            if card.run(self.db, now, send=lambda t, k: True, products_dir=self.home):
                plans.append(tuple(card.state(self.db)['plan']['keys']))
        same = longest = 1
        for a, b in zip(plans, plans[1:]):
            same = same + 1 if a == b else 1
            longest = max(longest, same)
        self.assertGreaterEqual(len(plans), 6)
        self.assertLessEqual(longest, 3)
        self.assertLessEqual(len(plans), 10)                                   # 30 silent days: at most ten cards


class SixtyDays(unittest.TestCase):
    def test_a_good_and_a_confused_owner_never_meet_a_dead_end(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
        import sixty_days
        for kind in ('good', 'mixed'):
            row = sixty_days.live(kind, 4)
            self.assertEqual((row['dead'], row['problems']), (0, []), kind)
            self.assertLessEqual(row['busiest'], 10)
            self.assertLessEqual(row['offered'], 12)


if __name__ == '__main__':
    unittest.main()
