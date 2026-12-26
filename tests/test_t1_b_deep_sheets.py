"""T1-B/C/D/F: the deep workbooks are recalculated with known rows; every expected number is added up here in Python."""
import datetime as dt
import tempfile
import unittest
import zipfile
from pathlib import Path

import deep_sheets
import money_sheets
import depth_gate
import sheet_check
import sheet_compatibility
import sheet_presets
from product_builder import _col
from tests.shared_out import part
from tools.depth_report import build_zip, proven_specs

TODAY = dt.date(2027, 3, 10)
SPECS = dict(proven_specs())


def serial(day):
    return (day - dt.date(1899, 12, 30)).days


def spec(name, *sheets, title=None):
    return {'name': name, 'short_name': 'demo', 'kind': 'sheets', 'niche': 'Budget Sheets Agent', 'instructions': [],
            'listing': {'title': title or name, 'buyer': 'people'},
            'sheets': [{'name': n, 'columns': [{'name': c, 'type': t, 'options': []} for c, t in cols], 'rows': []} for n, cols in sheets]}


class Case:
    """One built workbook; type(tab, row, column, value) and read(tab, row, column) work with names."""
    def __init__(self, made, today=TODAY):
        self.temp = tempfile.TemporaryDirectory()
        self.plan, _design = deep_sheets.design(made, today)
        _design.pop('guide')                         # the PDF guide has its own test: drawing it 20 times is slow
        self.files = money_sheets.build(_design, self.temp.name, made)
        self.path = next(Path(self.temp.name).glob('*.xlsx'))
        self.book = sheet_check.Book(self.path, today)
        self.typed = {}

    def tab(self, name):
        return next(t for t in self.plan['tabs'] if t.name == name)

    def ref(self, name, row, column):
        tab = self.tab(name)
        return name, tab.at(next(c for c in tab.columns if c.name == column), row)

    def type(self, name, row, **values):
        for column, value in values.items():
            self.typed[self.ref(name, row, column.replace('_', ' '))] = serial(value) if isinstance(value, dt.date) else value
        return self

    def run(self):
        self.book.reset(self.typed)
        self.values, self.errors = self.book.calculate()
        return self

    def read(self, name, row, column):
        return self.values[self.ref(name, row, column)]

    def fill(self):
        for tab in self.plan['tabs']:
            if tab.kind == 'log':
                for k, row in enumerate(deep_sheets.samples(self.plan, tab)):
                    for column, value in row.items():
                        self.typed[self.ref(tab.name, k + 2, column)] = serial(value) if isinstance(value, dt.date) else value
        return self


class EveryDraft:
    def test_every_proven_draft_is_deep_keeps_its_names_and_has_no_error(self):
        for name in self.KINDS:
            made = SPECS[name]
            with self.subTest(name), tempfile.TemporaryDirectory() as temp:
                target = build_zip(made, 1, temp)
                self.assertEqual(depth_gate.check(target), (True, []))
                case = Case(made)
                self.assertEqual(case.run().errors, [], 'empty workbook')
                self.assertEqual(case.fill().run().errors, [], 'filled workbook')
                self.assertEqual(sheet_compatibility.check(case.path), [])
                for sheet in made['sheets']:
                    heads = [case.book.cells[sheet['name'], _col(i) + '1']['value'] for i in range(len(sheet['columns']))]
                    self.assertEqual(heads, [c['name'] for c in sheet['columns']])
                self.assertEqual(len(case.plan['questions']), 2)
                self.assertGreaterEqual(len(case.plan['dashboard']['cards']), 4)
                self.assertGreaterEqual(len(case.plan['example'][1]), 12)
                # No amount is typed into a working tab.
                for (tab, ref), cell in case.book.cells.items():
                    if tab in {t.name for t in case.plan['tabs']} and not ref.endswith('1') and not cell['formula']:
                        self.assertIsNone(cell['value'], (tab, ref))


