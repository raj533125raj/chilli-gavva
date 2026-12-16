"""P2-A-2: the EXISTING guarded repair queue (listing_repairs.run) finishes all 25 live listings.
Faked clock, fake Gumroad API: store-page products first, 3 products a day (cap unchanged), every write read back,
price / files / URL / publish state never change, and the evening line ends at 'Listings truth fix: 25/25 ✅'."""
import copy
import datetime as dt
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_api  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_live_check as live_check  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import p2_live25  # noqa: E402
import public_store  # noqa: E402

NOW = dt.datetime(2026, 12, 17, 7, tzinfo=dt.timezone.utc)


class TwentyFiveTrue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.packs = p2_live25.make_all(self.root)
        self.remote = {p["id"]: p for p in p2_live25.live_products()}
        for p in self.remote.values():   # pictures / tags / category already fine: the text is under test
            p.update(covers=[dict(url=f"https://example.com/{p['id']}-{i}.png", type="image") for i in range(4)],
                     thumbnail_url="https://example.com/t.jpg", tags=["tracker"], taxonomy_id="1", category="x",
                     custom_summary="One line.")
        with auto.connect(self.db) as conn:
            for p in self.remote.values():
                aid = int(p["id"][1:])
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (aid, 1, "2026-12-01", "listed", p["id"], p["short_url"], "sheets", p["name"]))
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

    def day(self, n):
        return NOW + dt.timedelta(days=n)

    def gate(self):
        return live_check.failures(list(self.remote.values()), lambda p: self.packs[int(p["id"][1:])])

    def test_queue_finishes_25_of_25_store_page_first(self):
        before = copy.deepcopy(self.remote)
        order, lines = [], []
        for n in range(10):
            fixed = repairs.run(self.db, self.root, self.day(n), self.client)
            self.assertLessEqual(len(fixed), 3)                          # cap unchanged
            order += fixed
            lines.append(repairs.truth_evening_line(self.db, self.day(n)))
        visible = p2_live25.visible_ids()
        first = list(dict.fromkeys(order))                               # a bundle is written again after members
        self.assertEqual(set(first[:len(visible)]), visible)             # every store-page product before any other
        self.assertEqual(lines[0], "3 listings sari chesanu; Listings truth fix: 7/25 (/fixes)")
        # the robot alone: 24/25. pack-110 ("Income" is a word the robot never writes in a title) waits for the
        # owner as ONE /todo title item, never as a stuck queue.
        self.assertEqual(lines[-1], "Listings truth fix: 24/25 (/fixes)")
        todo = {i["aid"]: i for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "title"}
        self.assertEqual(set(todo), {110})
        self.assertIn("Freelancer Income Log Spreadsheet for Small Online Shops", todo[110]["click"])
        left = {r["id"]: r["reason"] for r in repairs.truth_progress(self.db)["left"]}
        self.assertEqual(left, {"p110": "title: owner /todo lo (Gumroad lo peru marchandi)"})
        # the owner renames both on Gumroad (the /todo clicks); the next guarded run confirms 25/25 once
        self.remote["p110"]["name"] = "Freelancer Income Log Spreadsheet for Small Online Shops"
        repairs.run(self.db, self.root, self.day(10), self.client)
        for pid in ("p12", "p13", "p16", "p31", "p35", "p36", "p37", "p39", "p56", "p58", "p90", "p165", "p167"):
            self.assertLessEqual(len(self.remote[pid]["name"]), 60, pid)   # P2-B-1: short gated titles won
        self.assertIn("Listings truth fix: 25/25 ✅", repairs.truth_evening_line(self.db, self.day(10)))
        repairs.run(self.db, self.root, self.day(11), self.client)
        self.assertEqual(repairs.truth_evening_line(self.db, self.day(11)), "")   # said once, then quiet
        self.assertEqual(repairs.open_title_items(self.db), set())       # the two /todo items closed themselves
        self.assertEqual(self.gate(), [])                                # the gate agrees: all 25 pass
        for pid, p in self.remote.items():
            self.assertEqual(repairs.invariant(p), repairs.invariant(before[pid]), pid)   # price, files, URL
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags"})
        writes = [c.args[0] for c in self.client.update_listing.call_args_list]
        self.assertEqual(len(writes) - len(set(writes)), 2)              # only the 2 bundles twice (member renames)
        self.assertEqual(sorted(w for w in writes if writes.count(w) > 1), ["p165", "p165", "p167", "p167"])
        self.client.delete.assert_not_called()
        self.client.disable.assert_not_called()

    def test_bundle_keeps_its_list_and_links(self):
        for n in range(10):
            repairs.run(self.db, self.root, self.day(n), self.client)
        text = self.remote["p165"]["description"]
        for member in (12, 17, 31, 37):
            self.assertIn(f"{self.remote[f'p{member}']['name']} - single pack page: "
                          f"https://example.gumroad.com/l/pack-{member}", text)

    def test_taken_title_does_not_stop_the_queue(self):
        import gumroad_retitle
        real = gumroad_retitle.require_unique

        def refuse_p30(title, client, db_path=None, exclude_product=None, exclude_aid=None):
            if exclude_product == "p30":
                raise gumroad_api.APIError("Title vere live listing laga undi; kotha specific title kavali")
            return real(title, client, db_path, exclude_product, exclude_aid)
        with mock.patch("gumroad_retitle.require_unique", side_effect=refuse_p30):
            fixed = [pid for n in range(10) for pid in repairs.run(self.db, self.root, self.day(n), self.client)]
        self.assertIn("p30", fixed)                                      # its text was still fixed
        self.assertTrue({"p32", "p56", "p58", "p89"} <= set(fixed))      # and the products after it too
        self.assertIn(30, repairs.open_title_items(self.db))

    def test_store_ignores_a_write_then_the_queue_stops_that_day(self):
        self.client.update_listing.side_effect = lambda pid, **fields: None
        self.assertEqual(repairs.run(self.db, self.root, self.day(0), self.client), [])
        self.assertEqual(self.client.update_listing.call_count, 1)       # read-back failed: no second write
        self.assertIn(self.client.update_listing.call_args.args[0], p2_live25.visible_ids())

    def test_switch_off_no_reads_no_writes(self):
        auto.put("owner_off", True, self.db)
        self.assertEqual(repairs.run(self.db, self.root, self.day(0), self.client), [])
        self.client.list_products.assert_not_called()
        self.client.update_listing.assert_not_called()


if __name__ == "__main__":
    unittest.main()
