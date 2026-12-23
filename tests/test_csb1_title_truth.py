"""CC-BIG-6 CSB-1: titles name what is really inside (live #57 / #32 shapes) and the retitle job fixes live ones."""
import copy
import datetime as dt
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gumroad_autolist as auto
import gumroad_retitle as retitle
import title_tournament
import title_truth

NOW = dt.datetime(2026, 12, 7, 7, tzinfo=dt.timezone.utc)
PACKS = {
    57: ("social-media", "Social Media Optimizer Toolkit – Platform-Specific Templates, 30-Day Calendar",
         "small business owners and creators who post on social media",
         ["social-media-30-day-calendar.docx", "platform-post-templates.docx", "caption-ideas.docx"], "resume",
         "Applicants Resume Bundle Pack"),
    32: ("subscription-tracker", "Sheets Subscription Tracker for Busy Parents",
         "busy parents who pay for several subscriptions",
         ["subscription-tracker.xlsx"], "sheets", "Families Budget Spreadsheet Template"),
    40: ("debt-payoff", "Debt Payoff Tracker for Families", "families paying off several debts",
         ["debt-payoff-tracker.xlsx"], "sheets", "Debt Payoff Tracker Spreadsheet for Families"),
}


def make_pack(products, aid, slug, name, buyer, files):
    source = products / f"{aid}-{slug}"
    source.mkdir(parents=True)
    (source / "README.md").write_text(f"# {name}\n\nHow to use the files.\n")
    (source / "listing.md").write_text(f"# {name}\n\n**Buyer:** {buyer}\n")
    upload = products / "upload" / f"{aid}-{slug}"
    upload.mkdir(parents=True)
    with zipfile.ZipFile(upload / "product.zip", "w") as archive:
        for file in files:
            archive.writestr(file, "real buyer file")
        archive.writestr("README.md", f"# {name}\n")
    (upload / "listing.txt").write_text(f"TITLE: {name}\n")
    return upload


class TitleTruth(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.products = Path(temp.name)
        self.db = str(self.products / "robot.db")
        self.packs = {aid: make_pack(self.products, aid, *row[:4]) for aid, row in PACKS.items()}

    def test_core_nouns_come_from_the_real_files(self):
        self.assertEqual(title_truth.core_nouns(self.packs[57]), ["Social Media"])
        self.assertEqual(title_truth.core_nouns(self.packs[32]), ["Subscription Tracker"])
        self.assertEqual(title_truth.core_nouns(self.packs[40]), ["Payoff Tracker"])

    def test_live_wrong_titles_are_rejected_and_true_ones_pass(self):
        self.assertIn("title names another product type: resume",
                      title_truth.truth_reasons("Applicants Resume Bundle Pack", self.packs[57]))
        self.assertIn("title must name what is inside: Social Media",
                      title_truth.truth_reasons("Applicants Resume Bundle Pack", self.packs[57]))
        self.assertTrue(title_truth.truth_reasons("Families Budget Spreadsheet Template", self.packs[32]))
        self.assertIn("budget", title_truth.other_types("Families Budget Spreadsheet Template", self.packs[32]))
        self.assertEqual(title_truth.truth_reasons("Parents Subscription Tracker Spreadsheet", self.packs[32]), [])
        self.assertEqual(title_truth.truth_reasons("Creators Social Media Template Pack", self.packs[57]), [])

    def test_tournament_never_picks_another_product_type(self):
        for aid, expected in ((57, "Social Media"), (32, "Subscription Tracker")):
            with self.subTest(aid=aid):
                kind, live = PACKS[aid][4], PACKS[aid][5]
                result = title_tournament.run(self.packs[aid], kind, aid, live, self.db, now=NOW)
                self.assertIn(expected, result["A"])
                self.assertNotRegex(result["A"], r"(?i)resume|budget|applicants")
                for row in result["scores"]:
                    if row["points"]:
                        self.assertIn(expected, row["title"])
                live_row = next(r for r in result["scores"] if r["title"] == live)
                self.assertEqual(live_row["points"], 0)
                self.assertTrue(any("another product type" in r or "what is inside" in r for r in live_row["reasons"]))
        # CTD-1: the true title uses the pack's own buyer words ("... for Busy Parents")
        self.assertEqual(title_tournament.run(self.packs[32], "sheets", 32, PACKS[32][5], self.db, now=NOW)["A"],
                         "Subscription Tracker Spreadsheet for Busy Parents")


class RetitleMismatch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.products = Path(temp.name)
        self.db = str(self.products / "robot.db")
        self.remote, built = {}, {}
        rows = dict(PACKS)
        # Two more live mismatches: the daily cap of 3 must hold.
        rows[61] = ("habit-tracker", "Habit Tracker for Adults", "adults building small routines",
                    ["habit-tracker.pdf"], "planner", "Students Study Planner Template")
        rows[62] = ("wedding-planner", "Wedding Planner for Couples", "couples planning a wedding",
                    ["wedding-planner.pdf"], "planner", "Teachers Lesson Planner Template")
        for aid, (slug, name, buyer, files, kind, live) in rows.items():
            pack = make_pack(self.products, aid, slug, name, buyer, files)
            pid = f"p{aid}"
            url = f"https://example.gumroad.com/l/pack-{aid}"
            self.remote[pid] = dict(id=pid, name=live, published=True, short_url=url, description="Old copy")
            built[pack] = SimpleNamespace(aid=aid, pack=pack, kind=kind, name=live, description="<p>Checked buyer files.</p>")
            with auto.connect(self.db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (aid, 1, "2026-12-01", "listed", pid, url, kind, live))
        auto.put("probe", dict(ok=True), self.db)
        auto.put("enabled", True, self.db)
        self.client = Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))

        def update(pid, **fields):
            self.remote[pid].update(fields)
            return dict(self.remote[pid])
        self.client.update_product.side_effect = update
        self.client.get_product.side_effect = lambda pid: dict(self.remote[pid])
        p = patch("listing_builder.build", side_effect=lambda folder, *a: built[folder])
        p.start()
        self.addCleanup(p.stop)

    def test_live_titles_that_lie_are_fixed_three_a_day_urls_kept(self):
        urls = {pid: row["short_url"] for pid, row in self.remote.items()}
        first = retitle.run(self.db, self.products, NOW, self.client)
        self.assertEqual(len(first), 3)
        self.assertEqual(retitle.run(self.db, self.products, NOW, self.client), [])   # max 3 per day
        second = retitle.run(self.db, self.products, NOW + dt.timedelta(days=1), self.client)
        self.assertEqual(len(second), 1)
        self.assertEqual(sorted(first + second), [32, 57, 61, 62])
        self.assertNotIn(40, first + second)   # its title already tells the truth: never touched
        names = {pid: row["name"] for pid, row in self.remote.items()}
        self.assertIn("Social Media", names["p57"])
        self.assertIn("Subscription Tracker", names["p32"])
        self.assertIn("Habit Tracker", names["p61"])
        self.assertIn("Wedding", names["p62"])
        self.assertEqual(names["p40"], "Debt Payoff Tracker Spreadsheet for Families")
        for pid, row in self.remote.items():
            self.assertEqual(row["short_url"], urls[pid])
        self.client.delete.assert_not_called()


if __name__ == "__main__":
    unittest.main()
