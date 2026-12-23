"""U4-B: thirty days, thirty videos: every rule of the plan, and every video can really be built."""
import datetime as dt
import unittest

import mockups
import social_plan as plan


class Plan(unittest.TestCase):
    def test_thirty_days_without_a_problem(self):
        self.assertEqual(len(plan.PLAN), 30)
        self.assertEqual(plan.problems(), [])
        self.assertEqual((plan.entry(1)['day'], plan.entry(30)['day']), (dt.date(2026, 12, 26), dt.date(2027, 1, 24)))
        self.assertEqual({r['topic'] for r in plan.PLAN}, {'calendar', 'budget', 'debt', 'resume', 'habits', 'study', 'shop'})
        self.assertEqual({r['kind'] for r in plan.PLAN}, {'page', 'before', 'tips', 'sheet'})

    def test_the_check_really_finds_problems(self):
        rows = [plan.entry(1), dict(plan.entry(1), n=2), dict(plan.entry(3), caption='Earn money fast, guaranteed.', tags=['#x'], link='printables/none')]
        words = ' '.join(w for _n, w in plan.problems(rows))
        for part in ('same topic', 'hook used twice', 'text:', 'hashtags', 'no such page'):
            self.assertIn(part, words)

    def test_every_sheet_day_has_a_stand_in_and_links_carry_the_source(self):
        for row in plan.PLAN:
            self.assertEqual(row['kind'] == 'sheet', row['other'] is not None)
        self.assertEqual(plan.site_link('printables/habit-grid', 3, 'https://example.org/shop/'),
                         'https://example.org/shop/printables/habit-grid/?utm_source=video&utm_medium=social&utm_campaign=day03')

    @unittest.skipUnless(mockups.available(), 'Pillow and Poppler required')
    def test_every_video_can_be_made(self):
        for n in range(1, 31):
            row = plan.entry(n)
            clip = plan.clip(row['other'] or row)
            self.assertTrue(12 <= clip.seconds <= 22, n)
            clip.frame(clip.seconds / 2)


if __name__ == '__main__':
    unittest.main()
