"""CTE-1 / CTE-2: live listings that fail TB/TC/TD/TF are rewritten from the real files through the EXISTING
guarded repair path (listing_repairs.run): owner switch, robot pause, 3 products a day (shared ledger),
read-back, price / files / publish state / URL never changed, ambiguous failures not retried.
Fake Gumroad API with all 12 live-like packs."""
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

import file_facts  # noqa: E402
import gumroad_api  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import listing_truth  # noqa: E402
import truth_packs  # noqa: E402

NOW = dt.datetime(2026, 12, 9, 7, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


class LiveTruthRepair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.db = os.path.join(tmp.name, "robot.db")
        self.packs = truth_packs.make_all(self.root)
        self.remote = {p["id"]: p for p in truth_packs.live_products()}
        for p in self.remote.values():   # images already fine: only the text is under test here
            p.update(covers=[dict(url=f"https://example.com/{p['id']}-{i}.png", type="image") for i in range(4)],
                     thumbnail_url="https://example.com/t.jpg", tags=["tracker"], taxonomy_id="1", category="x")
        with auto.connect(self.db) as conn:
            for p in self.remote.values():
                aid = int(p["id"][1:])
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)",
                             (aid, 1, "2026-12-01", "listed", p["id"], p["short_url"], "sheets", p["name"]))
        auto.put("enabled", True, self.db)
        auto.put("probe", dict(ok=True), self.db)
        self.client = mock.Mock()
        self.client.list_products.side_effect = lambda: copy.deepcopy(list(self.remote.values()))
        self.client.get_product.side_effect = lambda pid: copy.deepcopy(self.remote[pid])
        self.client.update_listing.side_effect = lambda pid, **fields: self.remote[pid].update(fields)
        self.client.list_categories.side_effect = gumroad_api.APIError("categories off in test")
        # The full listing build needs covers / profiles; the truth fix needs only the real files.
        patcher = mock.patch("listing_builder.build", side_effect=ValueError("not built in test"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_day(self, days=0):
        return repairs.run(self.db, self.root, NOW + dt.timedelta(days=days), self.client)

    def facts(self, pid):
        return file_facts.read(self.packs[int(pid[1:])])

    def test_twelve_packs_fixed_three_a_day_and_everything_else_kept(self):
        before = copy.deepcopy(self.remote)
        fixed = []
        for day in range(5):
            today = self.run_day(day)
            self.assertLessEqual(len(today), 3)
            fixed += today
        # X26-M: p62's title stays, while its sparse truthful description now
        # gains the actual file details and FAQs required for every live listing.
        self.assertEqual(self.remote["p62"]["name"], before["p62"]["name"])
        self.assertIn('WHAT YOU GET', self.remote["p62"]["description"])
        self.assertGreaterEqual(self.remote["p62"]["description"].count('Q:'), 3)
        for name in self.facts('p62')['buyer_files']:
            self.assertIn(name, self.remote["p62"]["description"])
        self.assertGreaterEqual(len(self.remote["p62"]["tags"]), 3)
        self.assertEqual(len(fixed), 12)
        for pid, p in self.remote.items():
            self.assertEqual(repairs.invariant(p), repairs.invariant(before[pid]))   # price, files, URL, published
            peers = [o for o in self.remote.values() if o["id"] != pid]
            self.assertEqual(listing_truth.check(p["name"], p["description"], self.facts(pid), peers), [], pid)
        self.assertNotIn("Families", self.remote["p31"]["name"])
        self.assertNotIn("social media", self.remote["p57"]["description"].lower())
        self.assertNotIn("refund", self.remote["p57"]["description"].lower())
        for call in self.client.update_listing.call_args_list:
            self.assertLessEqual(set(call.kwargs), {"name", "description", "tags"})
        self.client.delete.assert_not_called()
        self.client.disable.assert_not_called()
        self.client.enable.assert_not_called()

    def test_before_after_saved_and_evening_line(self):
        self.assertEqual(len(self.run_day()), 3)
        rows = repairs.last_fixes(self.db)
        self.assertEqual(len(rows), 3)
        # S1-D: the page with promises nobody keeps (57) is repaired on the first day, before plain wrong names
        row = next(r for r in rows if r["product_id"] == "p57")
        self.assertEqual(row["old_title"], "Applicants Resume Bundle Pack")
        self.assertEqual(row["new_title"], "Resume, Cover Letter and Job Tracker Templates for Job Seekers")
        self.assertIn("social media", row["old_text"])
        self.assertTrue(row["new_text"].startswith("A resume, cover letter and job tracker set"))
        self.assertTrue(row["reasons"])
        # B12-E: with the progress of all live listings (3 a day: the rest wait for the next days)
        self.assertEqual(repairs.truth_evening_line(self.db, NOW), "3 listings sari chesanu; Listings truth fix: 4/12 (/fixes)")
        self.assertEqual(repairs.truth_evening_line(self.db, NOW + dt.timedelta(days=1)), "Listings truth fix: 4/12 (/fixes)")   # B12-E: until all pass

    def test_owner_off_and_pause_stop_reads_and_writes(self):
        auto.put("owner_off", True, self.db)
        self.assertEqual(self.run_day(), [])
        self.client.list_products.assert_not_called()
        auto.put("owner_off", False, self.db)
        with mock.patch("guardrails.automation_allowed", return_value=False):
            self.assertEqual(self.run_day(), [])
        self.client.update_listing.assert_not_called()

    def test_ambiguous_failure_not_retried(self):
        self.client.update_listing.side_effect = gumroad_api.APIError("network")
        self.assertEqual(self.run_day(), [])
        calls = self.client.update_listing.call_count
        self.assertEqual(calls, 1)
        self.client.update_listing.side_effect = lambda pid, **fields: self.remote[pid].update(fields)
        self.assertEqual(self.run_day(), [])    # reserved row: never issued twice, even after a restart
        self.assertEqual(self.client.update_listing.call_count, calls)

    def test_readback_mismatch_stops(self):
        self.client.update_listing.side_effect = lambda pid, **fields: None   # store ignored the write
        self.assertEqual(self.run_day(), [])
        self.assertEqual(repairs.last_fixes(self.db), [])

    def test_identical_packs_never_rewritten_in_a_loop(self):
        twin = self.remote["p32"]
        self.remote["p31"]["description"] = twin["description"]
        self.packs[32].joinpath("product.zip").write_bytes(self.packs[31].joinpath("product.zip").read_bytes())
        fixed = [pid for day in range(6) for pid in self.run_day(day)]
        self.assertLessEqual(fixed.count("p31"), 1)   # a reason the files cannot fix is not retried every day
        self.assertLessEqual(fixed.count("p32"), 1)
        writes = [c.args[0] for c in self.client.update_listing.call_args_list]
        self.assertEqual(len(writes), len(set(writes)))
        self.assertTrue(repairs.already_ours(self.remote[fixed[0]], self.db))

    def test_shared_daily_ledger_with_retitle(self):
        import gumroad_retitle
        with gumroad_retitle.connect(self.db) as conn:
            for pid in ("p1", "p2", "p3"):
                conn.execute("INSERT INTO listing_retitles(product_id,day,state) VALUES(?,?,?)",
                             (pid, auto.local_day(NOW), "done"))
        self.assertEqual(self.run_day(), [])

    def test_fixes_command_through_call_plugins(self):
        self.run_day()
        import telegram_inbox
        fake = {"send_text": lambda text, keyboard=None: True, "send_document": lambda p, caption="": True,
                "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins("/fixes", "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled)
        text = reply["text"]
        self.assertIn("Applicants Resume Bundle Pack -> Resume, Cover Letter and Job Tracker", text)
        self.assertIn("Next: /listed", text)
        for block in text.split("\n\n")[:-1]:
            self.assertLessEqual(len(block.splitlines()), 5)

    def test_fixes_empty(self):
        import tg_truth
        self.assertIn("inka levu", tg_truth.fixes_text(self.db))


if __name__ == "__main__":
    unittest.main()
