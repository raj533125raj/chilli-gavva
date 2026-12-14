import datetime as dt
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

import builder_job_application as jobs
import money_sheets as ms
import sheet_check


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required')
class JobApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        jobs.build({}, self.tmp.name)
        self.path = Path(self.tmp.name) / 'job_application.xlsx'
        self.today = dt.date(2027, 1, 11)
        self.book = sheet_check.Book(self.path, self.today)

    def test_default_follow_up_due_today_future_override_and_closed_status(self):
        applied = (dt.date(2027, 1, 4) - sheet_check.EPOCH).days
        seed = {('Applications', 'A2'): applied, ('Applications', 'B2'): 'Sample Co', ('Applications', 'E2'): 'Applied'}
        self.book.reset(seed)
        self.assertEqual(self.book.cell('Applications', 'J2'), applied + 7)
        self.assertEqual(self.book.cell('Applications', 'H2'), 'Due')
        seed['Applications', 'G2'] = applied + 8
        self.book.reset(seed)
        self.assertEqual(self.book.cell('Applications', 'H2'), '')
        seed['Applications', 'G2'] = applied + 1
        seed['Applications', 'E2'] = 'Interview'
        self.book.reset(seed)
        self.assertEqual(self.book.cell('Applications', 'H2'), '')
        self.assertEqual(self.book.cell('Summary', 'B5'), 1)

    def test_weekly_chart_counts_monday_and_sunday_without_next_week(self):
        seed = {('Settings', 'B3'): (self.today - sheet_check.EPOCH).days}
        for row, date in enumerate((self.today, self.today + dt.timedelta(days=6), self.today + dt.timedelta(days=7)), 2):
            seed['Applications', 'A' + str(row)] = (date - sheet_check.EPOCH).days
        self.book.reset(seed)
        weekly = [ref for (sheet, ref), cell in self.book.cells.items() if sheet == 'Summary' and cell['formula'] and cell['formula'].startswith('COUNTIFS(')]
        self.assertEqual(len(weekly), 12)
        self.assertEqual(self.book.cell('Summary', weekly[-1]), 2)
        self.assertEqual(self.book.cell('Summary', 'B10'), 3)
        self.assertEqual(self.book.calculate()[1], [])

    def test_dropdown_red_due_rule_normal_approval_and_full_pack_quality(self):
        import product_builder as pb
        import product_qa_deep
        Q = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        xml = self.book.sheets['Applications']
        self.assertTrue(any(n.text == '$H2="Due"' for n in xml.iter(Q + 'formula')))
        self.assertIn('Lists', self.book.sheets)
        title = 'Stand-alone Job Application Tracker'
        niche = pb.niche_for_draft(title, 'FORMAT: job_application')
        spec, why = pb.fallback_spec(niche, 'TITLE: ' + title + '\nFORMAT: job_application')
        self.assertIsNone(why)
        self.assertEqual(spec['kind'], jobs.FORMAT)
        with zipfile.ZipFile(self.path) as archive:
            self.assertIn('xl/charts/chart1.xml', archive.namelist())
        result = product_qa_deep.check_folder(self.tmp.name)
        self.assertEqual(result['verdict'], 'ready', result)


if __name__ == '__main__':
    unittest.main()
