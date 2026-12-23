"""U2-C and F-1: fifteen sample orders are built and every point is found; a client's own file moves in; mistakes are caught."""
import copy
import datetime as dt
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import order_build
import order_check
import order_read
from tests.u2_messages import MESSAGES

DAY = dt.date(2026, 12, 24)
FIFTEEN = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 16, 19]


def make(text, table=None, folder=None, change=None):
    order = order_read.read(text, DAY)
    if table:
        order_build.use_table(order, table)
    built = order_build.build(order, folder, DAY, table=table)
    if change:
        change(order, built)
    return order, built, order_check.check(order, folder, built, text, table=table)


def _not_ok(number):
    with tempfile.TemporaryDirectory() as temp:
        result = make(MESSAGES[number - 1][0], folder=temp)[2]
    return number, len(result['rows']), [r['text'] + ': ' + r['where'] for r in result['rows'] + result['extra'] if not r['ok']]


class FifteenOrders(unittest.TestCase):
    def test_every_requirement_is_found_in_the_finished_file(self):
        with ProcessPoolExecutor(3) as pool:
            for number, points, bad in pool.map(_not_ok, FIFTEEN):
                self.assertGreater(points, 4)
                self.assertEqual(bad, [], MESSAGES[number - 1][0][:60])


class ClientFile(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def csv(self, text, code='utf-8'):
        path = self.home / 'list.csv'
        path.write_bytes(text.encode(code))
        return order_build.read_table(path)

    def test_his_rows_stand_in_the_first_tab_and_are_proven(self):
        table = self.csv('Date;Customer;Amount;Status\n25/01/2027;Asha Vale;1.250,50;Paid\n03/02/2027;Noel Hart;99,90;Open\n04/02/2027;Mira Stone;10,00;Open\n')
        self.assertEqual([c['type'] for c in table['columns']], ['date', '', 'money', ''])
        order, built, result = make('Excel for my invoices with totals per month', table, self.home / 'out')
        self.assertEqual([r for r in result['rows'] + result['extra'] if not r['ok']], [])
        self.assertTrue(any(r['kind'] == 'file' and r['rows'] == 3 for r in order['reqs']))
        table['rows'].append(['01/03/2027', 'Late Guest', '5,00', 'Open'])                    # a row that did not move in
        self.assertFalse(order_check.check(order, self.home / 'out', built, '', table=table)['ok'])

    def test_american_dates_and_formula_text(self):
        table = self.csv('Date,Item,Price\n12/25/2026,=1+1,5.00\n01/02/2027,Mug,7.00\n')
        self.assertTrue(table['columns'][0]['month_first'])
        order = order_read.read('Orders sheet, Excel', DAY)
        order_build.use_table(order, table)
        built = order_build.build(order, self.home / 'out', DAY, table=table)
        import sheet_check
        book = sheet_check.Book(self.home / 'out' / built['files'][0])
        tab = order['spec']['tabs'][0]['name']
        self.assertEqual(book.cells[tab, 'A2']['value'], (dt.date(2026, 12, 25) - dt.date(1899, 12, 30)).days)
        cell = next(c for (name, _ref), c in book.cells.items() if name == tab and c['value'] == '=1+1')
        self.assertFalse(cell['formula'])                                                    # his text never becomes a formula

    def test_unclear_dates_are_asked_and_too_many_rows_are_said(self):
        table = self.csv('Date,Price\n' + '03/04/2027,5.00\n' * 1000)
        order = order_build.use_table(order_read.read('Orders sheet, Excel', DAY), table)
        self.assertIn('3rd of April', order['questions'][0])
        self.assertTrue(any(r['kind'] == 'other' and '1000 rows' in r['text'] for r in order['reqs']))

    def test_bad_files_give_a_sentence(self):
        for name, data in (('a.xlsx', b'no zip'), ('a.pdf', b'x'), ('a.csv', b''), ('b.csv', b'1,2\n3,4\n'), ('c.csv', b'x' * (2 * 1024 * 1024 + 1))):
            (self.home / name).write_bytes(data)
            self.assertTrue(order_build.read_table(self.home / name)['problem'], name)

    def test_long_list_all_rows_in(self):
        table = self.csv('Date,Item,Price\n' + ''.join(f'2027-0{1 + k % 9}-10,Item {k},{k}.50\n' for k in range(600)))
        result = make('Orders sheet for Excel', table, self.home / 'out')[2]
        self.assertEqual([r for r in result['rows'] + result['extra'] if not r['ok']], [])


class CheckFindsMistakes(unittest.TestCase):
    def test_a_missing_column_a_wrong_colour_and_a_strange_name(self):
        text = MESSAGES[1][0]
        with tempfile.TemporaryDirectory() as temp:
            order, built, result = make(text, folder=temp)
            self.assertTrue(result['ok'])
            wrong = copy.deepcopy(order)
            wrong['reqs'].append({'n': 99, 'kind': 'column', 'text': 'Lessons: column "Room"', 'tab': 'Lessons', 'column': 'Room', 'options': []})
            wrong['reqs'].append({'n': 98, 'kind': 'colour', 'text': 'red', 'colour': 'red'})
            bad = order_check.check(wrong, temp, built, text)
            self.assertEqual([r['n'] for r in bad['rows'] if not r['ok']], [99, 98])
            wrong['skipped'] = [99, 98]
            self.assertTrue(order_check.check(wrong, temp, built, text)['ok'])
            self.assertFalse(order_check.check(order, temp, built, text, others=['Settings'])['ok'])          # a name of somebody else in the files
            (Path(temp) / built['files'][-1]).unlink()
            self.assertFalse(order_check.check(order, temp, built, text)['ok'])

    def test_an_unknown_wish_keeps_the_order_open(self):
        text = 'Excel for my orders: date, customer, price. It must also play a melody when the week is over.'
        with tempfile.TemporaryDirectory() as temp:
            result = make(text, folder=temp)[2]
        self.assertFalse(result['ok'])


if __name__ == '__main__':
    unittest.main()
