"""Q2-B-1: the 6 bad listings (36, 37, 39, 110, 165, 167) as they were live on 17 Dec, fixed by the EXISTING guarded
repair queue (switch, 3 a day, read-back): titles from the real files (title options gate + truth gate), summary as
a copy-ready true sentence for the owner (the API cannot set it), 5-10 honest tags from the files. #110's only true
titles use 'Income' (a word the robot never writes in a title) -> one owner /todo title item, never a junk title."""
import copy
import datetime as dt
import os
import re
import tempfile
import unittest
from unittest import mock

import claim_check
import file_facts
import gumroad_api
import gumroad_autolist as auto
import listing_repairs as repairs
import listing_truth
import public_store
import title_options
from tests import p2_live25

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
SIX = {36, 37, 39, 110, 165, 167}
LIVE_17_DEC = {39: "College Student Rent Utilities Kit with College Rent Tracker"}   # changed since 16 Dec
EXPECTED = {
    36: "SaaS Revenue Tracker Spreadsheet for Managers",
    37: "Hobby Musician Gear Budget Spreadsheet Template",
    39: "College Student Rent and Bills Tracker Spreadsheet",
    165: "Budget Bundle: 4 Spreadsheets for Debt, Home, Pet and Gear",
    167: "Student Bundle: Textbook, Planner and Rent Trackers",
}
FORMAT_AND_BUNDLE = {"spreadsheet", "printable", "pdf", "bundle", "document", "template", "google", "sheets"}


class SixListings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.packs = p2_live25.make_all(self.root)
        self.remote = {p["id"]: p for p in p2_live25.live_products()}   # all 25 live (bundles name their members)
        for aid, name in LIVE_17_DEC.items():
            self.remote[f"p{aid}"]["name"] = name
        for p in self.remote.values():
            p.update(covers=[dict(url=f"https://example.com/{p['id']}.png", type="image")],
                     thumbnail_url="https://example.com/t.jpg")
        with auto.connect(self.db) as conn:
            for p in self.remote.values():
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (int(p["id"][1:]), 1, "2026-12-01", "listed", p["id"], p["short_url"], "sheets", p["name"]))
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        hidden = [{"id": pid} for pid in self.remote if pid not in p2_live25.visible_ids()]
        auto.put(public_store.STATE_KEY, {"api": len(self.remote), "hidden": hidden}, self.db)
        self.client = mock.Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = lambda pid, **fields: self.remote[pid].update(fields)
        self.client.list_categories.side_effect = gumroad_api.APIError("categories off in test")
        patcher = mock.patch("listing_builder.build", side_effect=ValueError("not built in test"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.before = copy.deepcopy(self.remote)
        self.days = [repairs.run(self.db, self.root, NOW + dt.timedelta(days=n), self.client) for n in range(4)]

    def facts(self, aid):
        return file_facts.read(self.packs[aid])

    def test_three_a_day_all_six_within_the_store_page_days(self):
        self.assertTrue(all(len(d) <= 3 for d in self.days))                  # cap unchanged
        # S1-D: 57 and 58 (promises nobody keeps) are repaired first, so the six are ready one day later: days 1-4
        first = {int(pid[1:]) for d in self.days[:4] for pid in d}
        self.assertLessEqual(SIX, first)
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags"})
        for pid, p in self.remote.items():
            self.assertEqual(repairs.invariant(p), repairs.invariant(self.before[pid]))   # price, files, URL, published
        self.client.delete.assert_not_called()

    def test_titles_from_the_files_pass_truth_and_title_gates(self):
        # S1-C-1: bundle members get natural names on days 4 to 6; each bundle's item list follows the day after.
        for n in range(4, 8):
            self.assertLessEqual(len(repairs.run(self.db, self.root, NOW + dt.timedelta(days=n), self.client)), 3)
        for aid, title in EXPECTED.items():
            p = self.remote[f"p{aid}"]
            self.assertEqual(p["name"], title, aid)
            peers = [o for o in self.remote.values() if o["id"] != p["id"]]
            self.assertEqual(title_options.reasons(p["name"], self.facts(aid), [o["name"] for o in peers]), [], aid)
            self.assertEqual(listing_truth.check(p["name"], p["description"], self.facts(aid), peers), [], aid)
            text = re.sub(r"<[^>]+>", " ", p["description"])
            self.assertEqual(claim_check.check(text, self.facts(aid))[1], [], aid)   # no claim the files do not back

    def test_110_gets_a_file_backed_title_without_the_unsafe_word(self):   # S1-C-1
        name = self.remote["p110"]["name"]
        self.assertEqual(name, "Freelancer Payments Received Log Spreadsheet")
        self.assertEqual(title_options.reasons(name, self.facts(110)), [])
        titles = [i for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "title"]
        self.assertNotIn(110, [i["aid"] for i in titles])
        self.assertTrue(SIX - {110} <= {int(pid[1:]) for d in self.days for pid in d})

    def test_owner_title_with_only_a_safety_word_is_never_overwritten(self):
        p = copy.deepcopy(self.remote["p110"])
        p["name"] = "Freelancer Income Log Spreadsheet for Small Online Shops"   # the owner's own rename
        fields, _reasons, _note = repairs.truth_plan_full(p, self.packs[110], list(self.remote.values()))
        self.assertNotIn("name", fields)

    def test_honest_tags_five_to_ten_every_word_from_the_files(self):
        for aid in SIX:
            tags = self.remote[f"p{aid}"]["tags"]
            self.assertTrue(5 <= len(tags) <= 10, (aid, tags))
            evidence = file_facts.evidence_text(self.facts(aid))
            for tag in tags:
                for word in tag.split():
                    self.assertTrue(word in evidence or word in FORMAT_AND_BUNDLE, (aid, tag))

    def test_summary_click_holds_a_true_sentence(self):
        items = {i["aid"]: i for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "summary"}
        self.assertLessEqual(SIX, set(items))
        for aid in SIX:
            line = repairs.true_summary(self.packs[aid])
            self.assertTrue(line and len(line) <= 200, aid)
            self.assertIn(f'"{line}"', items[aid]["click"])
            self.assertEqual(claim_check.check(line, self.facts(aid))[1], [])


if __name__ == "__main__":
    unittest.main()
