"""Y2-F-1: the preview pictures of a new pack show its filled example, never "More pages" or "How to use"."""
import unittest
from unittest import mock

import mockups


def page(number, title):
    return {"number": number, "title": title}


class BestFirst(unittest.TestCase):
    def order(self, pages, best, kind="pdf", label=None):
        info = {"kind": kind, "label": label or mockups.LABELS["pdf"], "pages": pages}
        with mock.patch("example_pages.example_pages", return_value=[{"page": n, "example": e} for n, e in best]):
            return [p["number"] for p in mockups.best_first("/nowhere", info)]

    def test_own_first_page_then_the_example_then_the_fullest(self):
        pages = [page(2, "Recipe Cards"), page(3, "Recipe Cards 3"), page(10, "Week menu, filled example"), page(26, "Shopping")]
        self.assertEqual(self.order(pages, [(10, True), (26, False), (2, False)]), [2, 10, 26, 3])

    def test_pages_that_sell_nothing_are_not_shown(self):
        pages = [page(15, "More pages"), page(16, "How to use these pages"), page(17, "EXAMPLE: Rosa and Tim"), page(18, "Our day")]
        self.assertEqual(self.order(pages, [(17, True), (9, False)]), [17, 18])

    def test_packs_without_an_example_dated_planners_and_workbooks_keep_their_order(self):
        pages = [page(4, "January"), page(3, "Year"), page(5, "February")]
        self.assertEqual(self.order(pages, [(3, False)]), [4, 3, 5])
        self.assertEqual(self.order(pages, [(3, True)], label="PRINTABLE · 2027"), [4, 3, 5])
        self.assertEqual(self.order(pages, [(3, True)], kind="sheets"), [4, 3, 5])


if __name__ == "__main__":
    unittest.main()
