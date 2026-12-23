"""T2-A: the depth numbers come from the files, and a thin pack is named in simple words."""
import tempfile
import unittest
import zipfile
from pathlib import Path

import doc_depth
import product_builder


class Depth(unittest.TestCase):
    def test_a_thin_resume_pack_is_named(self):
        with tempfile.TemporaryDirectory() as temp:
            product_builder.build_docx(str(Path(temp) / 'x-resume.docx'),
                                       [('Title', '[Your Name]'), ('Heading1', 'Summary'), ('Heading1', 'Experience'),
                                        ('Heading1', 'Skills'), ('Heading1', 'Education')])
            numbers = doc_depth.measure(temp)
            self.assertEqual((numbers['resume_layouts'], numbers['resume_examples'], numbers['words']), (1, 0, 6))
            found = doc_depth.problems(temp)
        self.assertIn('needs 6 complete cover letters, has 0', found)
        self.assertEqual(len(found), 4)

    def test_dates_and_numbers_do_not_make_a_new_page(self):
        def page(*texts):
            return {'items': [('F1', 10, 50, 700, text) for text in texts]}
        first = page('January 2027', 'Top 3', 'Page 3 of 9')
        self.assertEqual(doc_depth.page_key(first), doc_depth.page_key(page('February 2027', 'Top 3', 'Page 4 of 9')))
        self.assertNotEqual(doc_depth.page_key(first), doc_depth.page_key(page('January 2027', 'Review')))

    def test_tables_are_linked_by_their_names(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'x-workspace-import.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('Projects.csv', 'Name,Status\nGarden,Open\n')
                archive.writestr('Tasks.csv', 'Task,Project\nDig,Garden\n')
                archive.writestr('Notes.csv', 'Note,Text\nA,b\n')
                archive.writestr('Home.md', '# Home')
            numbers = doc_depth.measure(temp)
        self.assertEqual((numbers['tables'], numbers['linked_tables'], numbers['rows_per_table']), (3, 2, 1))

    def test_letters_need_a_body_without_brackets(self):
        body = ' '.join(['word'] * 95)
        self.assertEqual(doc_depth._letters([('Normal', 'Dear Ms Reed,'), ('Normal', body), ('Normal', 'Sincerely,')]), 1)
        self.assertEqual(doc_depth._letters([('Normal', 'Dear [Name],'), ('Normal', body), ('Normal', 'Sincerely,')]), 0)
        self.assertEqual(doc_depth._letters([('Normal', 'Dear Ms Reed,'), ('Normal', 'Short.'), ('Normal', 'Sincerely,')]), 0)


if __name__ == '__main__':
    unittest.main()
