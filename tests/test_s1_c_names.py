"""S1-C: product names read like a person wrote them, and a bad live name may be renamed once more with a receipt."""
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
import gumroad_autolist as auto  # noqa: E402
import gumroad_retitle as retitle  # noqa: E402
import listing_truth  # noqa: E402
import p2_live25  # noqa: E402
import tg_truth  # noqa: E402

NOW = dt.datetime(2026, 12, 24, 7, tzinfo=dt.timezone.utc)
BAD = {110: "Freelancers Small Online Spreadsheet for Freelancers", 31: "Owners Expense Tracker Template",
       90: "Applicants Resume Bundle Pack"}


class NameRules(unittest.TestCase):
    def test_the_three_bad_names_fail(self):
        for name in BAD.values():
            self.assertTrue(listing_truth.title_shape(name), name)

    def test_each_rule_catches_its_own_mistake(self):
        for name, part in (("Writers Chapter Draft Planner", "label"),
                           ("Expense Tracker for Owners", "which owners"),
                           ("Job Resume Kit Pack", "what it is twice"),
                           ("Client Session Log for Coach", "plural"),
                           ("Event Planner Budget Tracker for Event Planners", "buyer twice")):
            self.assertTrue(any(part in r for r in listing_truth.title_shape(name)), (name, part))

    def test_natural_names_pass(self):
        for name in ("Pet Expense Tracker Spreadsheet for Pet Owners", "Invoice Tracker Spreadsheet for Freelancers",
                     "Wedding Budget Spreadsheet for Couples", "Resume and Job Tracker Kit for Job Seekers",
                     "Reading Log Printable PDF for Kids", "Budget Bundle: 4 Packs in One Download"):
            self.assertEqual(listing_truth.title_shape(name), [], name)

    def test_owner_words_exist_for_every_new_reason(self):
        for name in list(BAD.values()) + ["Client Log for Coach"]:
            for reason in listing_truth.title_shape(name):
                self.assertFalse(listing_truth.say(reason).startswith("Tappu:"), reason)

    def test_file_variants_are_not_extra_products(self):
        for name, stem in (("budget-letter.xlsx", "budget"), ("budget-csv-tabs.zip", "budget"),
                           ("trip-monday-start-A4.pdf", "trip"), ("cover-letter.docx", "cover-letter"),
                           ("cover-letter.pdf", "cover-letter")):
            self.assertEqual(file_facts._base_stem(name), stem)


class RenameAgain(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.db = Path(tmp.name), os.path.join(tmp.name, "robot.db")
        packs = p2_live25.make_all(self.root)
        self.packs = {aid: packs[aid] for aid in BAD}
        self.remote = {}
        for aid, name in BAD.items():
            row = p2_live25._row(aid, name, f"Old page text {aid}.")
            self.remote[row["id"]] = row
            with auto.connect(self.db) as conn:
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (aid, 1, "2026-12-01", "listed", row["id"], row["short_url"], "sheets", name))
        auto.put("probe", dict(ok=True), self.db)
        auto.put("enabled", True, self.db)
        self.client = mock.Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_product.side_effect = lambda pid, **f: self.remote[pid].update(f)
        for target, value in (("listing_builder.build", lambda folder, *a: SimpleNamespace(
                pack=folder, kind="sheets", name=folder.name, description="<p>Checked files.</p>")),):
            patcher = mock.patch(target, side_effect=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def ledger(self, day="2026-12-10", again=0):
        with retitle.connect(self.db) as conn:
            for pid, row in self.remote.items():
                conn.execute("INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state,again) "
                             "VALUES(?,?,?,?,?,?,?,'done',?)", (pid, int(pid[1:]), day, "x", row["name"], "", row["url"], again))

    def run_day(self, days=0):
        return retitle.run(self.db, self.root, NOW + dt.timedelta(days=days), self.client)

    def test_already_renamed_bad_names_get_good_ones_from_the_files_with_a_receipt(self):
        self.ledger()
        before = copy.deepcopy(self.remote)
        self.assertEqual(len(self.run_day()), 3)
        for pid, row in self.remote.items():
            facts = file_facts.read(self.packs[int(pid[1:])])
            self.assertEqual(listing_truth.title_shape(row["name"]), [], row["name"])
            self.assertEqual(listing_truth.wrong_words(row["name"], facts), [], row["name"])
            for key in ("short_url", "price", "files", "published"):
                self.assertEqual(row[key], before[pid][key])
        receipts = {r["product_id"]: r for r in retitle.rename_receipts(self.db)}
        self.assertEqual(set(receipts), set(before))
        for pid, r in receipts.items():
            self.assertEqual((r["old_title"], r["old_description"], r["url"]),
                             (before[pid]["name"], before[pid]["description"], before[pid]["short_url"]))
        card = tg_truth.fixes_text(self.db)
        self.assertIn("peru marindi", card)
        self.assertEqual(card.count("Next:"), 1)
        self.assertLessEqual(len(card.splitlines()), 5)

    def test_only_once_more_and_not_on_the_same_day(self):
        self.ledger(again=1)
        self.assertEqual(self.run_day(), [])
        with retitle.connect(self.db) as conn:
            conn.execute("UPDATE listing_retitles SET again=0, day=?", (auto.local_day(NOW),))
        self.assertEqual(self.run_day(), [])
        self.client.update_product.assert_not_called()

    def test_a_good_name_is_never_renamed_again(self):
        self.remote = {"p31": dict(self.remote["p31"], name="Pet Care Expense Tracker Spreadsheet for Pet Owners")}
        self.ledger()
        self.assertEqual(self.run_day(), [])
        self.client.update_product.assert_not_called()

    def test_daily_cap_counts_other_changes(self):
        self.ledger()
        import listing_repairs
        with listing_repairs.connect(self.db) as conn:
            for n in range(2):
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state) VALUES(?,?,?,'done')",
                             (f"k{n}", f"other{n}", auto.local_day(NOW)))
        self.assertEqual(len(self.run_day()), 1)


if __name__ == "__main__":
    unittest.main()
