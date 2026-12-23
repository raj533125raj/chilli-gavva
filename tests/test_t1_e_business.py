"""T1-E: the small-business workbook with known orders, and every money workbook against the depth gate."""
import datetime as dt
import importlib
import tempfile
import unittest
from pathlib import Path

import builder_biz_sheets as biz
import depth_gate
import money_sheets as ms
import sheet_check
from tools import depth_report, sell_proof

TODAY = dt.date(2027, 5, 6)
EPOCH = dt.date(1899, 12, 30)


def day(year, month, number):
    return (dt.date(year, month, number) - EPOCH).days


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required')
class SmallBusiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        _plan, made = biz.design({}, TODAY)
        made.update(files_only=True, guide=None, shots=None)
        ms.build(made, cls.temp.name)
        cls.book = sheet_check.Book(Path(cls.temp.name) / 'biz_sheets.xlsx', TODAY)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_rows(self, orders=(), items=(), people=(), expenses=()):
        cells = {}
        for tab, rows in (('Orders', orders), ('Inventory', items), ('Customers', people), ('Expenses', expenses)):
            for r, row in enumerate(rows, 2):
                for c, value in enumerate(row):
                    if value is not None:
                        cells[tab, 'ABCDEFGHI'[c] + str(r)] = value
        self.book.reset(cells)
        values, errors = self.book.calculate()
        self.assertEqual(errors, [])
        return values

    def test_status_stock_customers_and_monthly_profit(self):
        orders = [(day(2027, 1, 31), 'Asha', 'Mug', 3, 'Done', 60, 20), (day(2027, 2, 1), 'Asha', 'Mug', 4, 'Sent', 80, 30),
                  (day(2027, 2, 28), 'Noel', 'Mug', 9, 'Cancelled', 500, 100), (day(2027, 2, 14), 'Asha', 'Print', 1, 'New', 10, 2),
                  (day(2027, 3, 1), 'Asha', 'Mug', None, 'Done', -80, None), (day(2026, 12, 31), 'Noel', 'Print', 2, 'Done', 40, 9)]
        items = [('Mug', 10, 5, 1, 8), ('Print', 3, 0, 0, None), ('Mug', 99, 0, 0, 100)]
        people = [('Asha',), ('Noel',), ('Mira',)]
        got = self.run_rows(orders, items, people, [(day(2027, 2, 2), 'Packaging', 'Boxes', 7)])
        self.assertEqual([got['Orders', f'H{r}'] for r in range(2, 6)], [40, 50, 0, 8])
        self.assertEqual((got['Inventory', 'F2'], got['Inventory', 'G2']), (7, 'BUY AGAIN'))   # 10 + 5 - 1 - 3 - 4
        self.assertEqual((got['Inventory', 'F3'], got['Inventory', 'G3']), (0, ''))
        self.assertEqual(got['Inventory', 'F4'], 0)                                             # the double name counts once
        self.assertEqual([got['Customers', f'F{r}'] for r in (2, 3, 4)], [4, 1, 0])
        self.assertEqual([got['Customers', f'G{r}'] for r in (2, 3, 4)], [70, 40, 0])
        self.assertEqual([got['Customers', f'H{r}'] for r in (2, 3, 4)], [day(2027, 3, 1), day(2026, 12, 31), ''])
        months = {r - 1: tuple(got['Monthly Summary', f'{c}{r}'] for c in 'BCDE') for r in range(2, 14)}
        self.assertEqual(months[1], (1, 60, 20, 40))
        self.assertEqual(months[2], (2, 90, 39, 51))
        self.assertEqual(months[3], (1, -80, 0, -80))                                           # the refund
        self.assertEqual(months[12], (0, 0, 0, 0))                                              # last year stays out
        self.assertEqual(got['Monthly Summary', 'E14'], 11)

    def test_leap_day_and_new_year_follow_the_year_on_settings(self):
        orders = [(day(2028, 2, 29), 'Asha', 'Mug', 1, 'Done', 30, 10), (day(2028, 1, 1), 'Asha', 'Mug', 1, 'Done', 5, 1)]
        for year, months in ((2027, {}), (2028, {2: 5, 3: 30})):
            cells = {('Orders', 'ABCDEFG'[c] + str(r)): v for r, row in enumerate(orders, 2) for c, v in enumerate(row)}
            self.book.reset(cells | {('Settings', 'B3'): year})
            self.assertEqual({r: self.book.cell('Monthly Summary', f'C{r}') for r in range(2, 14)}, {r: months.get(r, 0) for r in range(2, 14)})

    def test_empty_first_row_last_row_and_text_in_a_money_cell(self):
        empty = self.run_rows()
        self.assertEqual(empty['Monthly Summary', 'E14'], 0)
        self.assertEqual(empty['Orders', 'H301'], '')
        orders = [(None,)] * 299 + [(day(2027, 12, 31), 'Asha', 'Mug', 1, 'Done', 25, 5)]
        orders[0] = (day(2027, 12, 1), 'Asha', 'Mug', 'two', 'Done', 'twenty', 5)
        got = self.run_rows(orders, [('Mug', 5)], [('Asha',)])
        self.assertEqual(tuple(got['Monthly Summary', f'{c}13'] for c in 'BCDE'), (2, 25, 10, 15))
        self.assertEqual((got['Inventory', 'F2'], got['Customers', 'H2']), (4, day(2027, 12, 31)))


@unittest.skipUnless(ms.HAS_PILLOW, 'Pillow required')
class EveryMoneyWorkbookIsDeep(unittest.TestCase):
    def test_depth_gate_example_and_dashboard(self):
        for kind in sorted(depth_gate.SHEET_KINDS - {'sheets'}):
            with self.subTest(kind), tempfile.TemporaryDirectory() as temp:
                row = depth_report.measure(depth_report.build_zip(sell_proof.spec_for(kind), 1, temp))
                self.assertEqual(depth_gate.reasons(row), [])
                self.assertGreaterEqual(row['dashboard_charts'], 2)
                self.assertGreaterEqual(row['example_rows'], 8)
                self.assertEqual(row['errors'], 0)

    def test_year_cell_moves_every_monthly_table(self):
        module = importlib.import_module('builder_sinking_funds')
        with tempfile.TemporaryDirectory() as temp:
            ms.build(dict(module.design({}), files_only=True), temp)
            book = sheet_check.Book(Path(temp) / 'sinking_funds.xlsx', TODAY)
            row = next(ref for (tab, ref), cell in book.cells.items() if tab == 'Summary' and cell['value'] == 'February')
            seed = {('Deposits', 'A2'): day(2028, 2, 29), ('Deposits', 'C2'): 12}
            for year, expected in ((2027, 0), (2028, 12)):
                book.reset(dict(seed, **{}) | {('Dashboard', 'B4'): year})
                self.assertEqual(book.cell('Summary', 'B' + row[1:]), expected)


if __name__ == '__main__':
    unittest.main()
