"""U2-A: gig texts keep every limit, promise nothing, and the committed pages are the current ones."""
import copy
import tempfile
import unittest
from pathlib import Path

import gig_pages


class GigTexts(unittest.TestCase):
    def test_three_services_without_a_problem(self):
        self.assertEqual([g['service'] for g in gig_pages.GIGS], ['sheet', 'resume', 'planner'])
        self.assertEqual({g['slug']: gig_pages.problems(g) for g in gig_pages.GIGS}, {g['slug']: [] for g in gig_pages.GIGS})

    def test_a_broken_gig_is_found(self):
        for change in ({'title': 'x' * 81}, {'description': 'y' * 1201}, {'tags': ['a'] * 5}, {'questions': ['a']},
                       {'title': 'I will guarantee you a job'}, {'title': 'Only $' + '5 today'}):
            gig = dict(copy.deepcopy(gig_pages.GIGS[0]), **change)
            self.assertTrue(gig_pages.problems(gig), change)

    def test_pages_in_docs_are_current(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in gig_pages.write(temp):
                self.assertEqual((Path(temp) / name).read_text('utf-8'), (gig_pages.FOLDER / name).read_text('utf-8'), name)


if __name__ == '__main__':
    unittest.main()
