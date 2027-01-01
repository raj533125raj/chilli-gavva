"""Lead, 1 January 2027: live pack 312 said "A 2027 planner for project managers remote PDF" under the title "2027 Busy Adults Daily and
Weekly Planner". The files had kept an old name. The page now speaks of the product, and a live page that does not is repaired."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import file_facts  # noqa: E402
import listing_truth  # noqa: E402


def planner(stem, name, buyer):
    files = [f'{stem}{m}-{s}.pdf' for m in ('', '-monday-start') for s in ('A4', 'Letter')]
    every = files + ['LICENSE.txt', 'README.md', 'START-HERE.txt']
    return dict(files=every, buyer_files=every, formats=['pdf'], extra_formats=[], pages={f: 382 if 'monday' in f else 381 for f in files},
                pdf_sizes=['A4', 'Letter'], sheets={}, sheet_count=0, has_readme=True, has_license=True, license_personal=True, topic='',
                product_name=name, buyer=buyer, nested={}, paper={}, headings={}, folders=[])


OLD = planner('2027-planner-for-project-managers-remote', '2027 Busy Adults Daily and Weekly Planner Printable', 'Adults')
LIVE = ('A 2027 planner for project managers remote PDF with 382 pages, in A4 and Letter size.\n'
        'For adults who want a ready 2027 planner for project managers remote.\n'
        '- 2027-planner-for-project-managers-remote-A4.pdf: PDF, 381 pages, A4')


class Reader(unittest.TestCase):
    def test_the_page_speaks_of_the_product_not_of_an_old_file_name(self):
        lines = file_facts.intro(OLD)
        self.assertEqual(lines[0], 'A 2027 daily and weekly planner PDF with 382 pages, in A4 and Letter size.')
        self.assertEqual(lines[1], 'For adults who want a ready 2027 daily and weekly planner.')
        self.assertIn('2027-planner-for-project-managers-remote-A4.pdf', file_facts.description(OLD))   # the real file is still named

    def test_the_live_page_is_seen_as_wrong_and_the_new_one_as_right(self):
        title = listing_truth.true_title(OLD)
        self.assertEqual(title, '2027 Busy Adults Daily and Weekly Planner Printable PDF')        # the live name stays
        why = 'page is for another reader than the title: project managers remote'
        self.assertIn(why, listing_truth.check(title, LIVE, OLD))
        self.assertEqual(listing_truth.check(title, file_facts.description(OLD), OLD), [])

    def test_a_true_reader_stays(self):
        for stem, name, buyer in (('2027-planner-for-teachers', '2027 Planner for Teachers', 'Teachers'),
                                  ('subscription-cost-monitor-for-busy', 'Subscription Cost Monitor for Busy Parents', 'Busy Parents'),
                                  ('meal-planner', 'Weekly Meal Planner', '')):
            with self.subTest(stem):
                self.assertEqual(file_facts.old_reader(planner(stem, name, buyer)), '')

    def test_a_cut_word_is_seen(self):
        for text, wrong in (('A freelancers yearly expense and receipt t spreadsheet with 5 tabs.', True), ('A plan B planner for two.', False),
                            ('A yearly expense and receipt tracker spreadsheet with 5 tabs.', False)):
            with self.subTest(text):
                self.assertEqual(any(r.startswith('word cut') for r in listing_truth.live_text_problems('Yearly Expenses', text, {})), wrong)

    def test_the_pages_nobody_can_read_are_repaired_first(self):
        import tempfile
        from unittest import mock
        import listing_repairs
        pages = [dict(id='fine', name='Debt Snowball Payoff Tracker Spreadsheet for Adults', description='x'),
                 dict(id='312', name='2027 Busy Adults Daily and Weekly Planner Printable PDF', description=LIVE),
                 dict(id='110', name='and Small Online Shop Owners Pack Spreadsheet for Freelancers', description='y')]
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(file_facts, 'read', lambda _f: dict(OLD)):
            order = [p['id'] for p in listing_repairs.promise_first(pages, lambda p: Path(folder) if p['id'] != 'fine' else None)]
        self.assertEqual(order[-1], 'fine')


if __name__ == '__main__':
    unittest.main()
