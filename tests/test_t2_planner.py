"""T2-E: planners with real depth: the draft's pages stay, sets grow around them, every page fits both papers."""
import test_cache  # a pack another test already built is only copied
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import deep_planner
import doc_depth
import pdf_print_check
import planner_pages
import product_builder
import product_qa_deep
import truth_check
from pdf_book import Book
from tools import sell_proof


def titles(path):
    """Every printed text of a PDF, page by page."""
    return [[text for *_rest, text in page['items']] for page in truth_check._pdf_pages(str(path))]


class Library(unittest.TestCase):
    def test_every_page_fits_both_papers_and_both_looks(self):
        for size in ('Letter', 'A4'):
            for saver in (False, True):
                for kind, pages in planner_pages.SETS.items():
                    for title, node, sub in pages:
                        with self.subTest(size=size, title=title, kind=kind, saver=saver):
                            Book(size, 'Test', 'ocean', saver=saver).layout(title.replace('{t}', planner_pages.NAMES[kind]), node, sub)

    def test_words_are_safe_and_examples_are_marked(self):
        text = str(planner_pages.SETS)
        self.assertIsNone(product_builder._risky_text(text))
        self.assertNotRegex(text, r'(?i)\badhd\b|\btherap|\bcure\b|\bdiagnos|\bguarantee')
        for pages in planner_pages.SETS.values():
            for title, _node, sub in pages:
                if 'filled example' in title:
                    self.assertIn('EXAMPLE', sub)

    def test_topics(self):
        for name, topic in (('Student Project Planner', 'study'), ('2027 Goals and Habits Kit', 'goal'), ('Habit Streak Pages', 'habit'),
                            ('Cleaning and Home Routine Planner', 'home'), ('Meeting and Project Notes', 'meeting'), ('Focus Planner', 'general')):
            self.assertEqual(deep_planner.topic_for({'name': name}), topic)


class Planner(unittest.TestCase):
    SPECS = [sell_proof.spec_for('planner'), json.loads((ROOT / 'specs/rebuild/1-v2.json').read_text()),
             {'kind': 'planner', 'name': '2027 Goals and Habits Kit', 'short_name': 'goals-kit', 'pages': []}]

    def test_the_draft_stays_and_the_sets_grow(self):
        for spec in self.SPECS:
            pages = deep_planner.plan(spec)
            names = [title for _g, title, _n, _s in pages]
            self.assertEqual(len(names), len(set(names)))
            self.assertGreaterEqual(len(names), deep_planner.MIN_PAGES)
            self.assertLessEqual(len(names), deep_planner.MAX_PAGES)
            for page in spec['pages']:
                self.assertIn(page['title'], names)
            for need in ('Monday start', 'Sunday start', 'filled example'):
                self.assertTrue(any(need in name for name in names), need)

    def test_goal_planner_goes_from_goal_to_year(self):
        names = [title for _g, title, _n, _s in deep_planner.plan(self.SPECS[2])]
        chain = [names.index(f'Goals: {part}') for part in ('from goal to steps', 'this week', 'review', 'the year on one page')]
        self.assertEqual(chain, sorted(chain))

    def test_files_of_the_real_builder(self):
        for number, spec in enumerate(self.SPECS[:2], 1):
            with self.subTest(spec['name']), tempfile.TemporaryDirectory() as temp:
                files, steps = product_builder._build_planner(temp, dict(spec))
                base = spec['short_name']
                self.assertEqual(files, [f'{base}-A4.pdf', f'{base}-Letter.pdf', f'{base}-ink-saving-A4.pdf', f'{base}-ink-saving-Letter.pdf'])
                self.assertEqual(sorted(files)[0], f'{base}-A4.pdf')          # the truth check reads this one first
                self.assertEqual(doc_depth.problems(temp, 'planner'), [])
                self.assertEqual(product_qa_deep.check_folder(temp)['problems'], [])
                for name in files:
                    path = Path(temp) / name
                    self.assertEqual(pdf_print_check.check(path), [])
                    links = truth_check.pdf_link_facts(path.read_bytes())
                    self.assertEqual((links['bad'], links['external']), (0, 0))
                printed = ' '.join(' '.join(page) for page in titles(Path(temp) / files[0]))
                for page in spec['pages']:
                    for section in page['sections']:
                        for words in [section["heading"].upper()] + list(section.get('items') or []):
                            for word in re.findall(r'\w+', words):
                                self.assertIn(word, printed)
                self.assertTrue(steps)

    def test_ink_saving_copy_has_no_coloured_area(self):
        with tempfile.TemporaryDirectory() as temp:
            deep_planner.build_pdf(Path(temp) / 'a-A4.pdf', self.SPECS[0], 'A4', saver=True)
            data = (Path(temp) / 'a-A4.pdf').read_bytes().decode('latin-1')
        big = 0
        for grey, width, height in re.findall(r'([\d.]+ [\d.]+ [\d.]+) rg [\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+) re f', data):
            big += float(width) * float(height) > 3000 and grey != '1 1 1'
        self.assertEqual(big, 0)


