"""B12-U4: /todo 39 -> the 5 that matter: grouped by kind, robot-decided and stale rows left out, /todo all."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import design_review  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_todo  # noqa: E402
import pack_upgrade  # noqa: E402
import public_store  # noqa: E402
import tg_listed  # noqa: E402
from test_b11_f_todo import call  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)


def _iso(days):
    return (NOW - dt.timedelta(days=days)).replace(tzinfo=None).isoformat()


class ThirtyNineWaiting(unittest.TestCase):
    """Live 15 Dec: 'mee kosam 39 waiting'. Here: 25 fresh Drafts, 6 holds (2 older than 14 days),
    4 file replacements (2 for products not on the store), 2 new designs, 1 hidden product, 1 more hidden."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        auto.put(public_store.STATE_KEY, {"api": 5, "public": 3, "day": "2026-12-16", "hidden": [
            {"id": "p31", "name": "Pet Expense Tracker", "reason": "unpublished (API lo published kaadu)"},
            {"id": "p32", "name": "Garden Planner", "reason": "unpublished (API lo published kaadu)"}]}, self.db)
        # W6-A-2: fixture rows now carry the real reason; profile-layout rows become one /todo row (old rows had no reason).
        conn = tg_listed._connect(self.db)
        for aid in (12, 13, 16, 17):
            conn.execute("INSERT INTO listed_packs (approval_id, store_url, listed_ts) VALUES (?, ?, ?)",
                         (aid, f"https://example.gumroad.com/l/p{aid}", _iso(20)))
        conn.commit()
        conn.close()
        with pack_upgrade.connect(self.db) as conn:
            for aid in (12, 13, 14, 15):           # 14 and 15 are not on the store: nothing to replace there
                conn.execute("INSERT INTO pack_upgrades(aid,day,state,kind,pages) VALUES(?,?,'upgraded','quick_start',5)",
                             (aid, _iso(2)[:10]))
        with design_review.connect(self.db) as conn:
            for aid in (16, 17):
                conn.execute("INSERT INTO design_reviews(aid,product_id,url,digest,folder,state,created) "
                             "VALUES(?,?,'u','d','/nonexistent','pending',?)", (aid, f"p{aid}", _iso(1)))
        self.drafts = [guardrails.add_approval("public_draft", f"Calm Planner {n}", "Score: 80/100\nPASS",
                                               db_path=self.db) for n in range(25)]
        import product_repair
        conn = product_repair.connect(self.db)
        for n, aid in enumerate(range(40, 46)):
            conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(?,'needs_fix',?,'held: raw ** in text')",
                         (aid, f"{aid}-habit"))
            conn.execute("INSERT INTO product_repair_log(approval_id,day,round,verdict,reason) "
                         "VALUES(?,?,1,'needs_fix','raw ** in text')",
                         (aid, _iso(30 if n < 2 else 3)[:10]))
        conn.commit()
        conn.close()

    def test_counts_by_kind(self):
        found = owner_todo.counts(self.db, NOW)
        self.assertEqual(found["auto"], {"draft": 25})
        self.assertEqual(found["stale"], {"upgrade": 2, "hold": 2})
        self.assertEqual(found["owner"], {"hidden": 2, "upgrade": 2, "designs": 2, "hold": 4})
        self.assertEqual(sum(sum(v.values()) for v in found.values()), 39)

    def test_todo_shows_five_kinds_one_line_each(self):
        reply = call("/todo", self.db, NOW)
        lines = reply["text"].splitlines()
        self.assertEqual(len(lines), 4)                      # 3 kinds wait for the owner + Next (holds: /todo robot)
        self.assertTrue(lines[0].startswith("1. Pet Expense Tracker"))
        self.assertIn("(+1 inka hidden products)", lines[0])
        self.assertEqual(call("/todo robot", self.db, NOW)["text"].count("marchali ante"), 4)     # S1-I-1
        self.assertEqual(lines[-1], "Next: Yes / No button nokkandi — Mee kosam 3 (anni rows: /todo all).")
        self.assertEqual(len(reply["keyboard"]), 3)
        self.assertNotIn("Draft #", reply["text"])           # the 24 h rule decides the Drafts
        self.assertNotIn("#14", reply["text"])

    def test_todo_all_lists_every_owner_row_and_what_the_robot_does(self):
        text = call("/todo all", self.db, NOW)["text"]
        self.assertEqual(text.count(" — Yes: "), 6)        # every owner row (the reply joins them into <= 5 lines)
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertIn("25 Drafts robot ee roju rules tho decide chestundi", text)
        self.assertIn("4 paatha items", text)
        self.assertIn("4 repair hold packs ammadu", text)
        self.assertIn("Next: /todo", text)

    def test_evening_card_line(self):
        self.assertEqual(owner_todo.card_part(self.db, NOW), "Mee kosam 3 — /todo")
        import message_diet
        with mock.patch("message_diet.fit", side_effect=lambda lines, *a: lines):
            card = message_diet.card("evening", self.db, NOW)
        self.assertIn("Next: /todo — Mee kosam 3 (Yes / No buttons).", card)

    def test_auto_approve_off_makes_drafts_owner_rows(self):
        with mock.patch("auto_approve.effective_settings", return_value={"enabled": False}):
            found = owner_todo.counts(self.db, NOW)
            self.assertEqual(found["owner"]["draft"], 25)
            self.assertNotIn("auto", found)
            lines = owner_todo.reply(self.db, NOW)["text"].splitlines()
        self.assertEqual(len(lines), 5)                      # 4 kinds + Next
        self.assertTrue(any("(+24 inka Drafts)" in line for line in lines))

    def test_done_items_stay_out(self):
        call("Todo done hold 42", self.db, NOW)
        self.assertEqual(owner_todo.counts(self.db, NOW)["done"], {"hold": 1})
        self.assertEqual(owner_todo.counts(self.db, NOW)["owner"]["hold"], 3)


if __name__ == "__main__":
    unittest.main()
