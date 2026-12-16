"""P1-E-1: from 1 Dec no 2027 product page/cover/file shows an older year; dated live packs are queued for the
robot's rebuild. Faked clocks; temporary folders only."""
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import product_builder
import year_fresh

NOV30 = dt.datetime(2026, 11, 30, 12, 0, tzinfo=dt.timezone.utc)
DEC01 = dt.datetime(2026, 12, 1, 0, 30, tzinfo=dt.timezone.utc)


def pack(root, name, listing, cover="", readme=""):
    folder = Path(root) / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "listing.txt").write_text(listing, encoding="utf-8")
    if cover:
        (folder / "cover_image_idea.txt").write_text(cover, encoding="utf-8")
    if readme:
        (folder / "README.md").write_text(readme, encoding="utf-8")
    return folder


class Issues(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_from_first_december_a_2026_page_is_stale(self):
        folder = pack(self.root, "1-planner", "Title: 2026 Monthly Planner\n", cover="Cover: 2026 Planner")
        self.assertEqual(year_fresh.issues(folder, NOV30), [])                 # still the 2026 edition
        self.assertEqual(sorted(year_fresh.issues(folder, DEC01)),
                         [("cover:cover_image_idea.txt", 2026), ("page:listing.txt", 2026)])

    def test_2027_product_clean_and_undated_products_ignored(self):
        fresh = pack(self.root, "2-planner", "Title: 2027 Monthly Planner\n", cover="2027 Planner cover")
        undated = pack(self.root, "3-budget", "Title: Monthly Budget Spreadsheet\nTags: budget\n")
        self.assertEqual(year_fresh.issues(fresh, DEC01), [])
        self.assertEqual(year_fresh.issues(undated, DEC01), [])

    def test_history_words_are_not_product_dates(self):
        folder = pack(self.root, "4-planner", "Title: 2027 Planner\nCopyright 2024 the maker. Since 2019 we...\n")
        self.assertEqual(year_fresh.issues(folder, DEC01), [])

    def test_mixed_old_year_inside_a_2027_page_is_found(self):
        folder = pack(self.root, "5-planner", "Title: 2027 Planner\nIncludes a 2026 recap page.\n")
        self.assertEqual(year_fresh.issues(folder, DEC01), [("page:listing.txt", 2026)])


class Queue(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = str(self.root / "robot.db")
        self.out = self.root / "products"
        self.ids = []
        for n, (name, listing, readme) in enumerate([
                ("planner-old", "Title: 2026 Monthly Planner\n", "# 2026 Monthly Planner"),
                ("planner-page", "Title: 2027 Planner\nBest for 2026 too\n", "# 2027 Planner"),
                ("budget", "Title: Monthly Budget\n", "# Budget")], 1):
            aid = guardrails.request_approval("public_draft", f"Draft: {name}", "x", db_path=self.db)
            guardrails.decide(aid, True, self.db)
            folder = f"{aid}-{name}"
            pack(self.out, folder, listing, readme=readme)
            product_builder._record(self.db, aid, "built", folder)
            self.ids.append(aid)
        patch = mock.patch("design_review.live_packs", return_value=[(a, f"p{a}", "") for a in self.ids])
        patch.start()
        self.addCleanup(patch.stop)

    def rows(self):
        with guardrails.connect(self.db) as conn:
            return conn.execute("SELECT aid,year,state FROM dated_rebuild_queue ORDER BY aid").fetchall()

    def test_dated_live_packs_queued_once_from_first_december(self):
        self.assertEqual(year_fresh.queue(self.db, self.out, NOV30), {"queued": [], "page_only": []})
        result = year_fresh.queue(self.db, self.out, DEC01)
        self.assertEqual(result, {"queued": [self.ids[0]], "page_only": [self.ids[1]]})
        self.assertEqual(self.rows(), [(self.ids[0], 2027, "queued")])
        self.assertEqual(year_fresh.queue(self.db, self.out, DEC01)["queued"], [])     # once
        self.assertIn("rebuild queue", year_fresh.card_line(result))
        self.assertLessEqual(len(year_fresh.card_line(result).splitlines()), 1)

    def test_held_pack_not_queued(self):
        with mock.patch("product_builder.is_held", return_value=True):
            self.assertEqual(year_fresh.queue(self.db, self.out, DEC01), {"queued": [], "page_only": []})


class BuiltPlanner(unittest.TestCase):
    def test_new_year_planner_built_in_december_names_only_2027(self):
        import newyear_planner
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch("product_year.edition_year", return_value=2027):
            folder = product_builder.build_product(newyear_planner.spec(2027), 99001, out_dir=temp)
            path = Path(temp) / folder
            self.assertEqual(year_fresh.issues(path, DEC01), [])
            self.assertIn("2027", (path / "listing.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
