"""Q2-C-1: title round 2 on the live store, judged by REAL views (pack_numbers running totals, never guessed).
Truth repairs first; then one gated challenger per product with known views; after 7 days fewer views/day (or
fewer sales) -> the OLD title goes back, more -> the challenger stays; no views -> never entered; the owner's own
rename during a trial is never overwritten; no keyword stuffing; shared 3-a-day cap; name-only writes, read back."""
import copy
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import file_facts
import gumroad_api
import gumroad_autolist as auto
import listing_repairs as repairs
import listing_truth
import public_store
import title_options
import title_round2
from marketing import pack_numbers
from tests import p2_live25

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)


class RoundTwo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = cls.tmp.name
        cls.packs = p2_live25.make_all(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.dbdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dbdir.cleanup)
        self.db = os.path.join(self.dbdir.name, "robot.db")
        self.remote = {p["id"]: p for p in p2_live25.live_products()}
        for p in self.remote.values():
            p.update(covers=[dict(url=f"https://example.com/{p['id']}-{i}.png", type="image") for i in range(4)],
                     thumbnail_url="https://example.com/t.jpg", tags=["a", "b", "c", "d", "e"], taxonomy_id="1",
                     category="x", custom_summary="One line.")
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
        self.client.list_categories.side_effect = gumroad_api.APIError("off")
        patcher = mock.patch("listing_builder.build", side_effect=ValueError("not built in test"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repair_until_quiet()

    def day(self, n):
        return NOW + dt.timedelta(days=n)

    def run_day(self, n):
        return repairs.run(self.db, self.root, self.day(n), self.client)

    def repair_until_quiet(self):
        for n in range(12):
            self.run_day(n)

    def views(self, aid, start, per_day, days, base=0):
        """Real-like Gumroad running view totals, one per day."""
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for i in range(days + 1):
                day = (self.day(start) + dt.timedelta(days=i)).date().isoformat()
                conn.execute("INSERT OR REPLACE INTO pack_numbers(aid, day, views, sales) VALUES(?,?,?,0)",
                             (aid, day, base + per_day * i))
        return base + per_day * days

    def names(self):
        return {int(pid[1:]): p["name"] for pid, p in self.remote.items()}

    def test_stuffing_rule(self):
        self.assertEqual(title_round2.stuffing("SaaS Subscription Revenue Tracker (Excel)"), [])
        self.assertTrue(title_round2.stuffing("Budget Tracker Budget Planner Budget Sheet"))
        self.assertTrue(title_round2.stuffing("Rent, Bills, Budget, Planner, Tracker"))
        self.assertTrue(title_round2.stuffing("Student Rent Tracker for Student Rent Bills"))
        self.assertTrue(title_round2.stuffing("One Two Three Four Five Six Seven Eight Nine Ten"))

    def test_no_views_no_tournament(self):
        before = self.names()
        self.assertEqual(title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(30)), [])
        self.assertEqual(self.names(), before)

    def test_loser_gets_old_title_back_winner_stays(self):
        start = 30
        end36 = self.views(36, start - 7, 10, 7)               # 10 views/day before
        end35 = self.views(35, start - 7, 10, 7)
        self.views(12, start - 7, 1, 7)                         # real views, but too few to compare
        old = self.names()
        started = [pid for pid, what in title_round2.run(self.client, list(self.remote.values()), self.db, self.root,
                                                          self.day(start)) if what == "start"]
        self.assertEqual(sorted(started), ["p35", "p36"])
        trial = self.names()
        for aid in (36, 35):
            self.assertNotEqual(trial[aid], old[aid])
            self.assertIn(trial[aid], title_options.options(aid))
            self.assertEqual(title_round2.stuffing(trial[aid]), [])
            facts = file_facts.read(self.packs[aid])
            peers = [p for p in self.remote.values() if p["id"] != f"p{aid}"]
            self.assertEqual(listing_truth.check(trial[aid], self.remote[f"p{aid}"]["description"], facts, peers), [])
        self.assertEqual(trial[12], old[12])
        # trial week: 36 drops to 4 views/day (loses), 35 rises to 15 views/day (wins)
        self.views(36, start, 4, 8, base=end36)
        self.views(35, start, 15, 8, base=end35)
        self.assertEqual(title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(start + 3)), [])
        result = dict(title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(start + 7)))
        self.assertEqual((result["p36"], result["p35"]), ("lose", "win"))
        final = self.names()
        self.assertEqual(final[36], old[36])                   # loser keeps the old title
        self.assertEqual(final[35], trial[35])                 # winner stays
        rows = {r["aid"]: r for r in title_round2.report(self.db)}
        self.assertEqual((rows[36]["state"], rows[35]["state"]), ("reverted", "won"))
        self.assertAlmostEqual(rows[36]["before_vpd"], 10)
        self.assertAlmostEqual(rows[35]["after_vpd"], 15)
        for call in self.client.update_listing.call_args_list[-3:]:
            self.assertEqual(set(call.kwargs), {"name"})
        # never a second round for the same product
        self.assertFalse([w for _p, w in title_round2.run(self.client, list(self.remote.values()), self.db, self.root,
                                                           self.day(start + 30)) if _p in ("p36", "p35")])

    def test_owner_rename_during_trial_is_kept_and_unknown_views_revert(self):
        start = 30
        end36 = self.views(36, start - 7, 10, 7)
        self.views(35, start - 7, 10, 7)
        old = self.names()
        title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(start))
        self.remote["p36"]["name"] = "SaaS Revenue Tracker Workbook"     # the owner's own rename
        self.views(36, start, 2, 8, base=end36)
        title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(start + 7))
        self.assertEqual(self.remote["p36"]["name"], "SaaS Revenue Tracker Workbook")
        # 35: no views after the trial -> waits up to 7 more days, then the old title (no proof the new one helps)
        self.assertEqual(title_round2.run(self.client, list(self.remote.values()), self.db, self.root,
                                          self.day(start + 8)), [])
        title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(start + 14))
        self.assertEqual(self.names()[35], old[35])

    def test_cap_shared_with_repairs_and_switch_off(self):
        for aid in (12, 13, 15, 16, 36, 35):
            self.views(aid, 23, 10, 7)
        started = title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(30))
        self.assertLessEqual(len(started), 3)
        auto.put("enabled", False, self.db)
        self.assertEqual(title_round2.run(self.client, list(self.remote.values()), self.db, self.root, self.day(31)), [])


if __name__ == "__main__":
    unittest.main()