class DeepSheets(EveryDraft, unittest.TestCase):
    KINDS = part(SPECS, 0, 't1_b_deep_sheets')      # the other drafts: tests/test_y2_t1_b_deep_sheets_2.py to _6.py

    def test_dashboard_adds_up_the_same_as_python(self):
        case = Case(SPECS['Irregular Income Budget']).fill()
        rows = {t.name: deep_sheets.samples(case.plan, t) for t in case.plan['tabs'] if t.kind == 'log'}
        case.run()
        for month in range(1, 13):
            income = sum(r['Amount'] for r in rows['Income Log'] if r['Date'].month == month)
            bills = sum(r['Amount'] for r in rows['Bills'] if r['Due Date'].month == month)
            self.assertAlmostEqual(case.read('Monthly Summary', month + 1, 'Income'), income)
            self.assertAlmostEqual(case.read('Monthly Summary', month + 1, 'Balance'), income - bills)
            self.assertAlmostEqual(case.values['Dashboard', f'D{16 + month}'], income - bills)
        groups = {}
        for r in rows['Bills']:
            groups[r['Category']] = groups.get(r['Category'], 0) + r['Amount']
        self.assertAlmostEqual(case.values['Dashboard', 'B33'], max(groups.values()))
        self.assertAlmostEqual(groups[case.values['Dashboard', 'A33']], max(groups.values()))
        case.typed['Dashboard', 'B3'] = 'March'
        case.run()
        self.assertAlmostEqual(case.values['Dashboard', 'A6'], sum(r['Amount'] for r in rows['Income Log'] if r['Date'].month == 3))

    def test_first_row_last_row_borders_refund_and_text_in_a_money_cell(self):
        case = Case(SPECS['Irregular Income Budget'])
        for row, day, amount in ((2, dt.date(2027, 1, 1), 100), (3, dt.date(2027, 1, 31), 10), (4, dt.date(2027, 2, 1), 1000),
                                 (5, dt.date(2027, 1, 15), -30), (6, dt.date(2027, 1, 16), 'soon'), (7, dt.date(2026, 12, 31), 5000),
                                 (8, dt.date(2028, 1, 1), 7000), (301, dt.date(2027, 12, 31), 7)):
            case.type('Income Log', row, Date=day, Amount=amount)
        case.type('Income Log', 9, Date='not a date', Amount=3)
        case.run()
        self.assertEqual(case.errors, [])
        months = [case.read('Monthly Summary', r, 'Income') for r in range(2, 15)]
        self.assertEqual(months, [80, 1000] + [0] * 9 + [7, 1087])

    def test_leap_day_and_a_year_that_starts_in_july(self):
        case = Case(SPECS['Irregular Income Budget'])
        case.typed.update({('Settings', 'B3'): 2027, ('Settings', 'B4'): 'July', ('Dashboard', 'B3'): 'February'})
        case.type('Income Log', 2, Date=dt.date(2028, 2, 29), Amount=40).type('Income Log', 3, Date=dt.date(2028, 3, 1), Amount=5)
        case.type('Income Log', 4, Date=dt.date(2028, 7, 1), Amount=900).run()
        self.assertEqual(case.errors, [])
        self.assertEqual(case.read('Monthly Summary', 9, 'Income'), 40)
        self.assertEqual(case.read('Monthly Summary', 14, 'Income'), 45)
        self.assertEqual(case.values['Dashboard', 'A6'], 40)

    def test_tabs_talk_to_each_other_with_double_names_empty_rows_and_removed_rows(self):
        case = Case(SPECS['Sinking Funds Savings Tracker'])
        case.type('Funds', 2, Fund='Trip', Target_Amount=500, Saved_Amount=50).type('Funds', 5, Fund='Car', Target_Amount=100)
        case.type('Funds', 9, Fund='trip', Target_Amount=500)
        case.type('Deposits', 2, Date=TODAY, Fund='Trip', Deposit_Amount=100).type('Deposits', 40, Date=TODAY, Fund='Car', Deposit_Amount=130)
        case.type('Withdrawals', 3, Date=TODAY, Fund='Trip', Amount_Used=25).run()
        self.assertEqual(case.errors, [])
        self.assertEqual([case.read('Funds', r, 'Saved Now') for r in (2, 5, 9, 3)], [125, 130, 0, ''])
        self.assertEqual(case.read('Funds', 2, 'Still To Save'), 375)
        self.assertEqual(case.read('Funds', 5, 'Still To Save'), 0)
        for column in ('Fund', 'Target Amount', 'Saved Amount'):
            case.typed.pop(case.ref('Funds', 5, column), None)
        case.run()
        self.assertEqual(case.read('Funds', 5, 'Saved Now'), '')
        xml = (case.book.sheets['Deposits'])
        sources = [v.findtext(sheet_check.NS + 'formula1') for v in xml.iter(sheet_check.NS + 'dataValidation')]
        self.assertIn("'Funds'!$A$2:$A$301", sources)

    def test_invoices_debts_stock_and_goals(self):
        case = Case(SPECS['Invoice Follow-Up Tracker'])
        for row, status, due in ((2, 'Paid', dt.date(2027, 3, 1)), (3, 'Sent', dt.date(2027, 3, 1)), (4, 'Sent', dt.date(2027, 3, 20))):
            case.type('Invoices', row, Invoice=f'INV-{row}', Client='Maple', Amount=100, Due_Date=due, Status=status)
        case.type('Client List', 2, Client='Maple').run()
        self.assertEqual([case.read('Invoices', r, 'Overdue?') for r in (2, 3, 4, 5)], ['', 'OVERDUE', 'SOON', ''])
        self.assertEqual([case.read('Invoices', r, 'Open Amount') for r in (2, 3)], [0, 100])
        self.assertEqual(case.read('Client List', 2, 'Invoices Total'), 300)
        self.assertEqual([case.read('Monthly Totals', 4, c) for c in ('Invoiced Amount', 'Paid Amount')], [300, 100])
        case = Case(SPECS['Debt Payoff Tracker'])
        case.type('Debt List', 2, Debt='A', Balance=500).type('Debt List', 3, Debt='B', Balance=200).type('Debt List', 4, Debt='C', Balance=50)
        case.type('Payment Log', 2, Date=TODAY, Debt='A', Payment_Amount=400).type('Payment Log', 3, Date=TODAY, Debt='C', Payment_Amount=50).run()
        self.assertEqual([case.read('Payoff Order', r, 'Balance') for r in (2, 3, 4)], [100, 200, 0])
        self.assertEqual([case.read('Payoff Order', r, 'Order') for r in (2, 3, 4)], [1, 2, ''])
        case = Case(SPECS['Inventory And Order Tracker'])
        case.type('Inventory', 2, Item='Mug', In_Stock=5, Reorder_Level=4).type('Restock Log', 2, Date=TODAY, Item='Mug', Quantity=1)
        case.type('Orders', 2, Order='1', Item='Mug', Order_Date=TODAY).type('Orders', 3, Order='2', Item='Mug', Order_Date=TODAY).run()
        self.assertEqual((case.read('Inventory', 2, 'Stock Now'), case.read('Inventory', 2, 'Low Stock?')), (4, 'BUY AGAIN'))
        case = Case(SPECS['Shared Savings Goals Tracker'])
        case.type('Shared Goals', 2, Goal='Trip', Target_Amount=100, Target_Date=dt.date(2027, 3, 1))
        case.type('Monthly Contributions', 2, Month=dt.date(2027, 3, 1), Goal='Trip', Amount_Added=100).run()
        self.assertEqual([case.read('Goal Progress', 2, c) for c in ('Saved Amount', 'Left To Save', 'Status')], [100, 0, 'Reached'])
        self.assertEqual(case.read('Shared Goals', 2, 'Overdue?'), '')

    def test_subscriptions_next_renewal_yearly_cost_and_sorted_calendar(self):
        case = Case(SPECS['Subscription And Renewal Tracker'])
        for row, tool, cycle, day in ((2, 'Cloud', 'Monthly', dt.date(2027, 1, 31)), (3, 'Mail', 'Yearly', dt.date(2026, 5, 4)),
                                      (4, 'News', 'Quarterly', dt.date(2027, 1, 2)), (5, 'Talk', 'Weekly', dt.date(2027, 3, 8))):
            case.type('Subscriptions', row, Tool=tool, Cost_Amount=12, Billing_Cycle=cycle, Renewal_Date=day)
        case.run()
        self.assertEqual(case.errors, [])
        self.assertEqual([case.read('Subscriptions', r, 'Next Renewal') for r in range(2, 6)],
                         [serial(d) for d in (dt.date(2027, 3, 31), dt.date(2027, 5, 4), dt.date(2027, 4, 2), dt.date(2027, 3, 15))])
        self.assertEqual([case.read('Subscriptions', r, 'Cost Per Year') for r in range(2, 6)], [144, 12, 48, 624])
        self.assertEqual([case.read('Renewal Calendar', r, 'Tool') for r in range(2, 7)], ['Talk', 'Cloud', 'News', 'Mail', ''])
        months = [case.values['Dashboard', f'B{r}'] for r in range(17, 29)]
        self.assertEqual([round(m) for m in months], [76, 64, 64, 76, 76, 64, 76, 64, 64, 76, 64, 64])
        self.assertAlmostEqual(sum(months), 144 + 12 + 48 + 624)

    def test_unknown_topic_and_new_topics_are_deep(self):
        cases = {'general': spec('Beehive Notebook', ('Hives', [('Hive', 'text'), ('Colour', 'text'), ('Notes', 'text')]),
                                 ('Visits', [('Date', 'date'), ('Hive', 'text'), ('What I Saw', 'text')])),
                 'content': spec('Content Calendar For Creators', ('Posts', [('Title', 'text'), ('Platform', 'text'), ('Publish Date', 'date'), ('Status', 'text')])),
                 'time': spec('Time Log For Client Projects', ('Time Log', [('Date', 'date'), ('Client', 'text'), ('Task', 'text'), ('Hours', 'number'), ('Hourly Rate', 'money')])),
                 'guests': spec('Wedding Guest List', ('Guests', [('Guest', 'text'), ('Group', 'text'), ('RSVP', 'text'), ('Seats', 'number')])),
                 'challenge': spec('52-Week Savings Challenge', ('Weeks', [('Week', 'text'), ('Planned Amount', 'money'), ('Saved Amount', 'money'), ('Date', 'date')]))}
        for topic, made in cases.items():
            with self.subTest(topic):
                self.assertEqual(sheet_presets.pick(made)[0], topic)
                case = Case(made)
                self.assertEqual(case.run().errors, [])
                self.assertEqual(case.fill().run().errors, [])
                self.assertEqual(depth_gate.check(case.temp.name), (True, []))
        self.assertGreaterEqual(len(sheet_presets.PRESETS), 16)

    def test_other_modules_xml_prefixes_do_not_change_the_workbook(self):
        import xml.etree.ElementTree as ET
        ET.register_namespace('', 'http://www.sitemaps.org/schemas/sitemap/0.9')
        case = Case(SPECS['Invoice Follow-Up Tracker'])
        with zipfile.ZipFile(case.path) as archive:
            self.assertIn('<sheet name="Start Here"', archive.read('xl/workbook.xml').decode())
            self.assertFalse([n for n in archive.namelist() if b'ns0:' in archive.read(n)])

    def test_guide_has_two_paper_sizes_and_real_pictures(self):
        import truth_check
        made = SPECS['Invoice Follow-Up Tracker']
        with tempfile.TemporaryDirectory() as temp:
            files, steps = deep_sheets.build_sheets(temp, made)
            guides = [f for f in files if '-guide-' in f]
            self.assertEqual([f.rsplit('-', 1)[1] for f in guides], ['A4.pdf', 'Letter.pdf'])
            for name in guides:
                data = (Path(temp) / name).read_bytes()
                self.assertGreaterEqual(data.count(b'/Subtype /Image'), 5)
                self.assertGreaterEqual(data.count(b' Do Q'), 5)
            facts = truth_check.facts(temp)
            self.assertEqual((facts['kind'], facts['pdf_sizes'], len(facts['sheets'])), ('sheets', [], 9))
            self.assertGreaterEqual(len(steps), 3)

    def test_same_input_gives_the_same_file(self):
        one, two = Case(SPECS['Debt Payoff Tracker']), Case(SPECS['Debt Payoff Tracker'])
        self.assertEqual(one.path.read_bytes(), two.path.read_bytes())


