"""Twelve real-like packs: dashboard totals, month selection, and real chart links."""
import importlib
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

import money_sheets as ms
from sheet_check import Book, EPOCH
import datetime as dt

Q = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required for real packs')
class DashboardTests(unittest.TestCase):
    def test_twelve_real_packs_month_selection_and_live_chart_references(self):
        for fmt, source, column in [('debt_payoff', 'Payments', 'C'),
                                     ('couples_budget', 'Income', 'D'),
                                     ('freelance_budget', 'Income Log', 'D'),
                                     ('sinking_funds', 'Deposits', 'C')]:
            for variant in ('monthly records', 'annual review', 'fresh start'):
                with self.subTest(format=fmt, variant=variant), tempfile.TemporaryDirectory() as tmp:
                    module = importlib.import_module('builder_' + fmt)
                    files = module.build({'title': module.DEFAULT_TITLE + ' - ' + variant}, tmp)
                    book = Book(Path(tmp) / (fmt + '.xlsx'))
                    self.assertIn('Dashboard', book.sheets)
                    seed = {('Dashboard', 'B3'): 'January', ('Dashboard', 'B4'): 2027,
                            (source, 'A2'): (dt.date(2027, 1, 8) - EPOCH).days,
                            (source, column + '2'): 7,
                            (source, 'A3'): (dt.date(2027, 2, 8) - EPOCH).days,
                            (source, column + '3'): 19,
                            (source, 'A4'): (dt.date(2026, 1, 8) - EPOCH).days,
                            (source, column + '4'): 43}
                    selected_ref = next(ref for (sheet, ref), cell in book.cells.items()
                                        if sheet == 'Dashboard' and cell['formula'] and 'MATCH(' in cell['formula'])
                    book.reset(seed)
                    self.assertEqual(book.cell('Dashboard', 'B7'), 69)
                    self.assertEqual(book.cell('Dashboard', selected_ref), 7)
                    seed['Dashboard', 'B3'] = 'February'
                    book.reset(seed)
                    self.assertEqual(book.cell('Dashboard', selected_ref), 19)
                    seed[source, column + '3'] = 43
                    book.reset(seed)
                    self.assertEqual(book.cell('Dashboard', selected_ref), 43)
                    book.reset()                     # an empty workbook opens with a clean zero, never an error
                    self.assertIn(book.cell('Dashboard', selected_ref), (None, '', 0))
                    for name in (fmt + '.xlsx', fmt + '-letter.xlsx'):
                        self.assertIn(name, files)
                        with zipfile.ZipFile(Path(tmp) / name) as archive:
                            chart = ET.fromstring(archive.read('xl/charts/chart1.xml'))
                            formulas = [n.text for n in chart.iter(Q + 'f')]
                            self.assertEqual(len(formulas), 2)
                            self.assertIn('xl/charts/chart2.xml', archive.namelist())
                            self.assertTrue(all(f.startswith('Dashboard!') for f in formulas))
                            for f in formulas:
                                owner, cells = f.split('!')
                                from sheet_check import addresses
                                self.assertEqual(len(addresses(cells.replace('$', ''))), 12)
                            self.assertIn('xl/drawings/drawing1.xml', archive.namelist())
                            relationships = archive.read('xl/drawings/_rels/drawing1.xml.rels').decode()
                            self.assertIn('../charts/chart1.xml', relationships)


if __name__ == '__main__':
    unittest.main()
