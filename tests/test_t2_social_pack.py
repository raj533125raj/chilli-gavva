"""T2-D-2: pack 57 is the social-media toolkit its name promises, not a resume."""
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import deep_docs
import deep_social
import doc_depth
import pdf_print_check
import product_builder
import product_qa_deep
import truth_check

NOTE = Path(__file__).resolve().parent.parent / 'docs' / 'T2-HANDOFF-listing-57.md'


def spec():
    text = NOTE.read_text(encoding='utf-8')
    title = re.search(r'\*\*Title:\*\* (.+)', text).group(1)
    description = text.split('**Description:**')[1].split('**Tags:**')[0].strip()
    return {'kind': 'resume', 'resume_profile': 'social', 'name': 'Social Media Content Planner', 'short_name': 'social-media-content',
            'niche': 'Resume Bundle Agent', 'instructions': ['Open the planner.'], 'cover_image_idea': 'Planner on a desk',
            'listing': {'title': title, 'description': description, 'tags': ['content calendar', 'content planner'],
                        'buyer': 'small shops', 'platform': 'Gumroad'}}


class Social(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name) / product_builder.build_product(spec(), 57, out_dir=cls.temp.name)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_the_proposed_page_is_true_for_the_files(self):
        report = truth_check.check(str(self.folder))
        self.assertEqual((report['verdict'], report['problems']), ('ready', []))

    def test_counts_that_are_promised(self):
        self.assertEqual(deep_social.problems(), [])
        numbers = doc_depth.measure(self.folder)
        self.assertEqual(numbers['pages'], 24)
        self.assertGreaterEqual(numbers['different_pages'], 20)
        self.assertEqual((numbers['letters'], numbers['resume_layouts']), (0, 0))
        words = ' '.join(t for _s, t in doc_depth.docx_paragraphs(next(self.folder.glob('*.docx')).read_bytes()))
        for text in [f for v in deep_social.FRAMES.values() for f in v] + [f for v in deep_social.OPENERS.values() for f in v]:
            self.assertIn(' '.join(text.split()), ' '.join(words.split()))

    def test_print_and_quality(self):
        self.assertEqual(product_qa_deep.check_folder(str(self.folder))['problems'], [])
        for path in self.folder.glob('*.pdf'):
            self.assertEqual(pdf_print_check.check(path), [])

    def test_dates_follow_the_first_one(self):
        with zipfile.ZipFile(next(self.folder.glob('*.xlsx'))) as book:
            calendar = book.read('xl/worksheets/sheet2.xml').decode()
        self.assertEqual(len(re.findall(r'\$B\$2\+\d+', calendar)), 29)

    def test_no_platform_names_and_no_promise(self):
        text = str([deep_social.DAYS, deep_social.FRAMES, deep_social.OPENERS])
        self.assertIsNone(product_builder._risky_text(text))
        self.assertNotRegex(text, r'(?i)instagram|facebook|tiktok|twitter|linkedin|youtube|pinterest|go viral|guarantee')

    def test_it_is_not_built_for_a_real_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            files, _steps = deep_docs.build_resume(temp, {'kind': 'resume', 'name': 'Plain Resume Kit', 'short_name': 'plain', 'listing': {}})
        self.assertIn('plain-layouts.zip', files)


if __name__ == '__main__':
    unittest.main()