@unittest.skipUnless(money_sheets.HAS_PILLOW, 'Pillow required')
class SmallTruths(unittest.TestCase):
    """T1-K-1: what the five January drafts showed; true for every draft."""
    def plan(self, *tabs):
        return deep_sheets.design({'title': 'Small Business Bookkeeping', 'short_name': 'books', 'sheets': [
            {'name': name, 'columns': [{'name': c} for c in columns.split(', ')]} for name, columns in tabs]})[0]

    def test_cancelled_is_closed_but_never_paid_and_words_are_not_money(self):
        book = self.plan(('Unpaid Invoices', 'Invoice, Customer, Due Date, Amount, Status'), ('Bills', 'Bill, Due Date, Amount, Paid From, Status'),
                         ('Cards', 'Card, Starting Balance, Interest Rate, Minimum Payment'))
        tabs = {t.name: t for t in book['tabs']}
        invoices = tabs['Unpaid Invoices']
        for tag in ('days', 'alert', 'open'):
            self.assertIn('="Cancelled"', invoices.made[tag].formula(2))
        roles = {c.name: c.role for t in book['tabs'] for c in t.columns}
        self.assertNotIn(roles['Paid From'], ('money', 'number'))
        self.assertEqual(roles['Interest Rate'], 'number')

    def test_month_result_and_plan_are_added_up_not_typed(self):
        book = self.plan(('Savings', 'Week Date, Savings Jar, Planned Amount, Saved Amount'), ('Monthly Result', 'Month, Planned Total, Saved Total'))
        month = next(t for t in book['tabs'] if t.name == 'Monthly Result')
        self.assertEqual(month.kind, 'month')
        self.assertTrue(all(c.formula for c in month.columns))


