"""V6-I-1: the office check finds what a buyer would see, and is honest when no office program is there."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import office_check  # noqa: E402

MAIN = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
WORD = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def workbook(path, cell):
    with zipfile.ZipFile(path, 'w') as book:
        book.writestr('xl/workbook.xml', f'<workbook {MAIN}><sheets><sheet name="Plan"/></sheets></workbook>')
        book.writestr('xl/worksheets/sheet1.xml', f'<worksheet {MAIN}><sheetData><row r="1">{cell}</row></sheetData></worksheet>')


def document(path, *lines):
    with zipfile.ZipFile(path, 'w') as book:
        book.writestr('word/document.xml', f'<w:document {WORD}><w:body>' + ''.join(f'<w:p><w:r><w:t>{line}</w:t></w:r></w:p>' for line in lines) + '</w:body></w:document>')


class OfficeCheck(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.shown, self.saved = ['Plan 1'], None
        self.calls = []

        def saved(_office, path, kind, _home, _seconds):
            self.calls.append((path.name, kind))
            return self.saved or path
        for patched in (mock.patch.object(office_check, 'open_and_save', saved), mock.patch.object(office_check, 'pages', lambda _pdf: self.shown)):
            patched.start()
            self.addCleanup(patched.stop)

    def test_workbook(self):
        plan = self.home / 'plan.xlsx'
        workbook(plan, '<c r="A1"><v>3</v></c>')
        self.assertEqual(office_check.check_file('office', plan, self.home), [])
        self.assertEqual(self.calls, [('plan.xlsx', 'xlsx'), ('plan.xlsx', 'pdf')])
        self.saved = self.home / 'again.xlsx'          # the error is only there after the program calculated again
        workbook(self.saved, '<c r="B2" t="e"><v>#REF!</v></c>')
        self.shown = ['Total ####', ' \n']
        problems = ' | '.join(office_check.check_file('office', plan, self.home))
        for part in ('1 cells with an error: Plan!B2 #REF!', 'empty pages: 2', '1 numbers do not fit'):
            self.assertIn(part, problems)

    def test_document_with_a_lost_line(self):
        letter = self.home / 'letter.docx'
        document(letter, 'Dear neighbour', 'See you on Sunday')
        self.shown = ['Dear   neighbour\nSee you on\nSunday']
        self.assertEqual(office_check.check_file('office', letter, self.home), [])
        self.shown = ['Dear neighbour']
        self.assertIn('1 lines are not on the pages: See you on Sunday', office_check.check_file('office', letter, self.home)[0])

    def test_files_inside_a_zip_and_a_broken_one(self):
        product = self.home / '7-pack'
        product.mkdir()
        workbook(self.home / 'inner.xlsx', '<c r="A1"><v>3</v></c>')
        with zipfile.ZipFile(product / 'product.zip', 'w') as package:
            package.write(self.home / 'inner.xlsx', 'files/inner.xlsx')
            package.writestr('files/broken.xlsx', b'not a workbook')
        with mock.patch.object(office_check.shutil, 'which', return_value='/bin/there'):
            answer = office_check.run([product])
        self.assertEqual(answer['files']['7-pack/inner.xlsx'], [])
        self.assertIn('could not be opened', answer['files']['7-pack/broken.xlsx'][0])

    def test_says_so_when_nothing_was_checked(self):
        with mock.patch.object(office_check, 'program', return_value=None):
            answer = office_check.run()
        self.assertFalse(answer['program'])
        self.assertEqual(answer['files'], {})
        self.assertTrue(answer['not_checked'])


if __name__ == '__main__':
    unittest.main()
