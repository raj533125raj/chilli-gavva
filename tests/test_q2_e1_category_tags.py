"""Q2-E-1: every live listing gets an official Gumroad category that fits its real files and 5-10 honest tags
(every word from the files); wrong categories (no word in common with the pack) and unbacked tags are replaced
through the existing guarded repair (switch, 3 a day, read-back); a pack with no fitting official category is one
owner /todo item, never a random category."""
import copy
import datetime as dt
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import file_facts
import gumroad_autolist as auto
import listing_discovery
import listing_repairs as repairs
import public_store
from tests import p2_live25

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
CATEGORIES = [dict(id=41, path="business/spreadsheets"), dict(id=44, path="finance/personal-finance/budget"),
              dict(id=43, path="career/resume"), dict(id=45, path="education/planners"),
              dict(id=46, path="music/sheet-music")]
JUNK_TAGS = ["best", "fitness", "make money fast", "tracker"]   # 'tracker' is backed for most packs


class CategoryTags(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.packs = p2_live25.make_all(self.root)
        self.remote = {p["id"]: p for p in p2_live25.live_products()}
        for p in self.remote.values():
            p.update(covers=[dict(url=f"https://example.com/{p['id']}-{i}.png", type="image") for i in range(4)],
                     thumbnail_url="https://example.com/t.jpg", custom_summary="One line.",
                     tags=list(JUNK_TAGS), taxonomy_id=46, category="music/sheet-music")   # wrong for every pack
        with auto.connect(self.db) as conn:
            for p in self.remote.values():
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (int(p["id"][1:]), 1, "2026-12-01", "listed", p["id"], p["short_url"], "sheets", p["name"]))
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        hidden = [{"id": pid} for pid in self.remote if pid not in p2_live25.visible_ids()]
        auto.put(public_store.STATE_KEY, {"api": len(self.remote), "hidden": hidden}, self.db)
        paths = {c["id"]: c["path"] for c in CATEGORIES}

        def update(pid, **fields):
            if "taxonomy_id" in fields:
                fields = dict(fields, category=paths[fields["taxonomy_id"]])
            self.remote[pid].update(fields)
        self.client = mock.Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = update
        self.client.list_categories.return_value = copy.deepcopy(CATEGORIES)
        patcher = mock.patch("listing_builder.build", side_effect=ValueError("not built in test"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def subject(self, aid):
        return SimpleNamespace(pack=self.packs[aid], taxonomy_id="")

    def test_wrong_category_rule_is_conservative(self):
        p = copy.deepcopy(self.remote["p12"])
        self.assertTrue(listing_discovery.wrong_category(p, self.subject(12), CATEGORIES))       # music for debt
        p.update(taxonomy_id=44, category="finance/personal-finance/budget")
        self.assertFalse(listing_discovery.wrong_category(p, self.subject(12), CATEGORIES))
        p.update(taxonomy_id=41, category="business/spreadsheets")                               # near fit stays
        self.assertFalse(listing_discovery.wrong_category(p, self.subject(12), CATEGORIES))
        p.update(taxonomy_id=99, category="gone/old")                                            # not official
        self.assertTrue(listing_discovery.wrong_category(p, self.subject(12), CATEGORIES))
        p.pop("taxonomy_id")
        self.assertTrue(listing_discovery.wrong_category(p, self.subject(12), CATEGORIES))

    def test_tag_backed(self):
        facts = file_facts.read(self.packs[12])
        self.assertTrue(file_facts.tag_backed("debt payoff", facts))
        self.assertTrue(file_facts.tag_backed("spreadsheet", facts))
        self.assertFalse(file_facts.tag_backed("printable pdf", facts))       # no PDF in this pack
        self.assertFalse(file_facts.tag_backed("fitness", facts))

    def test_all_listings_fixed_three_a_day(self):
        before = copy.deepcopy(self.remote)
        for n in range(14):
            self.assertLessEqual(len(repairs.run(self.db, self.root, NOW + dt.timedelta(days=n), self.client)), 3)
        ids = {c["id"] for c in CATEGORIES}
        todo = {i["aid"] for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "category"}
        for pid, p in self.remote.items():
            aid = int(pid[1:])
            facts = file_facts.read(self.packs[aid])
            tags = p["tags"]
            self.assertTrue(5 <= len(tags) <= 10 or len(tags) == len(file_facts.honest_tags(facts)), (pid, tags))
            self.assertTrue(all(file_facts.tag_backed(t, facts) for t in tags), (pid, tags))
            self.assertFalse({"best", "fitness", "make money fast"} & set(tags))
            if aid in todo:
                continue
            self.assertIn(p["taxonomy_id"], ids)
            self.assertNotEqual(p["category"], "music/sheet-music", pid)
            self.assertFalse(listing_discovery.wrong_category(p, self.subject(aid), CATEGORIES), pid)
            self.assertEqual(repairs.invariant(p), repairs.invariant(before[pid]))
        self.assertTrue(todo <= {int(pid[1:]) for pid in self.remote})
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags", "taxonomy_id"})


if __name__ == "__main__":
    unittest.main()
