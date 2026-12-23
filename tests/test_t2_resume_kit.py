"""T2-C: the resume kit is complete, true and readable by a tracking system."""
import io
import re
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

import deep_docs
import doc_depth
import pdf_print_check
import product_qa_deep
import resume_help
import resume_letters
import resume_profiles
import resume_words
import resume_words_special
import truth_check

SPEC = {'kind': 'resume', 'name': 'Everyday Resume Kit', 'short_name': 'everyday-resume-kit', 'listing': {'title': 'Resume Kit'},
        'resume': [{'heading': 'Certifications', 'bullets': ['[Certificate, year]']}]}


class Kit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.files, cls.steps = deep_docs.build_resume(str(cls.folder), dict(SPEC))
        with zipfile.ZipFile(cls.folder / 'everyday-resume-kit-layouts.zip') as archive:
            cls.docs = {name: archive.read(name) for name in archive.namelist()}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def text(self, name):
        return doc_depth.docx_paragraphs(self.docs[name])

    def test_deep_enough_and_every_file_exists(self):
        self.assertEqual(doc_depth.problems(self.folder, 'resume'), [])
        self.assertEqual(sorted(self.files), sorted(p.name for p in self.folder.iterdir()))
        self.assertEqual(product_qa_deep.check_folder(str(self.folder))['problems'], [])

    def test_examples_are_complete_and_marked(self):
        for name in self.docs:
            if name.endswith('-example.docx') or name.endswith('letters-examples.docx'):
                with self.subTest(name):
                    self.assertFalse([t for _s, t in self.text(name) if '[' in t])
                    with zipfile.ZipFile(io.BytesIO(self.docs[name])) as archive:
                        self.assertIn('EXAMPLE', archive.read('word/header1.xml').decode())

    def test_blank_versions_have_a_hint_in_every_bracket(self):
        blanks = [n for n in self.docs if n.endswith('-blank.docx') and 'letters' not in n]
        self.assertEqual(len(blanks), 8)          # four layouts in two paper sizes
        for name in blanks:
            hints = re.findall(r'\[([^\]]*)\]', ' '.join(t for _s, t in self.text(name)))
            self.assertGreater(len(hints), 20)
            self.assertTrue(all(len(hint) >= 4 for hint in hints), hints)

    def test_one_column_without_tables_for_tracking_systems(self):
        for name in self.docs:
            if name.endswith(('-blank.docx', '-example.docx')):
                with zipfile.ZipFile(io.BytesIO(self.docs[name])) as archive:
                    body = archive.read('word/document.xml').decode()
                for sign in ('<w:tbl>', '<w:cols', 'w:drawing', 'txbx'):
                    self.assertNotIn(sign, body)

    def test_a_section_of_the_approved_draft_is_never_lost(self):
        self.assertIn(('Heading1', 'Certifications'), self.text('A4/resume-classic-blank.docx'))

    def test_guide_passes_the_print_contract(self):
        for size in ('A4', 'Letter'):
            path = self.folder / f'everyday-resume-kit-guide-{size}.pdf'
            self.assertEqual(pdf_print_check.check(path), [])
            links = truth_check.pdf_link_facts(path.read_bytes())
            self.assertEqual((links['bad'], links['external']), (0, 0))
            self.assertGreaterEqual(links['min_links'], 1)

    def test_tracker_is_the_deep_one_with_the_promised_tab(self):
        facts = truth_check.facts(str(self.folder))
        self.assertIn('Job Applications', facts['sheets'])
        self.assertGreater(facts['formulas'], 300)
        with zipfile.ZipFile(self.folder / 'everyday-resume-kit-job-tracker.xlsx') as book:
            sheets = ' '.join(book.read(n).decode() for n in book.namelist() if n.startswith('xl/worksheets/sheet'))
        self.assertNotRegex(sheets, r"(?<!Job )Applications'?!")

    def test_both_paper_sizes_and_clean_words(self):
        for place, size in (('A4/', 'w:w="11906" w:h="16838"'), ('US-Letter/', 'w:w="12240" w:h="15840"')):
            names = [name for name in self.docs if name.startswith(place)]
            self.assertEqual(len(names), 12)
            for name in names:
                with zipfile.ZipFile(io.BytesIO(self.docs[name])) as doc:
                    self.assertIn(size, doc.read('word/document.xml').decode())
                self.assertNotRegex(' '.join(t for _s, t in self.text(name)), r'(?i)\b(none|null|undefined|todo|lorem)\b|\{\{')

    def test_the_file_names_make_a_true_short_title(self):
        import listing_truth
        import product_builder
        import upload_pack
        import file_facts
        spec = dict(SPEC, kind='resume', instructions=['Open the files.'], cover_image_idea='Resume on a desk', listing=dict(SPEC['listing'], buyer='adults', platform='Gumroad', tags=['resume'],
                    description='Word resumes, letters, a guide and an Excel tracker with a Job Applications tab. Personal use only.'))
        with tempfile.TemporaryDirectory() as temp:
            name = product_builder.build_product(spec, 700, out_dir=temp)
            pack = Path(temp) / 'upload' / name
            if not pack.exists():
                pack = upload_pack.make(Path(temp) / name, Path(temp) / 'upload')
            self.assertTrue(listing_truth.true_title(file_facts.read(pack)))


