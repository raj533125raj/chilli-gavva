"""T1-F-1: every formula of every money workbook, recalculated with awkward records. No error value is allowed anywhere."""
import datetime as dt
import importlib
import tempfile
import unittest
from pathlib import Path

import depth_gate
import money_sheets as ms
import sheet_check
import sheet_compatibility

TODAY = dt.date(2027, 5, 6)
LAST = 301                                             # the 300th record
KINDS = sorted(depth_gate.SHEET_KINDS - {'sheets'})    # the topic workbooks have their own file: test_t1_b_deep_sheets


def day(*parts):
    return (dt.date(*parts) - dt.date(1899, 12, 30)).days


def design(kind):
    module = importlib.import_module('builder_' + kind)
    made = module.design({}, TODAY)[1] if kind == 'biz_sheets' else module.design({})
    return dict(made, files_only=True, guide=None, shots=None)


def record(tab, row, date, amount, name='Alpha'):
    """One typed row for a log tab, in its input cells only."""
    out = {}
    for i, column in enumerate(tab['columns']):
        if column.get('formula'):
            continue
        kind = column.get('kind')
        value = date if kind == ms.DATE else amount if kind == ms.MONEY else 1 if kind in (ms.NUMBER, ms.WHOLE, ms.PCT) else \
            column['options'][0] if column.get('options') else name
        out[tab['name'], ms._col(i) + str(row)] = value
    return out


class Workbook:
    def __init__(self, kind):
        self.temp = tempfile.TemporaryDirectory()
        made = design(kind)
        self.tables = [t for t in made['tabs'] if t['type'] == 'table' and any(not c.get('formula') for c in t['columns'])]
        ms.build(made, self.temp.name)
        self.path = next(Path(self.temp.name).glob('*.xlsx'))
        self.book = sheet_check.Book(self.path, TODAY)

    def run(self, rows, year=2027):
        cells = {('Dashboard', 'B4'): year}
        for tab in self.tables:
            for number, (row, date, amount) in enumerate(rows):
                if row <= len(self.rows(tab)) + 1:
                    cells.update(record(tab, row, date, amount, 'Alpha' if number % 2 == 0 else 'Beta'))
        self.book.reset({k: v for k, v in cells.items() if k in self.book.cells or k[0] != 'Dashboard'})
        return self.book.calculate()

    def rows(self, tab):
        return range(tab['rows'])


CASES = {
    'empty file': [],
    'first row': [(2, day(2027, 1, 1), 10)],
    'record 300': [(LAST, day(2027, 12, 31), 10)],
    'month borders': [(2, day(2027, 1, 31), 10), (3, day(2027, 2, 1), 20), (4, day(2027, 2, 28), 5), (5, day(2027, 3, 1), 7)],
    'new year': [(2, day(2027, 12, 31), 10), (3, day(2028, 1, 1), 20), (4, day(2026, 12, 31), 9)],
    'leap day': [(2, day(2028, 2, 29), 10), (3, day(2028, 3, 1), 4)],
    'refund': [(2, day(2027, 4, 2), 50), (3, day(2027, 4, 9), -20), (4, day(2027, 4, 10), 0)],
    'text in money and date cells': [(2, day(2027, 4, 2), 50), (3, day(2027, 4, 9), 'about 20'), (4, 'last week', 5)],
}


