"""Y2 endless list: the depth report reads a tab once (not once for every row), and a formula is read once for all workbooks."""
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

import sheet_check
from tools import depth_report


def tab(*cells):
    space = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    return ET.fromstring(f'<worksheet xmlns="{space}"><sheetData>' + ''.join(
        f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>' for ref, text in cells) + '</sheetData></worksheet>')


class SheetSpeed(unittest.TestCase):
    def test_total_rows_are_the_ones_whose_first_cell_starts_with_total(self):
        xml = tab(('A1', 'Name'), ('A2', 'Total'), ('B3', 'Total'), ('A4', 'TOTAL spent'), ('A5', 'Sub total'),
                  ('AA6', 'Total'), ('A7', 'first'), ('A7', 'Total'))
        self.assertEqual(depth_report._total_rows(xml), {2, 4})

    def test_the_tab_is_read_once(self):
        xml = mock.Mock(wraps=tab(*[(f'A{n}', 'x') for n in range(1, 200)]))
        depth_report._total_rows(xml)
        self.assertEqual(xml.iter.call_count, 1)

    def test_a_formula_is_read_once_and_a_wrong_one_stays_wrong(self):
        sheet_check.parsed.cache_clear()
        with mock.patch.object(sheet_check, 'Parser', wraps=sheet_check.Parser) as parser:
            self.assertEqual(sheet_check.parsed('=A1+2'), sheet_check.parsed('=A1+2'))
            self.assertEqual(parser.call_count, 1)
        for _again in range(2):
            with self.assertRaises(sheet_check.FormulaError):
                sheet_check.parsed('=A1+[')

    def test_comparisons_answer_as_before(self):
        small, same = {'<', '<=', '<>'}, {'=', '<=', '>='}
        for left, right, true in ((1, 2, small), (2, 2, same), ('a', 'A', same), (None, 0, same), (None, '', same), (3, 'x', small)):
            for sign in ('=', '<>', '<', '>', '<=', '>='):
                self.assertIs(bool(sheet_check.compare(left, right, sign)), sign in true, (left, sign, right))
        for value, target, answer in ((5, '>=5', True), ('x', '>1', False), ('Rent', 'r*', True), ('a', '<>b', True), (2, '=2', True)):
            self.assertIs(bool(sheet_check.criterion(value, target)), answer, (value, target))


if __name__ == '__main__':
    unittest.main()