class OwnBuilders(unittest.TestCase):
    def test_habit_study_and_recipe_packs_are_deep(self):
        for number, kind in enumerate(('habit_tracker', 'study_planner', 'recipe_book'), 1):
            with self.subTest(kind), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp) / test_cache.build_product(sell_proof.spec_for(kind), number, out_dir=temp)
                self.assertEqual(doc_depth.problems(folder, 'planner'), [])
                self.assertEqual(truth_check.check(str(folder))['verdict'], 'ready')
                for path in folder.glob('*.pdf'):
                    self.assertEqual(pdf_print_check.check(path), [])
                    small = [(size, text) for page in truth_check._pdf_pages(str(path)) for _f, size, _x, _y, text in page['items'] if size < 8]
                    self.assertEqual(small, [])

    def test_a_long_method_is_never_cut(self):
        import builder_recipe
        step = 'Stir slowly until the sauce covers the back of the spoon and smells of roasted garlic and butter'
        with tempfile.TemporaryDirectory() as temp:
            for per_page in (1, 2, 4):
                out = Path(temp) / str(per_page)
                builder_recipe.build({'title': 'Sauces', 'recipes_per_page': per_page, 'recipes': [{'title': 'Garlic sauce', 'ingredients': ['Butter'], 'method': [step] * 6}]}, out)
                text = ' '.join(titles(out / 'recipe_book_letter.pdf')[1])
                self.assertEqual(text.count('butter'), 6)

    def test_a_year_in_the_name_brings_its_real_dates(self):
        import calendar
        import truth_check
        with tempfile.TemporaryDirectory() as temp:
            spec = {'kind': 'planner', 'name': '2027 Goals and Habits Kit', 'short_name': 'kit', 'pages': []}
            deep_planner.build_planner(temp, spec)
            pages = [' '.join(str(page).split()) for page in truth_check._pdf_pages(str(Path(temp) / 'kit-A4.pdf'))]
        for month in calendar.month_name[1:]:
            self.assertTrue(any(f'{month} 2027' in page for page in pages[3:]), month)
        self.assertEqual(deep_planner.plan({'name': 'Goals Kit', 'pages': []}) and deep_planner.year_of({'name': 'Goals Kit'}), None)

    def test_no_heading_stands_alone_at_the_end_of_a_column(self):
        import pdf_book
        seen = []
        for count in range(35, 60):                          # the rule itself, for every length of the list
            for group_at in range(2, count - 1):
                rows = ['page'] * count
                rows[group_at] = 'group'
                per = pdf_book.split_rows(rows, lambda row: row == 'group', lambda: 'space')
                self.assertNotEqual(rows[per - 1], 'group', (count, group_at))
                self.assertLessEqual(len(rows), 2 * per)
                seen.append(per)
        self.assertTrue(seen)

    def test_promised_dates_and_bundles_stay_with_the_older_builder(self):
        with tempfile.TemporaryDirectory() as temp:
            for extra in ({'dated_pages': {'daily': True}}, {'dated_pages': {'weekly': True}}, {'dated_pages': {'year_overview': True}}, {'bundle_of': ['a.json']}):
                self.assertIsNone(deep_planner.build_planner(temp, dict({'name': 'Kit', 'short_name': 'kit', 'pages': []}, **extra)))
            self.assertEqual(list(Path(temp).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
