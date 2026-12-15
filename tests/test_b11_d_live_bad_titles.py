"""CC-BIG-11 D-1: the four live bad titles and the shared opening sentence (evidence 4, 10-14 Dec).

New listings with them are blocked by the truth gate (gumroad_autolist.truth_hold -> listing_truth.gate);
live ones are fixed through the existing guarded repair (listing_repairs.run), max 3 products a day.
Fake Gumroad API, temp packs built from real file shapes."""
import copy
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import gumroad_api  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs  # noqa: E402
import listing_truth  # noqa: E402
import truth_packs  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 7, tzinfo=dt.timezone.utc)
OPENING = "Scattered records make your next financial check harder than it needs to be."
LIVE = [
    # (aid, folder, product, buyer, files, live title)
    (101, "101-musician-gear-budget", "Musician Gear Budget for Musicians", "Musicians",
     {"musician-gear-budget.xlsx": ["Instructions", "Gear List", "Budget", "Repairs Log"]},
     "Families Gear Budget Spreadsheet"),
    (102, "102-college-student-daily-planner", "College Student Daily Planner for Students", "College students",
     {"college-student-daily-planner.xlsx": ["Instructions", "Daily Plan", "Classes", "Assignments"]},
     "Students Daily College Student Spreadsheet"),
    (103, "103-daily-revenue-tracker", "Daily Revenue Tracker for Small Business Managers", "Small business managers",
     {"daily-revenue-tracker.xlsx": ["Instructions", "Daily Revenue", "Monthly Summary"]},
     "Managers Daily Revenue Tracker Spreadsheet"),
    (104, "104-online-shop-order-tracker", "Online Shop Order Tracker for Freelancers", "Freelancers",
     {"online-shop-order-tracker.xlsx": ["Instructions", "Orders", "Customers", "Summary"]},
     "Freelancers Small Online Spreadsheet for Freelancers"),
]
GOOD_TEXT = ("<p>A spreadsheet with an Instructions tab and the tabs listed in the file. "
             "Fill one row per entry and the summary adds up the totals.</p>")


def row(item):
    aid, folder, product, buyer, files, title = item
    return (aid, folder, product, buyer, files, title, OPENING + " Open the file and start.")


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        self.packs = {item[0]: truth_packs.make_pack(self.root / "upload", row(item)) for item in LIVE}


class NewListingsBlocked(Base):
    def test_each_exact_live_title_is_held(self):
        for aid, _folder, _product, _buyer, _files, title in LIVE:
            reasons = listing_truth.gate(title, GOOD_TEXT, self.packs[aid])
            # "Families" on a musician pack = a buyer word the files do not back; the others read wrong
            self.assertTrue(any("title" in r or "buyer word not in the pack" in r for r in reasons), (title, reasons))

    def test_exact_shared_sentence_is_held_even_without_a_live_twin(self):
        aid = 103
        title = listing_truth.true_title(file_facts.read(self.packs[aid]))
        self.assertEqual(listing_truth.gate(title, GOOD_TEXT, self.packs[aid]), [])
        reasons = listing_truth.gate(title, "<p>" + OPENING + "</p>" + GOOD_TEXT, self.packs[aid])
        self.assertIn("shared template first sentence", reasons)

    def test_autolist_truth_hold_blocks_and_records_the_reason(self):
        for aid, _folder, _product, _buyer, _files, title in LIVE:
            pack = SimpleNamespace(aid=aid, name=title, description="<p>" + OPENING + "</p>",
                                   pack=self.packs[aid], zip_path=self.packs[aid] / "product.zip", sample_parent=None)
            reasons = auto.truth_hold(pack, [], self.db, NOW)
            self.assertTrue(reasons, title)
            self.assertIn("shared template first sentence", reasons)
            self.assertEqual(auto.get(f"truth_hold_{aid}", {}, self.db)["title"], title)

    def test_the_true_title_for_each_pack_is_clean(self):
        for aid, *_ in LIVE:
            facts = file_facts.read(self.packs[aid])
            title = listing_truth.true_title(facts)
            self.assertTrue(title, aid)
            self.assertEqual(listing_truth.title_shape(title), [], title)
            self.assertEqual(listing_truth.wrong_words(title, facts), [], title)

    def test_good_titles_are_not_blocked(self):
        for title in ("Debt Payoff Tracker Spreadsheet for Families", "Kids Chore Planner",
                      "Couples Budget Spreadsheet", "Habit Tracker Printable Pages for Adults",
                      "Event Planner Budget Tracker Spreadsheet for Event Planners", "Printable Flashcards",
                      "Adults Budget Spreadsheet Template", "Kids Chore Reward Printable PDF for Adults"):
            self.assertEqual(listing_truth.title_shape(title), [], title)


class LiveOnesRepaired(Base):
    def setUp(self):
        super().setUp()
        self.remote = {}
        for aid, _folder, _product, _buyer, _files, title in LIVE:
            pid = f"p{aid}"
            self.remote[pid] = dict(id=pid, name=title, published=True, price=0, currency="usd",
                                    short_url=f"https://example.gumroad.com/l/pack-{aid}",
                                    url=f"https://example.gumroad.com/l/pack-{aid}", files=[dict(id="f")],
                                    description=f"<p>{OPENING} Open the file and start.</p>",
                                    covers=[dict(url=f"https://example.com/{pid}-{i}.png", type="image") for i in range(4)],
                                    thumbnail_url="https://example.com/t.jpg", tags=["tracker"], taxonomy_id="1",
                                    category="x")
            with auto.connect(self.db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (aid, 1, "2026-12-01", "listed", pid, self.remote[pid]["short_url"], "sheets", title))
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        self.client = mock.Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = lambda pid, **fields: self.remote[pid].update(fields)
        self.client.list_categories.side_effect = gumroad_api.APIError("categories off in test")
        patcher = mock.patch("listing_builder.build", side_effect=ValueError("not built in test"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_queued_for_guarded_repair_three_a_day(self):
        before = copy.deepcopy(self.remote)
        day1 = listing_repairs.run(self.db, str(self.root), NOW, self.client)
        self.assertEqual(len(day1), 3)
        day2 = listing_repairs.run(self.db, str(self.root), NOW + dt.timedelta(days=1), self.client)
        self.assertEqual(len(day1 + day2), 4)
        for pid, product in self.remote.items():
            aid = int(pid[1:])
            facts = file_facts.read(self.packs[aid])
            self.assertEqual(listing_truth.title_shape(product["name"]), [], product["name"])
            self.assertNotEqual(product["name"], before[pid]["name"])
            self.assertNotIn("Scattered records", product["description"])
            peers = [o for o in self.remote.values() if o["id"] != pid]
            self.assertEqual(listing_truth.check(product["name"], product["description"], facts, peers), [], pid)
            self.assertEqual(listing_repairs.invariant(product), listing_repairs.invariant(before[pid]))
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags"})
        self.client.delete.assert_not_called()

    def test_owner_off_means_nothing_changes(self):
        auto.put("owner_off", True, self.db)
        self.assertEqual(listing_repairs.run(self.db, str(self.root), NOW, self.client), [])
        self.client.update_listing.assert_not_called()


if __name__ == "__main__":
    unittest.main()
