"""Q2-D-1: one 'Goes well with' line per listing, to a real live product or bundle that the latest public store
check shows on the store page. Hidden / unlisted / deleted products are never linked; a line to a product that
became hidden moves or goes; no fresh check -> no change; the truth gate and truth repairs keep working."""
import copy
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import file_facts
import gumroad_autolist as auto
import listing_crosssell as cross
import listing_repairs as repairs
import listing_truth
import public_store
from tests import p2_live25

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)
BUNDLE_MEMBERS = {165: {12, 17, 31, 37}, 167: {16, 22, 39}}
NO_RELATIVE = {"p90", "p203"}   # resume pack #90 / kids reading log: no visible product of their kind


class CrossSell(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.remote = {p["id"]: p for p in p2_live25.live_products()}
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        self.visible = set(p2_live25.visible_ids())
        self.check(NOW)
        self.client = mock.Mock()
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = lambda pid, **fields: self.remote[pid].update(fields)

    def check(self, when):
        hidden = [{"id": pid} for pid in self.remote if pid not in self.visible]
        auto.put(public_store.STATE_KEY, {"api": len(self.remote), "public": len(self.visible), "hidden": hidden,
                                          "day": auto.local_day(when)}, self.db)

    def run_days(self, start, n):
        changed = []
        for d in range(start, start + n):
            self.check(NOW + dt.timedelta(days=d))      # the daily public store check
            today = cross.run(self.client, list(self.remote.values()), self.db, self.root, NOW + dt.timedelta(days=d))
            self.assertLessEqual(len(today), 3)
            changed += today
        return changed

    def targets(self):
        by_url = {p["short_url"]: pid for pid, p in self.remote.items()}
        out = {}
        for pid, p in self.remote.items():
            self.assertLessEqual(p["description"].count("Goes well with:"), 1, pid)   # never two lines
            found = cross.current(p["description"])
            out[pid] = by_url.get(found[0]) if found else None
        return out

    def test_every_listing_one_line_only_to_visible_products(self):
        self.run_days(0, 12)
        targets = self.targets()
        # every listing with a related visible product got its line; NO_RELATIVE -> no line, never a random one
        self.assertEqual({pid for pid, t in targets.items() if t is None}, NO_RELATIVE)
        for pid, target in targets.items():
            if pid in NO_RELATIVE:
                continue
            self.assertIn(target, self.visible, pid)                                    # visible only
            self.assertNotEqual(target, pid)
            line = cross.current(self.remote[pid]["description"])
            self.assertEqual(line[1], self.remote[target]["name"])                      # its real live title
        for bundle, members in BUNDLE_MEMBERS.items():
            self.assertNotIn(int(targets[f"p{bundle}"][1:]), members)                   # never its own member
            for m in members:
                if f"p{m}" != targets[f"p{bundle}"]:
                    self.assertEqual(targets[f"p{m}"], f"p{bundle}", m)                 # a member -> its bundle
        self.assertEqual(self.run_days(12, 2), [])                                      # stable: no rewrites

    def test_hidden_or_unlisted_target_is_never_linked_and_old_lines_move(self):
        self.run_days(0, 12)
        self.visible.discard("p165")                                                    # bundle hidden today
        self.remote["p36"]["published"] = False                                         # unlisted
        self.visible.discard("p36")
        self.run_days(12, 12)
        targets = {pid: t for pid, t in self.targets().items() if self.remote[pid]["published"]}   # live pages
        self.assertNotIn("p165", targets.values())
        self.assertNotIn("p36", targets.values())
        for pid, target in targets.items():
            if target is not None:
                self.assertIn(target, self.visible)
                self.assertTrue(self.remote[target]["published"])

    def test_no_fresh_public_check_no_change(self):
        self.check(NOW - dt.timedelta(days=4))
        self.assertEqual(cross.run(self.client, list(self.remote.values()), self.db, self.root, NOW), [])
        auto.put(public_store.STATE_KEY, {}, self.db)
        self.assertEqual(cross.run(self.client, list(self.remote.values()), self.db, self.root, NOW), [])
        self.check(NOW)
        auto.put("enabled", False, self.db)
        self.assertEqual(cross.run(self.client, list(self.remote.values()), self.db, self.root, NOW), [])

    def test_truth_gate_ignores_the_line_and_repairs_keep_it(self):
        packs = p2_live25.make_all(self.root)
        self.run_days(0, 12)
        p = self.remote["p31"]
        facts = file_facts.read(packs[31])
        peers = [o for o in self.remote.values() if o["id"] != "p31"]
        self.assertEqual(listing_truth.check(p["name"], p["description"], facts, peers),
                         listing_truth.check(p["name"], cross.strip(p["description"]), facts, peers))
        fields, _reasons, _note = repairs.truth_plan_full(p, packs[31], list(self.remote.values()))
        if "description" in fields:
            self.assertEqual(cross.current(fields["description"]), cross.current(p["description"]))

    def test_writes_only_description_and_read_back(self):
        self.run_days(0, 2)
        for call in self.client.update_listing.call_args_list:
            self.assertEqual(set(call.kwargs), {"description"})
        self.client.get_product.side_effect = lambda pid: dict(copy.deepcopy(self.remote[pid]), description="x")
        self.assertLessEqual(len(self.run_days(2, 1)), 0)   # read-back mismatch -> stop, nothing counted


if __name__ == "__main__":
    unittest.main()
