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


class GigPictures(unittest.TestCase):
    def test_every_picture_is_there_in_the_right_size(self):
        from PIL import Image
        names = [f'{g["slug"]}-{k}.jpg' for g in gig_pages.GIGS for k in (1, 2, 3)] + [f'samples/sample-{k}.jpg' for k in range(1, 7)]
        for name in names:
            path = gig_pages.FOLDER / name
            with Image.open(path) as picture:
                self.assertEqual(picture.size, (1280, 769), name)
            self.assertLess(path.stat().st_size, 400_000, name)

    def test_a_sample_is_really_built_and_proven(self):
        import gig_pictures
        with tempfile.TemporaryDirectory() as temp:
            _client, order, _built, result, _place = gig_pictures._one((6, temp))
        self.assertTrue(result['ok'])
        self.assertEqual(order['service'], 'planner')


if __name__ == '__main__':
    unittest.main()
