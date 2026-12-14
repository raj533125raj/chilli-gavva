import datetime as dt
from pathlib import Path
import tempfile
import unittest

import builder_freelance_set_aside as freelancer
import money_sheets as ms
import sheet_check


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required')
class FreelanceSetAsideTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        freelancer.build({}, self.tmp.name)
        self.book = sheet_check.Book(Path(self.tmp.name) / 'freelance_set_aside.xlsx')

    def test_all_quarter_boundaries_year_filter_and_no_default_rate(self):
        self.assertIsNone(self.book.cell('Settings', 'B3'))
        dates = [(2027, 1, 1), (2027, 3, 31), (2027, 4, 1), (2027, 6, 30),
                 (2027, 7, 1), (2027, 9, 30), (2027, 10, 1), (2027, 12, 31), (2026, 12, 31)]
        seed = {('Settings', 'B4'): 2027}
        for row, parts in enumerate(dates, 2):
            seed['Income', 'A' + str(row)] = (dt.date(*parts) - sheet_check.EPOCH).days
            seed['Income', 'D' + str(row)] = 7
        self.book.reset(seed)
        for row in range(4, 8):
            self.assertEqual(self.book.cell('Quarter Summary', 'B' + str(row)), 14)
            self.assertEqual(self.book.cell('Quarter Summary', 'E' + str(row)), '')
        self.assertEqual(self.book.cell('Quarter Summary', 'B8'), 56)
        for row, quarter in enumerate(('Q1', 'Q1', 'Q2', 'Q2', 'Q3', 'Q3', 'Q4', 'Q4', 'Q4'), 2):
            self.assertEqual(self.book.cell('Income', 'E' + str(row)), quarter)

    def test_buyer_percentage_negative_net_and_export_summary(self):
        day = (dt.date(2027, 1, 8) - sheet_check.EPOCH).days
        seed = {('Settings', 'B4'): 2027, ('Settings', 'B3'): 20,
                ('Income', 'A2'): day, ('Income', 'D2'): 43,
                ('Expenses', 'A2'): day, ('Expenses', 'D2'): 7}
        self.book.reset(seed)
        self.assertAlmostEqual(self.book.cell('Quarter Summary', 'E4'), 7.2)
        seed['Expenses', 'D2'] = 50
        self.book.reset(seed)
        self.assertEqual(self.book.cell('Quarter Summary', 'E4'), 0)
        seed['Settings', 'B3'] = 0
        self.book.reset(seed)
        self.assertEqual(self.book.cell('Quarter Summary', 'E4'), 0)
        self.assertEqual(self.book.calculate()[1], [])
        self.assertIn('CSV', (Path(self.tmp.name) / 'README.txt').read_text())

    def test_normal_factory_route_and_full_pack_gate(self):
        import product_builder as pb
        import product_qa_deep
        title = '[Freelancer Trackers Agent] ' + freelancer.DEFAULT_TITLE
        payload = 'FORMAT: sheets\nTITLE: ' + freelancer.DEFAULT_TITLE
        self.assertEqual(pb.draft_format(title, payload), freelancer.FORMAT)
        spec, why = pb.fallback_spec(pb.niche_for_draft(title, payload), payload)
        self.assertIsNone(why)
        self.assertEqual(spec['kind'], freelancer.FORMAT)
        result = product_qa_deep.check_folder(self.tmp.name)
        self.assertEqual(result['verdict'], 'ready', result)


if __name__ == '__main__':
    unittest.main()