class Proof:
    KINDS = ()

    def test_no_error_in_any_case_and_only_shared_functions(self):
        for kind in self.KINDS:
            workbook = Workbook(kind)
            with self.subTest(kind, check='functions'):
                self.assertEqual(sheet_compatibility.check(workbook.path), [])
            for name, rows in CASES.items():
                with self.subTest(kind, case=name):
                    _values, errors = workbook.run(rows, 2028 if name == 'leap day' else 2027)
                    self.assertEqual(errors, [])
            if kind in ('biz_sheets', 'job_application'):          # their months follow Settings / the twelve last weeks
                workbook.temp.cleanup()
                continue
            with self.subTest(kind, check='the leap day counts in February 2028 and nowhere else'):
                february = {}
                for year in (2027, 2028):
                    values, _errors = workbook.run(CASES['leap day'][:1], year)
                    february[year] = [values.get(('Dashboard', f'{c}{r}')) for r in range(11, 23) for c in 'BCD']
                number = lambda v: isinstance(v, (int, float)) and v
                self.assertFalse(any(map(number, february[2027])), february[2027])
                self.assertTrue(any(map(number, february[2028])), february[2028])
                self.assertFalse(any(number(v) for i, v in enumerate(february[2028]) if i // 3 != 1), february[2028])
            workbook.temp.cleanup()


class DraftProof:
    """The same awkward records in every proven spreadsheet draft."""
    PART = 0

    def test_no_error_in_any_case(self):
        import deep_sheets
        from tests.test_t1_b_deep_sheets import Case
        from tools.depth_report import proven_specs
        for name, made in proven_specs()[self.PART::3]:
            case = Case(made, TODAY)
            logs = [t for t in case.plan['tabs'] if t.kind == 'log']
            words = {t.name: deep_sheets.samples(case.plan, t, 6) for t in logs}
            for label, rows in CASES.items():
                case.typed = {('Settings', 'B3'): 2028 if label == 'leap day' else 2027}
                for tab in logs:
                    for number, (row, date, amount) in enumerate(rows):
                        for column in tab.columns:
                            if column.formula:
                                continue
                            value = date if column.kind == ms.DATE else amount if column.role in ('money', 'number') else \
                                words[tab.name][number % len(words[tab.name])].get(column.name)
                            case.typed[tab.name, tab.at(column, row)] = value
                with self.subTest(name, case=label):
                    self.assertEqual(case.run().errors, [])
            case.temp.cleanup()


for number in range(3):
    globals()[f'Drafts{number + 1}'] = type(f'Drafts{number + 1}', (DraftProof, unittest.TestCase), {'PART': number, '__module__': __name__})


def payoff(debts, extra, method):
    """The same plan in plain Python: every minimum first, then all spare money to the first debt in the order."""
    left = [start for _rate, start, _low in debts]
    order = sorted(range(len(debts)), key=lambda i: (debts[i][1] if method == 'Snowball' else -debts[i][0], i))
    budget = sum(low for _rate, _start, low in debts) + extra
    out = []
    for _month in range(120):
        need = [value * (1 + debts[i][0] / 1200) for i, value in enumerate(left)]
        pay = [min(need[i], debts[i][2]) for i in range(len(debts))]
        spare = max(0, budget - sum(pay))
        for i in order:
            more = min(need[i] - pay[i], spare)
            pay[i], spare = pay[i] + more, spare - more
        left = [max(0, need[i] - pay[i]) for i in range(len(debts))]
        out.append(left)
    return out


class DebtPlan(unittest.TestCase):
    def test_both_orders_equal_a_plain_python_plan_for_ten_years(self):
        workbook = Workbook('debt_payoff')
        self.addCleanup(workbook.temp.cleanup)
        cells = {('Settings', 'B4'): day(2027, 1, 1), ('Payoff Plan', 'B4'): 75}
        debts = [(19.9, 2400, 60), (0, 900, 45), (6.5, 7000, 140), (19.9, 1200, 35), (24, 900, 30)]
        for r, (rate, start, low) in enumerate(debts, 2):
            cells.update({('Debts', f'A{r}'): f'Debt {r}', ('Debts', f'B{r}'): start, ('Debts', f'C{r}'): rate or None, ('Debts', f'D{r}'): low})
        workbook.book.reset({k: v for k, v in cells.items() if v is not None})
        self.assertEqual([workbook.book.cell('Debts', f'I{r}') for r in range(2, 7)], [4, 1, 5, 3, 2])     # smallest balance, ties by row
        self.assertEqual([workbook.book.cell('Debts', f'J{r}') for r in range(2, 7)], [2, 5, 4, 3, 1])     # highest rate, empty rate last
        for method in ('Snowball', 'Avalanche'):
            for month, expected in enumerate(payoff(debts, 75, method), 1):
                for i, value in enumerate(expected):
                    self.assertAlmostEqual(workbook.book.cell(f'{method} Projection', f'{"BCDEF"[i]}{month + 4}'), value, 2, (method, month, i))

    def test_n_of_a_range_is_only_its_first_cell(self):
        workbook = Workbook('debt_payoff')
        self.addCleanup(workbook.temp.cleanup)
        book = workbook.book
        book.reset({('Debts', 'B2'): 5, ('Debts', 'B3'): 7})
        book.cells['Debts', 'Z1'] = dict(book.cells['Debts', 'E2'], formula='SUM(N(B2:B3))', value=None)
        self.assertEqual(book.cell('Debts', 'Z1'), 5)


for number in range(3):                                # three classes, so a slow computer can run them apart
    globals()[f'Proof{number + 1}'] = type(f'Proof{number + 1}', (Proof, unittest.TestCase), {'KINDS': KINDS[number::3], '__module__': __name__})
del number


if __name__ == '__main__':
    unittest.main()
