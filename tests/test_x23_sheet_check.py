"""X23 truth checks use actual OOXML and independently calculated expectations."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from product_builder import Workbook, S_HEADER, S_MONEY, S_DATE
import sheet_check as sc


class SheetCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'real.xlsx'

    def build(self, formula='SUM(B2:B4)', amount=None):
        wb = Workbook()
        s = wb.add_sheet('Entries', widths=[24, 20, 16, 20])
        for i, text in enumerate(('Name', 'Amount', 'Date', 'Kind')):
            wb.put(s, 1, i, text, S_HEADER)
        for r in range(2, 5):
            wb.put(s, r, 0, 'Sample' if amount else None)
            wb.put(s, r, 1, amount, S_MONEY)
            wb.put(s, r, 2, None, S_DATE)
        s['validations'].append(('D2:D4', ['Work', 'Home']))
        s = wb.add_sheet('Summary')
        wb.put(s, 1, 0, 'Summary', S_HEADER)
        wb.put(s, 2, 0, 'Total')
        wb.put(s, 2, 1, None, S_MONEY, formula)
        wb.save(self.path)
        return wb

    def test_real_sum_three_values_changes_total_without_mutating_file(self):
        self.build("SUM('Entries'!B2:B4)")
        original = self.path.read_bytes()
        result = sc.check_workbook(self.path)
        self.assertTrue(result['verified'], result)
        self.assertEqual(result['score'], 100)
        self.assertTrue(any(p['changed'] and p['values'] == [7, 19, 43] for p in result['probes']))
        self.assertEqual(self.path.read_bytes(), original)
        book = sc.Book(self.path)
        book.reset({('Entries', 'B2'): 7, ('Entries', 'B3'): 19, ('Entries', 'B4'): 43})
        self.assertEqual(book.cell('Summary', 'B2'), 69)

    def test_broken_formula_cannot_pass(self):
        for formula in ('1/0', "'Missing'!B2", 'UNKNOWN(1)', 'SUM(#REF!)'):
            with self.subTest(formula=formula):
                self.build(formula)
                result = sc.check_workbook(self.path)
                self.assertFalse(result['verified'])
                self.assertLess(result['score'], 100)
                self.assertTrue(result['problems'])

    def test_constant_formula_does_not_pass_mutation(self):
        self.build('11', 11)
        result = sc.check_workbook(self.path)
        self.assertFalse(result['verified'])
        self.assertTrue(any('did not change' in p for p in result['problems']), result)

    def test_lazy_iferror_does_not_hide_unsupported_syntax(self):
        self.build('IFERROR(UNKNOWN(1),0)')
        self.assertFalse(sc.check_workbook(self.path)['verified'])
        self.build('IF(FALSE,1/0,IFERROR(1/0,7))')
        self.assertEqual(sc.Book(self.path).cell('Summary', 'B2'), 7)

    def test_invalid_dropdown_text_dates_and_typed_total(self):
        wb = self.build('1')
        wb.put(wb.sheets[0], 2, 2, '2027-01-08', S_DATE)
        wb.put(wb.sheets[0], 2, 3, 'Wrong')
        wb.put(wb.sheets[1], 2, 1, 11, S_MONEY)
        wb.save(self.path)
        result = sc.check_workbook(self.path)
        joined = ' '.join(result['problems'])
        self.assertIn('date is text', joined)
        self.assertIn('outside dropdown', joined)
        self.assertIn('hard-coded total', joined)

    def test_rank_array_math_and_criteria(self):
        self.build('SUMPRODUCT(ISNUMBER(Entries!B2:B4)*(Entries!B2:B4>0)*(Entries!B2:B4<20))', 11)
        book = sc.Book(self.path)
        book.reset({('Entries', 'B2'): 7, ('Entries', 'B3'): 19, ('Entries', 'B4'): 43})
        self.assertEqual(book.cell('Summary', 'B2'), 2)
        for formula, answer in [('SUMIFS(Entries!B2:B4,Entries!B2:B4,">10")', 62),
                                ('COUNTIFS(Entries!B2:B4,">10",Entries!B2:B4,"<20")', 1),
                                ('ROUND(-1.25,1)', -1.3), ('NPER(0,-7,21)', 3)]:
            self.assertEqual(book.evaluate(sc.Parser(formula).parse(), 'Summary'), answer)

    def test_date_boundaries_and_external_reference(self):
        self.build('DATE(2027,1,31)')
        book = sc.Book(self.path, dt.date(2027, 2, 1))
        for formula, answer in [('MONTH(EDATE(DATE(2027,1,31),1))', 2),
                                ('DAY(EDATE(DATE(2027,1,31),1))', 28),
                                ('TODAY()-DATE(2027,1,31)', 1)]:
            self.assertEqual(book.evaluate(sc.Parser(formula).parse(), 'Summary'), answer)
        with self.assertRaises(sc.Unsupported):
            sc.Parser('[external.xlsx]Sheet1!A1').parse()

    def test_only_ready_live_and_top_three_pack_problems(self):
        self.build('1/0')
        result = sc.audit_packs([{'id': i, 'status': status, 'folder': self.tmp.name}
                                 for i, status in enumerate(('ready', 'live', 'listed', 'draft'))])
        self.assertEqual(len(result), 3)
        self.assertTrue(all(len(r['problems']) <= 3 for r in result))
        self.assertTrue(all(r['score'] < 100 for r in result))

    def test_malformed_archive_fails_closed(self):
        self.path.write_bytes(b'bad')
        self.assertEqual(sc.check_workbook(self.path)['score'], 0)

    def test_real_four_money_builders_recalculate_and_probe(self):
        import importlib
        try:
            import PIL
        except ImportError:
            self.skipTest('Pillow needed for real product images')
        for fmt in ('debt_payoff', 'couples_budget', 'freelance_budget', 'sinking_funds'):
            with self.subTest(fmt=fmt):
                folder = Path(self.tmp.name) / fmt
                importlib.import_module('builder_' + fmt).build({}, folder)
                # Import risks are separate from actual calculation correctness.
                result = sc.check_workbook(folder / (fmt + '.xlsx'))
                self.assertEqual(result['score'], 100, result)
                self.assertTrue(any(p['changed'] for p in result['probes']))

    def test_real_discovery_checks_each_pack_then_removes_temp_copy(self):
        self.build('SUM(Entries!B2:B4)')
        seen = []
        def find(aid, ctx, tmp):
            self.assertTrue(all(not p.exists() for p in seen))
            seen.append(Path(tmp))
            return Path(self.tmp.name)
        with mock.patch('design_check.pack_ids', return_value=([1, 2], {2})), mock.patch('tg_pictures.find_product', side_effect=find):
            results = sc.check_all(products_dir=self.tmp.name)
        self.assertEqual([r['status'] for r in results], ['ready', 'live'])
        self.assertTrue(all(r['score'] == 100 for r in results))
        self.assertTrue(all(not p.exists() for p in seen))


if __name__ == '__main__':
    unittest.main()