class BuyerFiles(unittest.TestCase):
    """T1-B-6 / T1-J: the guide is counted by its real pages, and the README names exactly the files of the ZIP."""
    def test_guide_pages_readme_words_and_quality_check(self):
        import re
        import file_facts
        import product_qa_deep
        import truth_check
        from tools import depth_report, sell_proof
        with tempfile.TemporaryDirectory() as temp:
            archive = depth_report.build_zip(sell_proof.spec_for('sheets'), 1, temp)
            with zipfile.ZipFile(archive) as source:
                names, readme = sorted(source.namelist()), source.read('README.md').decode()
                guide = next(n for n in names if n.endswith('-guide-A4.pdf'))
                source.extractall(Path(temp) / 'files')
            kids = (Path(temp) / 'files' / guide).read_bytes().count(b'/MediaBox')
            self.assertEqual(len(truth_check._pdf_pages(str(Path(temp) / 'files' / guide))), kids)
            self.assertEqual(product_qa_deep.check_folder(str(Path(temp) / 'files'))['problems'], [])
            self.assertEqual(sorted(re.findall(r'^- `([^`]+)`$', readme, re.M)), names)
            facts = file_facts.read(archive)
            self.assertEqual(file_facts.depth_words(facts), '300 ready rows in every log, a dashboard with 2 charts and a filled example')
            self.assertFalse([t for t in file_facts.honest_tags(facts, ['printable', 'budget printable']) if 'print' in t or 'planner' in t])
            listing = next(Path(temp).glob('*/listing.md'), None)
            if listing:
                self.assertNotRegex(listing.read_text(), r'\d+ KB')

    def test_articles(self):
        import product_builder as pb
        for wrong, right in (('an job tracker', 'a job tracker'), ('a invoice', 'an invoice'), ('a user guide', 'a user guide'),
                             ('an hour', 'an hour'), ('an RSVP list', 'an RSVP list'), ('a one-page plan', 'a one-page plan')):
            self.assertEqual(pb._articles(wrong), right)


if __name__ == '__main__':
    unittest.main()
