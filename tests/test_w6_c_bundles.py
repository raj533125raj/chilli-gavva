"""W6-C-1: a bundle lists each pack by its CURRENT live title, promises 'own folder inside the ZIP' only when the
ZIP has one folder per pack, and a member retitle queues the bundle text for a guarded, read-back repair."""
import datetime as dt
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import gumroad_bundles as bundles  # noqa: E402
import gumroad_retitle  # noqa: E402
import guardrails  # noqa: E402
import listing_repairs  # noqa: E402
import tg_listed  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
BUNDLE_AID = 500
MEMBERS = [SimpleNamespace(aid=1, name="Invoice Sheet"), SimpleNamespace(aid=2, name="Rate Card"),
           SimpleNamespace(aid=3, name="Client Tracker")]
LINKS = {1: "https://ex.gumroad.com/l/a1", 2: "https://ex.gumroad.com/l/a2", 3: "https://ex.gumroad.com/l/a3"}


class FakeClient:
    def __init__(self, description):
        self.description = description
        self.updates = []

    def update_listing(self, pid, **fields):
        self.updates.append((pid, fields))
        self.description = fields["description"]

    def get_product(self, pid):
        return {"id": pid, "description": self.description}


class BundleText(unittest.TestCase):
    def test_zip_has_pack_folders_only_when_every_pack_has_its_folder(self):
        good = [("1-a/x.pdf", b"1"), ("2-b/y.xlsx", b"2")]
        self.assertTrue(bundles.zip_has_pack_folders(good, ["1-a", "2-b"]))
        self.assertFalse(bundles.zip_has_pack_folders([("x.pdf", b"1"), ("2-b/y.xlsx", b"2")], ["1-a", "2-b"]))
        self.assertFalse(bundles.zip_has_pack_folders(good, ["1-a", "2-b", "3-c"]))   # pack 3 has no files
        self.assertFalse(bundles.zip_has_pack_folders([], ["1-a"]))

    def test_items_use_live_titles_and_folder_promise_only_when_true(self):
        text = bundles.description_text("Freelancer", MEMBERS, LINKS, titles={1: "Invoice Tracker Live"},
                                        folders_ok=True)
        self.assertIn("1. Invoice Tracker Live - single pack page: " + LINKS[1], text)
        self.assertIn("2. Rate Card - single pack page: " + LINKS[2], text)     # no retitle: its own name
        self.assertIn("in its own folder inside the ZIP", text)
        plain = bundles.description_text("Freelancer", MEMBERS, LINKS, titles={}, folders_ok=False)
        self.assertNotIn("own folder", plain)

    def test_live_titles_are_the_confirmed_retitles_only(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(db).close()
        with gumroad_retitle.connect(db) as conn:
            conn.execute("INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state) "
                         "VALUES('11',1,'2026-12-16','Old','Invoice Tracker Live','d','u','done')")
            conn.execute("INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state) "
                         "VALUES('12',2,'2026-12-16','Old2','Not Yet','d','u','reserved')")
        self.assertEqual(bundles.live_titles(db), {1: "Invoice Tracker Live"})


class QueueAndRepair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        with auto.connect(self.db) as conn:
            bundles.schema(conn)
            conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) "
                         "VALUES('freelancer',?,'[1,2,3]',900,600,'')", (BUNDLE_AID,))
        patches = [mock.patch.object(auto, "enabled", return_value=True),
                   mock.patch.object(guardrails, "automation_allowed", return_value=True),
                   mock.patch.object(tg_listed, "get_listed",
                                     side_effect=lambda aid, db=None: {"url": LINKS_BUNDLE} if aid == BUNDLE_AID else None)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def live(self, description_of_bundle):
        product = {"id": "900", "name": "Bundle", "short_url": LINKS_BUNDLE, "description": description_of_bundle}
        return mock.patch.object(gumroad_retitle, "live_products", return_value=[product])

    def test_retitle_of_a_member_queues_its_bundle_only(self):
        self.assertEqual(bundles.queue_member_change(2, self.db, NOW), [BUNDLE_AID])
        self.assertEqual(bundles.queue_member_change(9, self.db, NOW), [])
        self.assertEqual(bundles.queued_bundles(self.db), [BUNDLE_AID])

    def test_queued_text_is_written_once_and_read_back(self):
        bundles.queue_member_change(2, self.db, NOW)
        client = FakeClient("old text")
        with self.live("old text"), mock.patch.object(bundles, "rebuild",
                                                     return_value=SimpleNamespace(description="NEW TEXT")):
            self.assertEqual(bundles.repair_queued(client, self.db, None, NOW), [BUNDLE_AID])
            self.assertEqual(client.updates, [("900", {"description": "NEW TEXT"})])
            self.assertEqual(bundles.queued_bundles(self.db), [])
            self.assertEqual(bundles.repair_queued(client, self.db, None, NOW), [])   # nothing queued: no write
        self.assertEqual(len(client.updates), 1)

    def test_text_already_live_is_marked_done_without_a_write(self):
        bundles.queue_member_change(2, self.db, NOW)
        client = FakeClient("SAME")
        with self.live("SAME"), mock.patch.object(bundles, "rebuild", return_value=SimpleNamespace(description="SAME")):
            self.assertEqual(bundles.repair_queued(client, self.db, None, NOW), [])
        self.assertEqual(client.updates, [])
        self.assertEqual(bundles.queued_bundles(self.db), [])

    def test_daily_cap_of_three_store_changes_is_kept(self):
        bundles.queue_member_change(2, self.db, NOW)
        with listing_repairs.connect(self.db) as conn:
            for n in range(3):
                conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) "
                             "VALUES(?,?,?,?,?)", (f"k{n}", f"other{n}", "2026-12-16", "done", "{}"))
        client = FakeClient("old")
        with self.live("old"), mock.patch.object(bundles, "rebuild", return_value=SimpleNamespace(description="NEW")):
            self.assertEqual(bundles.repair_queued(client, self.db, None, NOW), [])
        self.assertEqual(client.updates, [])
        self.assertEqual(bundles.queued_bundles(self.db), [BUNDLE_AID])   # still waiting for tomorrow

    def test_switch_off_writes_nothing(self):
        bundles.queue_member_change(2, self.db, NOW)
        client = FakeClient("old")
        with mock.patch.object(auto, "enabled", return_value=False), self.live("old"):
            self.assertEqual(bundles.repair_queued(client, self.db, None, NOW), [])
        self.assertEqual(client.updates, [])


LINKS_BUNDLE = "https://ex.gumroad.com/l/bundle500"

if __name__ == "__main__":
    unittest.main()
