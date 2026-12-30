import datetime as dt
import os
import tempfile
import unittest

import draft_writer
import niche_topics
import season


class YearTest(unittest.TestCase):
    def test_from_august_the_next_year_is_asked_for(self):
        for day, year in ((dt.date(2026, 12, 28), 2027), (dt.date(2027, 7, 31), 2027), (dt.date(2027, 11, 1), 2028), (dt.date(2028, 1, 3), 2028)):
            named = {y for idea in season.ideas_for('niche_planners_2027', day) for y in __import__('re').findall(r'20\d\d', idea)}
            self.assertLessEqual(named, {str(year)}, day)
        self.assertIn('2028', ' '.join(season.ideas_for('niche_budget_sheets', dt.date(2027, 12, 20))))

    def test_next_years_planner_is_a_new_idea(self):
        old, new = 'new-year 2027 goal and monthly planner for adults', 'new-year 2028 goal and monthly planner for adults'
        self.assertFalse(niche_topics.similar(old, new))
        self.assertTrue(niche_topics.similar(old, old + ' restarting'))

    def test_no_spare_recipe_of_a_year_that_is_nearly_over(self):
        with tempfile.TemporaryDirectory() as tmp:
            for day, fine in ((dt.datetime(2027, 1, 10, tzinfo=dt.timezone.utc), True), (dt.datetime(2027, 10, 10, tzinfo=dt.timezone.utc), False)):
                seen, db = [], os.path.join(tmp, f'{day.month}.db')
                import guardrails
                for _ in range(8):
                    topic, text, _why = draft_writer.spare_draft(db, tmp, day)
                    guardrails.request_approval('public_draft', f'Draft: {topic[:60]} (v1, rules)', text, db_path=db)
                    seen.append(text.splitlines()[0])
                self.assertEqual(any('2027' in t for t in seen), fine, seen)


if __name__ == '__main__':
    unittest.main()