class Content(unittest.TestCase):
    def test_word_bank_letters_and_questions_are_complete(self):
        self.assertEqual(len(resume_words.FAMILIES), 10)
        self.assertEqual(resume_words.problems() + resume_words_special.problems() + resume_letters.problems(), [])
        self.assertEqual(len(resume_letters.EMAILS), 8)
        for key in resume_profiles.PROFILES:
            questions = resume_help.COMMON_QUESTIONS + resume_help.SPECIAL_QUESTIONS[key]
            self.assertEqual(len({q for q, _frame in questions}), 30)

    def test_no_promise_and_no_money(self):
        import product_builder
        import upload_pack
        everything = ' '.join(map(str, [resume_words.FAMILIES, resume_words_special.SPECIAL, resume_letters.LETTERS, resume_letters.EMAILS, resume_letters.EXTRA_EMAIL,
                                        resume_letters.BLANKS, resume_help.COMMON_QUESTIONS, resume_help.SPECIAL_QUESTIONS,
                                        resume_help.NINETY_DAYS, deep_docs.PEOPLE]))
        self.assertIsNone(product_builder._risky_text(everything))
        upload_pack._check_money(everything, 'resume kit')
        self.assertEqual(set(re.findall(r'[\w.]+@[\w.]+', everything)) - {'name@example.com'}, set())


class YearRule(unittest.TestCase):
    """The gate before a sale read "2002 KB" and the work years of invented people as an old edition."""

    def test_work_years_and_sizes_are_no_product_date_but_an_old_edition_is(self):
        import datetime as dt
        import year_fresh
        now = dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc)
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            deep_docs.build_resume(temp, {'name': 'Resume Kit', 'short_name': 'kit', 'resume_profile': 'remote'})
            (folder / 'README.md').write_text('Resume Kit')
            (folder / 'listing.txt').write_text('Download files total 2002 KB.')
            self.assertEqual(year_fresh.issues(folder, now), [])
            (folder / 'listing.txt').write_text('Resume Kit 2025, total 2002 KB')
            self.assertEqual(year_fresh.issues(folder, now), [('page:listing.txt', 2025)])
            (folder / 'listing.txt').write_text('Resume Kit')
            with mock.patch('truth_check.facts', return_value={'texts': ['2019 - 2022', 'Job calendar 2025'], 'sheets': [], 'titles': ['2024 edition']}):
                self.assertEqual(year_fresh.issues(folder, now), [('files:pages', 2024), ('files:pages', 2025)])
                (folder / 'kit-resume.docx').rename(folder / 'kit.docx')         # any other pack: every year counts
                self.assertIn(('files:pages', 2019), year_fresh.issues(folder, now))


if __name__ == '__main__':
    unittest.main()
