"""CC-BIG-11 PATH-A: no stuck evening lines.

A-1 'Repair: 3 hold.' -> each held pack named (#N + reason) in /fixes with one button; read-back auto-resolve;
    a card part that did not change for 3 days moves to /more only.
A-2 'update confirm kaaledu' -> GET reconcile; after 2 days the product + exact Gumroad click, never blocking.
A-3 'Shop check: paata check' -> runs when due, or says WHY once (faked clock, 5 days).
"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import card_quiet  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs  # noqa: E402
import repair_holds  # noqa: E402

DAY1 = dt.datetime(2026, 12, 10, 14, 0, tzinfo=dt.timezone.utc)   # 19:30 IST evening card time
SAMPLE_CHAT_ID = int("1234" "5678")


def days(n):
    return [DAY1 + dt.timedelta(days=i) for i in range(n)]


def call(text, db, now, products_dir=None):
    import telegram_inbox
    fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
            "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
    real = telegram_inbox.build_plugin_ctx

    def ctx(*a, **k):
        c = real(*a, **k)
        c.update(fake)
        if products_dir:
            c["products_dir"] = products_dir
        return c
    with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
            mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
        handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=db, now=now)
    assert handled, text
    return reply


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()


class CardQuiet(Base):
    def test_same_text_three_days_then_more_only(self):
        shown = [card_quiet.show("k", "Repair hold 3: #12, #13, #14 — /fixes", self.db, now) for now in days(5)]
        self.assertEqual([bool(s) for s in shown], [True, True, True, False, False])
        self.assertIn("Repair hold 3", card_quiet.more_text(self.db, days(5)[-1]))
        self.assertIn("5 rojulu nunchi ade", card_quiet.more_text(self.db, days(5)[-1]))

    def test_same_day_counts_once_and_change_starts_again(self):
        for _ in range(4):
            self.assertTrue(card_quiet.show("k", "A", self.db, DAY1))
        self.assertTrue(card_quiet.show("k", "A", self.db, days(2)[1]))
        self.assertTrue(card_quiet.show("k", "A", self.db, days(3)[2]))
        self.assertEqual(card_quiet.show("k", "A", self.db, days(4)[3]), "")
        self.assertEqual(card_quiet.show("k", "B", self.db, days(4)[3]), "B")
        self.assertEqual(card_quiet.more_text(self.db, days(4)[3]), "")


class RepairHolds(Base):
    def setUp(self):
        super().setUp()
        self.out = self.root / "products"
        import product_repair
        conn = product_repair.connect(self.db)
        for aid, folder, why in ((12, "12-musician-gear-budget", "Promises '12 pages' but files have 9"),
                                 (13, "13-college-student-daily", "Missing or invalid listing images: cover.png"),
                                 (14, "14-revenue-tracker", "raw ** in listing text")):
            (self.out / folder).mkdir(parents=True)
            conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(?,?,?,?)",
                         (aid, "needs_fix", folder, f"held: 2 repair rounds ayyayi, inka fix avvaledu: {why}"))
            conn.execute("INSERT INTO product_repair_log VALUES(?,?,?,?,?,?,?)",
                         (aid, "2026-12-09", 1, "needs fix", "listing_rewrite", why, "t"))
        conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(20,'built','20-ok','ready')")
        conn.commit()
        conn.close()

    def test_each_held_pack_is_named_with_reason(self):
        items = repair_holds.held(self.db)
        self.assertEqual([h["aid"] for h in items], [12, 13, 14])
        self.assertEqual(items[0]["reason"], "Promises '12 pages' but files have 9")
        self.assertEqual(items[0]["name"], "Musician Gear Budget")
        self.assertEqual(items[0]["since"], "2026-12-09")
        self.assertEqual(repair_holds.card_line(self.db), "Repair hold 3: #12, #13, #14 — /fixes")

    def test_fixes_shows_held_packs_with_one_button_each(self):
        reply = call("/fixes", self.db, DAY1)
        self.assertIn("#12 Musician Gear Budget — hold ki karanam: Promises '12 pages' but files have 9", reply["text"])
        self.assertIn("#13", reply["text"])
        self.assertIn(["Malli try 12"], reply["keyboard"])
        self.assertEqual(len(reply["keyboard"]), 3)

    def test_owner_retry_runs_one_guarded_round_per_day(self):
        with mock.patch("product_repair.repair_product",
                        return_value={"verdict": "ready", "problems": []}) as repair:
            first = call("Malli try 12", self.db, DAY1, str(self.out))
            again = call("Malli try 12", self.db, DAY1, str(self.out))
        self.assertIn("READY", first["text"])
        self.assertIn("okasari try chesanu", again["text"])
        repair.assert_called_once()
        self.assertEqual(repair.call_args.args[:2], (12, "12-musician-gear-budget"))

    def test_retry_never_runs_while_paused(self):
        with mock.patch("guardrails.automation_allowed", return_value=False), \
                mock.patch("product_repair.repair_product") as repair:
            reply = call("Malli try 13", self.db, DAY1, str(self.out))
        repair.assert_not_called()
        self.assertIn("pause", reply["text"])

    def test_auto_resolve_reads_back_once_a_day_and_uses_guarded_record(self):
        verdicts = {"12-musician-gear-budget": "ready"}
        with mock.patch("truth_check.check", side_effect=lambda f: {"verdict": verdicts.get(Path(f).name, "needs fix")}), \
                mock.patch("product_builder.truth_check_folder", return_value={"verdict": "ready"}) as record:
            self.assertEqual(repair_holds.auto_resolve(self.db, str(self.out), DAY1), [12])
            self.assertEqual(repair_holds.auto_resolve(self.db, str(self.out), DAY1), [])
        record.assert_called_once()
        self.assertEqual(record.call_args.args[:2], (12, "12-musician-gear-budget"))

    def test_evening_card_names_packs_three_days_then_more(self):
        import message_diet
        cards = []
        with mock.patch("product_repair.last_daily_summary", return_value={"repaired": 0, "held": 3}):
            for now in days(5):
                cards.append(message_diet.card("evening", self.db, now))
        self.assertTrue(all("Repair hold 3: #12, #13, #14 — /fixes" in c for c in cards[:3]))
        self.assertTrue(all("Repair hold" not in c for c in cards[3:]))
        self.assertTrue(all("Repair: 3 hold." not in c for c in cards))
        self.assertIn("Repair hold 3", message_diet.details(self.db, days(5)[-1]))


class StuckUpdate(Base):
    def setUp(self):
        super().setUp()
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(12,1,'2026-12-01','listed','p12','https://example.gumroad.com/l/p12',"
                         "'sheets','Musician Gear Budget')")
        expected = {"before": {"id": "p12"}, "fields": {"name": "Musician Gear Budget Tracker"}, "covers": 0,
                    "thumbnail": False}
        with listing_repairs.connect(self.db) as conn:
            conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)",
                         ("p12:abc", "p12", "2026-12-10", "reserved", json.dumps(expected)))

    def test_young_unknown_write_blocks_then_goes_to_owner_with_click(self):
        self.assertTrue(listing_repairs.reconcile([{"id": "p12", "name": "Old"}], self.db, DAY1))
        self.assertEqual(listing_repairs.stuck(self.db, DAY1), [])
        day3 = DAY1 + dt.timedelta(days=2)
        self.assertFalse(listing_repairs.reconcile([{"id": "p12", "name": "Old"}], self.db, day3))
        items = listing_repairs.stuck(self.db, day3)
        self.assertEqual(len(items), 1)
        self.assertIn('Gumroad → Products → "Musician Gear Budget" → Edit → title', items[0]["click"])
        self.assertIn("2+ rojulu confirm kaaledu — /fixes", listing_repairs.evening_line(self.db, day3))
        reply = call("/fixes", self.db, day3)
        self.assertIn("Musician Gear Budget", reply["text"])
        self.assertIn(["Fix chusanu 1"], reply["keyboard"])
        self.assertIn("close chesanu", call("Fix chusanu 1", self.db, day3)["text"])
        self.assertEqual(listing_repairs.stuck(self.db, day3), [])
        with listing_repairs.connect(self.db) as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM listing_repairs WHERE key='p12:abc'").fetchone())

    def test_get_read_back_confirms_and_clears(self):
        actual = {"id": "p12", "name": "Musician Gear Budget Tracker"}
        expected = {"before": listing_repairs.invariant(actual), "fields": {"name": actual["name"]},
                    "covers": 0, "thumbnail": False}
        with listing_repairs.connect(self.db) as conn:
            conn.execute("UPDATE listing_repairs SET expected=?", (json.dumps(expected),))
        self.assertFalse(listing_repairs.reconcile([actual], self.db, DAY1))
        with listing_repairs.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT state FROM listing_repairs").fetchone()[0], "done")

    def test_run_is_not_blocked_after_two_days_and_shop_check_is_fresh(self):
        client = mock.Mock()
        client.list_products.return_value = [{"id": "p12", "published": True, "name": "Old"}]
        client.get_product.return_value = {"id": "p12", "published": True, "name": "Old"}
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        day3 = DAY1 + dt.timedelta(days=2)
        with mock.patch("listing_audit.local_pack", return_value=None), \
                mock.patch("listing_discovery.categories", return_value=[]):
            listing_repairs.run(self.db, str(self.root), DAY1, client)
            self.assertEqual(auto.get("shop_check_error", {}, self.db).get("reason"), "pending")
            listing_repairs.run(self.db, str(self.root), day3, client)
        self.assertEqual(auto.get("shop_check", {}, self.db)["day"], auto.local_day(day3))
        self.assertEqual(auto.get("shop_check_error", {}, self.db), {})
        client.update_listing.assert_not_called()


class ShopCheckFiveDays(Base):
    def test_off_says_why_once_over_five_days(self):
        auto.put("shop_check", {"total": 12, "ready": 9, "day": "2026-12-09"}, self.db)
        lines = [listing_repairs.evening_line(self.db, now) for now in days(5)]
        self.assertEqual(lines[0], "Shop check ee roju jaragaledu: Autolist OFF (/autolist on)")
        self.assertEqual(lines[0], listing_repairs.evening_line(self.db, DAY1))   # same day repeat = same card
        self.assertEqual(lines[1:], ["", "", "", ""])
        self.assertTrue(all("paata check" not in line for line in lines))

    def test_new_reason_is_told_again_and_a_run_shows_counts(self):
        auto.put("shop_check", {"total": 12, "ready": 9, "day": "2026-12-09"}, self.db)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        d = days(5)
        with mock.patch("gumroad_autolist.configured_token", return_value=""):
            self.assertIn("Gumroad token ledu", listing_repairs.evening_line(self.db, d[0]))
            self.assertEqual(listing_repairs.evening_line(self.db, d[1]), "")
        with mock.patch("gumroad_autolist.configured_token", return_value="x"):
            auto.put("shop_check_error", {"day": auto.local_day(d[2]), "reason": "APIError"}, self.db)
            self.assertIn("Gumroad read kaaledu", listing_repairs.evening_line(self.db, d[2]))
            self.assertEqual(listing_repairs.evening_line(self.db, d[3]), "")
            auto.put("shop_check", {"total": 12, "ready": 10, "day": auto.local_day(d[4])}, self.db)
            self.assertEqual(listing_repairs.evening_line(self.db, d[4]),
                             "Shop check: 10/12 ready, 0 ee roju sari chesanu")

    def test_fresh_robot_without_any_check_stays_quiet(self):
        self.assertEqual([listing_repairs.evening_line(self.db, now) for now in days(5)], [""] * 5)


if __name__ == "__main__":
    unittest.main()
