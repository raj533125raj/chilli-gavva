"""P2-E-1: bundle descriptions name every item by its CURRENT live title. A member renamed by the truth repair
is recorded like a tournament retitle, so the bundle builder sees the new title and the bundle text is queued
for the guarded bundle repair; the bundle page's own item list is fixed too (no fight between two writers)."""
import json
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import gumroad_bundles  # noqa: E402
import gumroad_retitle  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import listing_truth  # noqa: E402
import p2_live25  # noqa: E402
import test_p2_a2_truth_25 as p2_a2_truth_25_tests  # noqa: E402


class BundleTextLiveTitles(unittest.TestCase):
    day = p2_a2_truth_25_tests.TwentyFiveTrue.day
    gate = p2_a2_truth_25_tests.TwentyFiveTrue.gate

    def setUp(self):
        p2_a2_truth_25_tests.TwentyFiveTrue.setUp(self)   # the shared 25-listing fixture (its own tests are not repeated here)
        with auto.connect(self.db) as conn:
            gumroad_bundles.schema(conn)
            for buyer, aid, members in (("budget", 165, [12, 17, 31, 37]), ("student", 167, [16, 22, 39])):
                conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents) "
                             "VALUES(?,?,?,0,0)", (buyer, aid, json.dumps(members)))

    def run_days(self, n):
        for day in range(n):
            repairs.run(self.db, self.root, self.day(day), self.client)

    def test_member_rename_reaches_the_bundle_builder_and_queue(self):
        before = {pid: p["name"] for pid, p in self.remote.items()}
        self.run_days(8)
        titles = gumroad_bundles.live_titles(self.db)
        records = {aid: row["title"] for aid, row in auto.records(self.db).items()}
        renamed = [a for a in (12, 17, 31, 37, 16, 22, 39) if self.remote[f"p{a}"]["name"] != before[f"p{a}"]]
        self.assertGreaterEqual(len(renamed), 4)   # the other members kept a title the gate accepts
        for aid in renamed:
            self.assertEqual(titles.get(aid), self.remote[f"p{aid}"]["name"], aid)   # the builder's view = live
        for aid in (12, 17, 31, 37, 16, 22, 39):
            self.assertEqual(records[aid], self.remote[f"p{aid}"]["name"], aid)     # listed record = live
        self.assertEqual(set(gumroad_bundles.queued_bundles(self.db)), {165, 167})
        self.assertEqual(gumroad_retitle.evening_line(self.db, self.day(8)), "")   # no double report

    def test_rebuilt_bundle_text_passes_the_gate(self):
        self.run_days(8)
        # what the bundle builder uses once docs/old/P2-HANDOFF-bundle-titles.patch is applied: the listed record,
        # then the confirmed retitles on top
        titles = {aid: row["title"] for aid, row in auto.records(self.db).items()}
        titles.update(gumroad_bundles.live_titles(self.db))
        members = [types.SimpleNamespace(aid=a, name=f"old name {a}") for a in (12, 17, 31, 37)]
        links = {a: f"https://example.gumroad.com/l/pack-{a}" for a in (12, 17, 31, 37)}
        text = gumroad_bundles.description_text("Budget", members, links, titles)
        facts = {"folders": ["a", "b", "c", "d"]}
        self.assertEqual(listing_truth.bundle_problems(text, facts, list(self.remote.values())), [])

    def test_live_bundle_page_lists_live_titles_after_the_queue(self):
        self.run_days(10)
        for bundle in p2_live25.BUNDLES:
            text = listing_truth._plain(self.remote[f"p{bundle[0]}"]["description"])
            self.assertEqual(listing_truth.bundle_problems(text, {"folders": ["x", "y"]}, list(self.remote.values())),
                             [], bundle[0])

    def test_owner_rename_also_fixes_the_bundle_page(self):
        self.run_days(10)
        self.remote["p31"]["name"] = "Pet Expense Tracker Spreadsheet for Pet Owners"   # owner renames on Gumroad
        self.run_days(12)
        self.assertIn("Pet Expense Tracker Spreadsheet for Pet Owners - single pack page",
                      listing_truth._plain(self.remote["p165"]["description"]))


if __name__ == "__main__":
    unittest.main()
