import datetime as dt
from pathlib import Path
import tempfile
import unittest

import builder_debt_payoff as debt
import money_sheets as ms
import sheet_check


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required')
class DebtProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        debt.build({}, cls.tmp.name)
        cls.path = Path(cls.tmp.name) / 'debt_payoff.xlsx'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def seed(self, extra=0):
        return {('Debts', 'A2'): 'Sample card', ('Debts', 'B2'): 43, ('Debts', 'C2'): 0, ('Debts', 'D2'): 7,
                ('Debts', 'A3'): 'Sample loan', ('Debts', 'B3'): 19, ('Debts', 'C3'): 12, ('Debts', 'D3'): 7,
                ('Settings', 'B4'): (dt.date(2027, 1, 1) - sheet_check.EPOCH).days,
                ('Payoff Plan', 'B4'): extra}

    def test_month_one_interest_minimum_extra_and_method_order(self):
        book = sheet_check.Book(self.path)
        book.reset(self.seed(7))
        # Snowball pays the smaller loan first; avalanche pays the higher APR loan first here.
        self.assertAlmostEqual(book.cell('Snowball Projection', 'C5'), 5.19)
        self.assertAlmostEqual(book.cell('Snowball Projection', 'B5'), 36)
        self.assertAlmostEqual(book.cell('Snowball Projection', 'AQ5'), 7)
        self.assertAlmostEqual(book.cell('Snowball Projection', 'BJ5'), 7)
        self.assertEqual(book.cell('Settings', 'B3'), 'Snowball')

    def test_methods_diverge_and_extra_changes_finish_estimates(self):
        book = sheet_check.Book(self.path)
        seed = self.seed()
        seed['Debts', 'C2'], seed['Debts', 'C3'] = 24, 0
        book.reset(seed)
        no_extra = book.cell('Comparison', 'B4')
        seed['Payoff Plan', 'B4'] = 19
        book.reset(seed)
        self.assertLess(book.cell('Comparison', 'B4'), no_extra)
        # The final debt may finish in the same month; the smaller debt's finish
        # changes because avalanche directs extra to the higher-rate card first.
        self.assertNotEqual(book.cell('Comparison', 'B5'), book.cell('Comparison', 'C5'))
        self.assertEqual(book.cell('Comparison', 'B6'), '')

    def test_zero_interest_rollover_conserves_budget_and_stops_at_zero(self):
        book = sheet_check.Book(self.path)
        seed = self.seed(7)
        seed['Debts', 'C3'] = 0
        book.reset(seed)
        for row in range(5, 12):
            before = sum(book.cell('Snowball Projection', c + str(row - 1)) for c in ('B', 'C'))
            after = sum(book.cell('Snowball Projection', c + str(row)) for c in ('B', 'C'))
            self.assertAlmostEqual(before - after, min(21, before))
            self.assertGreaterEqual(after, 0)
        self.assertEqual(book.cell('Snowball Projection', 'B11'), 0)

    def test_recorded_payments_tie_order_and_no_date_promise(self):
        book = sheet_check.Book(self.path)
        seed = self.seed()
        seed['Debts', 'B3'] = 43
        seed['Payments', 'B2'], seed['Payments', 'C2'] = 'Sample card', 7
        book.reset(seed)
        self.assertEqual(book.cell('Debts', 'G2'), 36)
        self.assertEqual(book.cell('Debts', 'I2'), 1)
        self.assertEqual(book.cell('Debts', 'I3'), 2)
        self.assertEqual(book.cell('Comparison', 'A4'), 'Sample card')
        self.assertIn('Payments_1_options'.upper(), book.names)
        self.assertEqual(book.evaluate(sheet_check.Parser('Payments_1_options').parse(), 'Payments')[:2],
                         ['Sample card', 'Sample loan'])
        book.reset()
        self.assertEqual(book.cell('Comparison', 'B4'), '')
        self.assertTrue(any('Estimate only' in str(c['value']) for c in book.cells.values()))

    def test_unpayable_input_shows_limit_instead_of_a_promised_date(self):
        book = sheet_check.Book(self.path)
        book.reset({('Debts', 'A2'): 'Sample card', ('Debts', 'B2'): 43,
                    ('Debts', 'C2'): 24, ('Debts', 'D2'): 0.5,
                    ('Settings', 'B4'): (dt.date(2027, 1, 1) - sheet_check.EPOCH).days})
        self.assertEqual(book.cell('Comparison', 'B4'), 'Beyond ten-year window')
        self.assertEqual(book.cell('Comparison', 'C4'), 'Beyond ten-year window')

    def test_expression_cache_resets_and_keeps_boolean_semantics(self):
        book = sheet_check.Book(self.path)
        self.assertFalse(book.evaluate(sheet_check.Parser('ISNUMBER(TRUE)').parse(), 'Summary'))
        self.assertTrue(book.evaluate(sheet_check.Parser('ISNUMBER(1)').parse(), 'Summary'))
        self.assertTrue(book.evaluate(sheet_check.Parser('ISNUMBER(N(TRUE))').parse(), 'Summary'))
        book.reset({('Debts', 'B2'): 7})
        self.assertEqual(book.evaluate(sheet_check.Parser('N(Debts!B2)').parse(), 'Summary'), 7)
        book.reset({('Debts', 'B2'): 19})
        self.assertEqual(book.evaluate(sheet_check.Parser('N(Debts!B2)').parse(), 'Summary'), 19)


if __name__ == '__main__':
    unittest.main()
