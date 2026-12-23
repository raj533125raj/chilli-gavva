"""T1-A: the depth measure and the depth gate, on small hand-made workbooks (no pictures, no network)."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import depth_gate
from product_builder import Workbook as Simple, S_HEADER
from sheet_polish import Workbook
from tools import depth_report


def deep_book(path, rows=300, tabs=6, chart=True, menus=3, bad=False):
    wb = Workbook('Test')
    start = wb.add_sheet('Start Here')
    Workbook.put(start, 1, 0, 'Read me')
    log = wb.add_sheet('Orders')
    for c, name in enumerate(('Date', 'Item', 'Amount', 'Double')):
        Workbook.put(log, 1, c, name, S_HEADER)
    for r in range(2, rows + 2):
        for c in range(3):
            Workbook.input(log, r, c)
        Workbook.put(log, r, 3, None, 0, '=1/0' if bad and r == 2 else f'=N(C{r})*2')
    for c in range(menus):
        log['validations'].append((f'{"ABC"[c]}2:{"ABC"[c]}{rows + 1}', ['One', 'Two']))
    example = wb.add_sheet('Example')
    for r in range(1, 13):
        for c in range(4):
            Workbook.put(example, r, c, f'word {r}')
    board = wb.add_sheet('Dashboard')
    Workbook.put(board, 1, 0, 'Dashboard')
    Workbook.put(board, 2, 1, None, 0, '=SUM(Orders!D2:D301)')
    if chart:
        board['chart'] = {'title': 'Orders', 'categories': 'Dashboard!$A$2:$A$3', 'values': 'Dashboard!$B$2:$B$3'}
    for n in range(tabs - 4):
        Workbook.put(wb.add_sheet(f'Settings {n}' if n else 'Settings'), 1, 0, 'Year')
    wb.save(str(path))


class Depth(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        (self.folder / 'build-format.json').write_text(json.dumps({'format': 'sheets'}))

    def test_a_deep_workbook_passes_and_the_numbers_are_true(self):
        deep_book(self.folder / 'orders.xlsx')
        row = depth_report.measure(self.folder)
        self.assertEqual((row['tab_count'], row['log_rows'], row['formulas'], row['errors'], row['charts'], row['dropdowns']),
                         (6, {'Orders': 300}, 301, 0, 1, 3))
        self.assertEqual(depth_gate.check(self.folder), (True, []))

    def test_every_missing_thing_has_its_own_simple_reason(self):
        for change, word in (({'rows': 40}, '40 ready rows'), ({'tabs': 5}, '5 tabs'), ({'chart': False}, 'chart'),
                             ({'menus': 1}, 'drop-down'), ({'bad': True}, 'error')):
            with self.subTest(change):
                deep_book(self.folder / 'orders.xlsx', **change)
                ok, why = depth_gate.check(self.folder)
                self.assertFalse(ok)
                self.assertIn(word, ' '.join(why))
                self.assertTrue(depth_gate.line(self.folder).startswith('Depth: '))

    def test_the_old_simple_builder_is_held(self):
        wb = Simple()
        sheet = wb.add_sheet('Log')
        for c, name in enumerate(('Date', 'Amount')):
            Simple.put(sheet, 1, c, name, S_HEADER)
        for r in (2, 3, 4):
            Simple.put(sheet, r, 0, f'Example {r}')
        wb.save(str(self.folder / 'log.xlsx'))
        ok, why = depth_gate.check(self.folder)
        self.assertFalse(ok)
        self.assertGreaterEqual(len(why), 5)

    def test_a_ready_upload_pack_is_read_from_its_zip(self):
        deep_book(self.folder / 'orders.xlsx')
        pack = self.folder / 'pack'
        pack.mkdir()
        with zipfile.ZipFile(pack / 'product.zip', 'w') as archive:
            archive.write(self.folder / 'orders.xlsx', 'orders.xlsx')
        self.assertEqual(depth_gate.check(pack), (True, []))

    def test_other_products_are_not_measured(self):
        for kind in ('planner', 'resume', 'wall_art'):
            (self.folder / 'build-format.json').write_text(json.dumps({'format': kind}))
            self.assertEqual(depth_gate.check(self.folder), (True, []))

    def test_a_broken_file_is_held_not_a_crash(self):
        (self.folder / 'orders.xlsx').write_bytes(b'not a zip')
        ok, why = depth_gate.check(self.folder)
        self.assertFalse(ok)
        self.assertIn('cannot be measured', why[0])


if __name__ == '__main__':
    unittest.main()
