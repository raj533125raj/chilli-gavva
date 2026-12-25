"""CC-BIG-11 F-1 / F-2: /todo shows everything waiting for the owner (hidden products, file replacements, new
designs, drafts, agent board choices, repair holds) most valuable first, max 5, each with what / why / Yes / No.
The 24 h rule auto-decides ONLY what today's auto-approve already decides (drafts); nothing else."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import agent_board  # noqa: E402
import design_review  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import owner_todo  # noqa: E402
import pack_upgrade  # noqa: E402
import public_store  # noqa: E402
from tests.only_own import only_own_tests

NOW = dt.datetime(2026, 12, 15, 9, 0, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


def call(text, db, now=NOW):
    import telegram_inbox
    fake = {"send_text": lambda t, keyboard=None: True, "send_document": lambda p, caption="": True,
            "send_photo": lambda p, caption="": True, "send_media_group": lambda p, caption="": True}
    real = telegram_inbox.build_plugin_ctx

    def ctx(*a, **k):
        c = real(*a, **k)
        c.update(fake)
        return c
    with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
            mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
        handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=db, now=now)
    assert handled, text
    return reply


class Todo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        auto.put(public_store.STATE_KEY, {"api": 5, "public": 4, "day": "2026-12-15", "hidden": [
            {"id": "p31", "name": "Pet Expense Tracker", "reason": "unpublished on Gumroad"}]}, self.db)
        with pack_upgrade.connect(self.db) as conn:
            conn.execute("INSERT INTO pack_upgrades(aid,day,state,kind,pages) VALUES(12,'2026-12-14','upgraded','quick_start',5)")
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews(aid,product_id,url,digest,folder,state,created) "
                         "VALUES(16,'p16','u','d16','/nonexistent','pending','2026-12-14T10:00:00')")
        self.draft = guardrails.add_approval("public_draft", "Wedding Vendor Budget Tracker", "Score: 82/100\nPASS",
                                             db_path=self.db)
        self.proposal = guardrails.add_approval("imp:prompt", "Self-improvement proposal", "x", db_path=self.db)
        board_draft = guardrails.add_approval("public_draft", "Study Planner", "Score: 40/100", db_path=self.db)
        with agent_board.connect(self.db) as conn:
            conn.execute("INSERT INTO agent_board_threads(item,aid,owner,round,state) VALUES('t1',?,'writer',3,'needs_owner')",
                         (board_draft,))
        self.board_draft = board_draft
        import product_repair
        conn = product_repair.connect(self.db)
        conn.execute("INSERT INTO product_builds(approval_id,status,folder,note) VALUES(44,'needs_fix','44-habit','held: x avvaledu: raw ** in text')")
        conn.commit()
        conn.close()
        # B12-U4: file replacements and new designs only matter for products that are on the store.
        import tg_listed
        conn = tg_listed._connect(self.db)
        for aid in (12, 16):
            conn.execute("INSERT INTO listed_packs (approval_id, store_url, listed_ts) VALUES (?, ?, ?)",
                         (aid, f"https://example.gumroad.com/l/p{aid}", "2026-12-10T09:00:00"))
        conn.commit()
        conn.close()

    def test_one_list_most_valuable_first_max_five_with_buttons(self):
        reply = call("/todo", self.db)
        text = reply["text"]
        # B12-U4: the fresh Draft (under 24 h, auto-approve ON) is decided by today's rules: not an owner row.
        # S1-I-1: the repair hold (never sold) and the board pack (its Draft follows the 24 h rule) are not owner rows.
        self.assertIn("Mee kosam 3.", text)
        pos = [text.index(f"{n}. ") for n in range(1, 4)]
        self.assertEqual(pos, sorted(pos))
        self.assertTrue(text[pos[0]:].startswith("1. Pet Expense Tracker"))       # hidden product first
        self.assertTrue(text[pos[1]:].startswith("2. Pack #12"))                  # file replacement
        self.assertTrue(text[pos[2]:].startswith("3. Pack #16"))                  # new designs
        self.assertNotIn(f"Pack #{self.board_draft}", text)
        self.assertIn("Pack #44", call("/todo robot", self.db)["text"])           # the hold is kept, not lost
        self.assertEqual(len(reply["keyboard"]), 3)
        self.assertEqual(reply["keyboard"][0], ["Store lo chupinchu 1", "Hidden unlist 1"])
        self.assertEqual(reply["keyboard"][1], ["/files 12", "Todo done upgrade 12"])
        self.assertEqual(reply["keyboard"][2], ["/pics approve 16", "/pics reject 16"])
        self.assertIn("Yes:", text)
        self.assertIn("No:", text)
        self.assertNotIn("Self-improvement", text)         # proposals are not drafts
        self.assertNotIn(f"Draft #{self.draft}", text)     # the robot's 24 h rule decides it
        self.assertIn("meeru nokkakunda emi maaradu", text)
        self.assertLessEqual(len(text.splitlines()), 6)

    def test_done_button_removes_only_from_the_list(self):
        self.assertIn("teesesanu", call("Todo done upgrade 12", self.db)["text"])
        kinds = [i["kind"] for i in owner_todo.items(self.db, NOW)]
        self.assertNotIn("upgrade", kinds)
        with pack_upgrade.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT state FROM pack_upgrades WHERE aid=12").fetchone()[0], "upgraded")

    def test_design_yes_button_reaches_the_existing_pics_handler(self):
        with mock.patch("design_review.after_images", return_value=[]), \
                mock.patch("design_review._digest", return_value="d16"):
            reply = call("/pics approve 16", self.db)
        self.assertIn("Approve ayyayi", reply["text"])
        self.assertNotIn("designs", [i["kind"] for i in owner_todo.items(self.db, NOW)])

    def test_board_item_with_pending_draft_offers_approve_reject(self):
        self.assertNotIn("board", [i["kind"] for i in owner_todo.items(self.db, NOW)])     # S1-I-1: the 24 h rule decides
        with mock.patch("auto_approve.effective_settings", return_value={"enabled": False}):
            board = [i for i in owner_todo.items(self.db, NOW) if i["kind"] == "board"][0]
        self.assertEqual((board["yes"], board["no"]), (f"/approve {self.board_draft}", f"/reject {self.board_draft}"))

    def test_card_part_counts_everything(self):
        self.assertEqual(owner_todo.card_part(self.db, NOW), "Mee kosam 3 — /todo")

    def test_empty(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.assertIn("emi waiting ledu", call("/todo", str(Path(tmp.name) / "x.db"))["text"])


@only_own_tests
class TwentyFourHourRule(Todo):
    def age_all(self, hours):
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET ts=?", ((NOW - dt.timedelta(hours=hours)).replace(tzinfo=None).isoformat(),))

    def test_draft_after_24h_is_decided_exactly_like_auto_approve(self):
        self.age_all(30)
        draft = [i for i in owner_todo._all(self.db, NOW) if i["kind"] == "draft" and i["key"] == str(self.draft)][0]
        self.assertIn("24h tarvata auto-approve", draft["after"])
        self.assertEqual(draft["bucket"], "auto")       # B12-U4: today's rule decides it; not an owner row
        with mock.patch("auto_approve.has_broken_checker_signal", return_value=False), \
                mock.patch("auto_approve.is_similar_to_recent_draft", return_value=(False, 0, None)):
            decided = owner_todo.auto_decide(self.db, NOW)
        self.assertIn(self.draft, [d["id"] for d in decided if d["action"] == "approved"])
        self.assertEqual(guardrails.get_approval(self.proposal, self.db)["status"], "rejected")  # today's proposal timeout

    def test_nothing_else_auto_decides_even_after_two_days(self):
        self.age_all(48)
        with mock.patch("auto_approve.has_broken_checker_signal", return_value=False), \
                mock.patch("auto_approve.is_similar_to_recent_draft", return_value=(False, 0, None)):
            owner_todo.auto_decide(self.db, NOW + dt.timedelta(days=2))
        kinds = {i["kind"] for i in owner_todo.items(self.db, NOW + dt.timedelta(days=2))}
        self.assertTrue({"hidden", "upgrade", "designs"} <= kinds)
        self.assertEqual([i["key"] for i in owner_todo.robot_rows(self.db, NOW + dt.timedelta(days=2)) if i["kind"] == "hold"], ["44"])
        self.assertEqual(design_review.pending(self.db)[0]["aid"], 16)
        self.assertEqual(len((auto.get(public_store.STATE_KEY, {}, self.db) or {})["hidden"]), 1)

    def test_auto_decide_is_today_auto_approve_unchanged(self):
        with mock.patch("auto_approve.auto_decide_drafts", return_value=["same"]) as today:
            self.assertEqual(owner_todo.auto_decide(self.db, NOW), ["same"])
        today.assert_called_once_with(self.db, NOW)


if __name__ == "__main__":
    unittest.main()
