import importlib
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

import money_sheets as ms
from sheet_polish import Workbook

Q = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


class SheetPolishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_input_formula_locks_validation_condition_and_print_variants(self):
        wb = Workbook('Record book')
        tab = ms.table_tab('Budget', [ms.col('Category', options=['Home', 'Other']),
                                     ms.col('Budget', ms.MONEY), ms.col('Actual', ms.MONEY),
                                     ms.col('Difference', ms.MONEY, formula=lambda r: f'=B{r}-C{r}')], 3)
        ms._write_table(wb, tab)
        for paper, size in [('A4', '9'), ('Letter', '1')]:
            wb.paper = paper
            path = Path(self.tmp.name) / (paper + '.xlsx')
            wb.save(path)
            with zipfile.ZipFile(path) as archive:
                xml = ET.fromstring(archive.read('xl/worksheets/sheet1.xml'))
                style = ET.fromstring(archive.read('xl/styles.xml'))
                book = ET.fromstring(archive.read('xl/workbook.xml'))
            cells = {c.get('r'): c for c in xml.iter(Q + 'c')}
            xfs = list(style.find(Q + 'cellXfs'))
            input_style = xfs[int(cells['B2'].get('s'))]
            formula_style = xfs[int(cells['D2'].get('s'))]
            self.assertEqual(input_style.find(Q + 'protection').get('locked'), '0')
            self.assertEqual(input_style.get('fillId'), '4')
            self.assertEqual(formula_style.find(Q + 'protection').get('locked'), '1')
            self.assertEqual(cells['D2'].findtext(Q + 'f'), 'B2-C2')
            self.assertNotIn('password', xml.find(Q + 'sheetProtection').attrib)
            self.assertEqual(xml.find(Q + 'sheetViews/' + Q + 'sheetView/' + Q + 'pane').get('state'), 'frozen')
            self.assertEqual(xml.find(Q + 'pageSetup').get('paperSize'), size)
            self.assertEqual(xml.find(Q + 'pageSetup').get('fitToWidth'), '1')
            self.assertIn('Record book', xml.findtext(Q + 'headerFooter/' + Q + 'oddHeader'))
            self.assertEqual(xml.findtext(Q + 'dataValidations/' + Q + 'dataValidation/' + Q + 'formula1'), '"Home,Other"')
            self.assertEqual(xml.findtext(Q + 'conditionalFormatting/' + Q + 'cfRule/' + Q + 'formula'), 'AND(ISNUMBER(C2),C2>B2)')
            self.assertEqual(book.findtext(Q + 'definedNames/' + Q + 'definedName'), "'Budget'!$1:$1")

    def test_all_money_builders_main_inputs_blank_examples_separate(self):
        if not ms.HAS_PILLOW:
            self.skipTest('Pillow needed for product images')
        import sheet_check
        for fmt in ('debt_payoff', 'couples_budget', 'freelance_budget', 'sinking_funds'):
            with self.subTest(fmt=fmt):
                folder = Path(self.tmp.name) / fmt
                files = importlib.import_module('builder_' + fmt).build({}, folder)
                self.assertIn(fmt + '-letter.xlsx', files)
                book = sheet_check.Book(folder / (fmt + '.xlsx'))
                self.assertIn('Example', book.sheets)
                start = [c['value'] for (s, _), c in book.cells.items() if s == 'Start Here' and isinstance(c['value'], str)]
                self.assertEqual(sum(t[:2] in ('1.', '2.', '3.') for t in start), 3)
                self.assertTrue(any('Sample' in str(c['value']) for (s, _), c in book.cells.items() if s == 'Example'))
                choices = {('Dashboard', 'B3'), ('Dashboard', 'B4')}     # the month and the year to look at, never an amount
                for (s, ref), cell in book.cells.items():
                    if s != 'Example' and (s, ref) not in choices and book.is_input(cell):
                        self.assertIsNone(cell['value'], (fmt, s, cell))
                values, errors = book.calculate()
                self.assertEqual(errors, [], (fmt, errors))
                self.assertGreaterEqual(sum(s == 'Example' and c['value'] is not None for (s, _), c in book.cells.items()), 40)


if __name__ == '__main__':
    unittest.main()
