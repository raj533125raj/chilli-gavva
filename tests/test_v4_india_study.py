"""V4-D-1: four exam planners with at least 40 different pages, real dates of 2027, and drafts that lead to them. No clock, no network."""
import calendar
import json
import tempfile
import unittest

import draft_writer
import india_study as study
import product_builder


class ExamPlanners(unittest.TestCase):
    def test_at_least_forty_different_pages_each(self):
        for key in study.PLANNERS:
            found = study.pages(key)
            undated = [p for p in found if not p[0].startswith('Calendar')]
            self.assertGreaterEqual(len({json.dumps(p[2], default=str) for p in undated}), 40, key)
            self.assertEqual(len({p[1] for p in found}), len(found), key)

    def test_every_day_of_2027_stands_in_a_week_and_holidays_are_marked(self):
        weeks = [p for p in study.pages('entrance2027') if p[1].startswith('Week ') and p[0].startswith('Calendar')]
        labels = [label for p in weeks for label in p[2][3]]
        for month in range(1, 13):
            for day in range(1, calendar.monthrange(2027, month)[1] + 1):
                date = study.dt.date(2027, month, day)
                self.assertIn(f'{date:%A} {date.day} {date:%b}', labels)
        printed = [name for p in weeks for names in p[2][2].values() for name in names]
        self.assertEqual(sum('Republic Day' in name for name in printed), 1)
        self.assertEqual(sum('Christmas' in name for name in printed), 1)

    def test_no_exam_or_board_is_named_and_nothing_is_promised(self):
        text = json.dumps([study.pages(key) for key in study.PLANNERS] + [study.START], default=str)
        self.assertNotRegex(text, r'\b(?:UPSC|SSC|JEE|NEET|EAMCET|EAPCET|GATE|TSPSC|APPSC|IBPS|CUET|CAT|RRB)\b')
        self.assertNotRegex(text.lower(), r'guarantee|crack the|rank 1|sure success')

    def test_drafts_lead_to_the_planners(self):
        specs = {s['india_study']: s for s in draft_writer.PROVEN if s.get('india_study')}
        self.assertEqual(set(specs), set(study.PLANNERS))
        for key, spec in specs.items():
            self.assertLessEqual(max(map(len, spec['tags'])), 19)
            made, why = product_builder.fallback_spec(study.TOPICS[key][0], draft_writer.compose(spec, spec['angles'][0]))
            self.assertEqual(study.key_of(made or {}), key, why)
        self.assertIsNone(study.key_of({'name': 'Week', 'pages': [{'title': 'Error book'}, {'title': 'Chapter list'}]}))

    def test_the_files_are_drawn(self):
        with tempfile.TemporaryDirectory() as temp:
            spec = {'name': '2027 Entrance Exam Study Planner', 'short_name': 'exam', 'pages': [{'title': t} for t in study.PLANNERS['entrance2027']['names']]}
            files, steps = study.build(temp, spec)
            self.assertEqual(files, ['exam-A4.pdf', 'exam-Letter.pdf', 'exam-ink-saving-A4.pdf', 'exam-ink-saving-Letter.pdf'])
            self.assertIn('Contents'.lower(), ' '.join(steps).lower())


if __name__ == '__main__':
    unittest.main()
