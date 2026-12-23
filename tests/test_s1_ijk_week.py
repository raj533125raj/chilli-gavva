"""S1-I / S1-J / S1-K: a short /todo, an honest visitors line, and the New Year days from real drafts only."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs  # noqa: E402
import message_diet  # noqa: E402
import new_year_plan  # noqa: E402
import owner_todo  # noqa: E402
import tg_todo  # noqa: E402
from marketing import pack_numbers, traffic_report  # noqa: E402

NOW = dt.datetime(2026, 12, 23, 6, tzinfo=dt.timezone.utc)


def row(kind, key, value, **more):
    item = owner_todo._item(kind, key, value, f"Pack #{key}: {kind}", "why", f"yes {kind} {key}", "y", f"no {kind} {key}", "n")
    item.update(more)
    return item


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()

    def say(self, text):
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "7"}):
            return tg_todo.handle(text, {"db_path": self.db, "chat_id": 7, "now": NOW})["text"]


class ShortTodo(Base):
    def setUp(self):
        super().setUp()
        rows = {"_files": [row("upgrade", n, 80) for n in range(1, 11)],
                "_designs": [row("designs", n, 70) for n in range(11, 18)],
                "_store": [row("store", n, 40) for n in range(18, 26)],
                "_follower": [row("follower", n, 35) for n in range(26, 31)],
                "_holds": [row("hold", n, 30) for n in range(31, 35)],
                "_doctor": [row("doctor", 1, 70)], "_outside": [row("outside", "week", 45)],
                "_board": [row("board", 40, 40, robot=True), row("board", 41, 40, robot=False)]}
        for name, value in rows.items():
            self.enterContext(mock.patch.object(owner_todo, name, side_effect=lambda *a, v=value: [dict(r) for r in v]))
        self.enterContext(mock.patch("tg_listed.listed_ids", return_value=list(range(1, 31))))

    def test_38_waiting_rows_become_five_lines_and_nothing_is_lost(self):
        every = [r for r in owner_todo._all(self.db, NOW) if r["bucket"] == "owner"]
        self.assertEqual(len(every), 38)
        reply = owner_todo.reply(self.db, NOW)
        lines = reply["text"].splitlines()
        self.assertEqual(len(lines), 6)
        self.assertTrue(lines[-1].endswith("Mee kosam 5 (anni rows: /todo all)."), lines[-1])             # no "inka 33"
        self.assertEqual(owner_todo.card_part(self.db, NOW), "Mee kosam 5 — /todo")
        self.assertIn("(+9 inka file replacements)", lines[0])
        self.assertNotIn("hold", reply["text"])
        kept, waits = owner_todo.robot_rows(self.db, NOW), owner_todo.items(self.db, NOW)
        self.assertEqual(len(kept) + len(waits), len(every))
        self.assertEqual({r["kind"] for r in kept}, {"hold", "doctor", "outside", "board"})

    def test_a_design_is_never_decided_in_bulk(self):
        keyboard = owner_todo.reply(self.db, NOW)["keyboard"]
        self.assertIn(["yes designs 11", "no designs 11"], keyboard)
        self.assertIn(["yes upgrade 1", "Todo done upgrade all"], keyboard)
        self.assertEqual(owner_todo.done_all("designs", self.db, NOW), 0)
        self.assertEqual(owner_todo.done_all("hold", self.db, NOW), 0)
        self.assertIsNone(tg_todo.handle("todo done designs all", {"db_path": self.db}))

    def test_bulk_done_takes_one_kind_off_the_list_only(self):
        self.assertIn("10 rows", self.say("Todo done upgrade all"))
        kinds = [r["kind"] for r in owner_todo.items(self.db, NOW)]
        self.assertNotIn("upgrade", kinds)
        self.assertIn("designs", kinds)

    def test_weekly_line_and_todo_robot_name_what_the_robot_kept(self):
        line = owner_todo.weekly_line(self.db, NOW)
        for part in ("4 repair hold packs ammadu", "1 3 rounds", "1 Doctor notes", "1 shop check", "/todo robot"):
            self.assertIn(part, line)
        self.assertEqual(sum(line in p for p in message_diet.sunday_extras(self.db, NOW)), 1)
        text = self.say("Todo robot")
        self.assertIn("yes hold 31", text)
        self.assertEqual(text.count("Next:"), 1)


class Questions(Base):
    def test_shop_question_is_its_own_row_and_survives_bulk_done(self):
        for aid, what in ((57, "offshop"), (12, "summary"), (13, "summary")):
            listing_repairs.owner_store_item({"id": f"p{aid}"}, f"{aid}-x", what, "click", self.db, NOW)
        with mock.patch("tg_listed.listed_ids", return_value=[12, 13, 57]):
            kinds = [r["kind"] for r in owner_todo.items(self.db, NOW)]
            self.assertEqual(sorted(kinds), ["offshop", "store", "store"])
            self.say("Todo done store all")
            self.assertEqual([r["kind"] for r in owner_todo.items(self.db, NOW)], ["offshop"])
            self.say("Todo done store 57")
            self.assertEqual(owner_todo.items(self.db, NOW), [])

    def test_a_pending_draft_on_the_board_follows_the_24_hour_rule(self):
        board, draft = row("board", 9, 40, robot=False), row("draft", 9, 50, auto=True)
        with mock.patch.object(owner_todo, "_board", return_value=[board]), \
                mock.patch.object(owner_todo, "_drafts", return_value=[draft]):
            self.assertEqual(owner_todo.items(self.db, NOW), [])
            draft["auto"] = board["auto"] = False
            self.assertEqual([r["kind"] for r in owner_todo.items(self.db, NOW)], ["board"])


class Visitors(Base):
    def views(self, *pairs):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for day, count in pairs:
                conn.execute("INSERT INTO pack_numbers VALUES(1,?,?,0)", (day, count))

    def line(self):
        return traffic_report.visitors_line(self.db, NOW)

    def test_no_numbers_names_each_missing_source_and_never_a_price_change(self):
        text = self.line()
        for part in ("store views ? (Gumroad API views ivvaledu)", "site clicks ? (site counter / Pinterest token ledu)",
                     "sales ? (Gumroad sales inka chadavaledu)", "price marchakandi", "/traffic"):
            self.assertIn(part, text)
        self.assertNotIn("\n", text)

    def test_zero_views_means_traffic(self):
        self.views(("2026-12-18", 5), ("2026-12-23", 5))
        auto.put("sales_read_day", "2026-12-23", self.db)
        self.assertIn("store views 0,", self.line())
        self.assertIn("sales 0 → evaru chudaledu: traffic kavali", self.line())

    def test_views_without_sales_means_product_page_and_sales_mean_more(self):
        self.views(("2026-12-18", 5), ("2026-12-23", 45))
        auto.put("sales_read_day", "2026-12-23", self.db)
        self.assertIn("store views 40,", self.line())
        self.assertIn("product page marchandi", self.line())
        with mock.patch("gumroad_sales.counts", return_value=[{"id": 1, "day": "2026-12-20", "sales": 2},
                                                              {"id": 1, "day": "2026-12-01", "sales": 9}]):
            self.assertIn("sales 2 → ammina product", self.line())

    def test_a_real_sales_read_is_remembered_and_zero_views_gives_no_price_advice(self):
        import gumroad_sales
        client = mock.Mock()
        client.list_sales.return_value = {"sales": []}
        gumroad_sales.watch(self.db, NOW, client, send=lambda text: True)
        self.assertIn("sales 0", self.line())
        self.views(("2026-12-23", 0))
        verdict, why = pack_numbers.advice(1, "2026-11-01T00:00:00+00:00", self.db, NOW)
        self.assertEqual(verdict, pack_numbers.KEEP)
        self.assertIn("traffic", why)


class NewYear(Base):
    def setUp(self):
        super().setUp()
        self.packs = [(n, f"Pack {n}") for n in range(1, 6)]
        auto.put("site_articles_state", {"titles": [f"Article {n}" for n in range(7)]}, self.db)
        self.enterContext(mock.patch.object(new_year_plan, "ready_packs", side_effect=lambda *a: list(self.packs)))
        self.enterContext(mock.patch.object(new_year_plan, "pin_texts",
                                            side_effect=lambda *a: {n: ["one", "two"] for n in range(1, 8)}))
        self.enterContext(mock.patch("channel_queue.plan", side_effect=lambda db, n: [({}, f"post {i}") for i in range(min(n, 3))]))

    def at(self, year, month, day):
        return dt.datetime(year, month, day, 6, tzinfo=dt.timezone.utc)

    def plan(self, *when):
        return new_year_plan.plan(self.db, self.root, self.at(*when))

    def test_sixteen_days_real_items_once_each_and_empty_days_stay_empty(self):
        rows = self.plan(2026, 12, 23)
        self.assertEqual([rows[0]["day"], rows[-1]["day"]], [dt.date(2026, 12, 26), dt.date(2027, 1, 10)])
        self.assertEqual(len(rows), 16)
        self.assertEqual([len(r["packs"]) for r in rows][:4], [2, 2, 1, 0])
        self.assertEqual([len(r["articles"]) for r in rows][:4], [3, 3, 1, 0])
        self.assertEqual([len(r["pins"]) for r in rows][:4], [5, 5, 4, 0])
        self.assertEqual([bool(r["channel"]) for r in rows][:4], [True, True, True, False])
        for key in ("packs", "pins"):
            used = [x for r in rows for x in r[key]]
            self.assertEqual(len(used), len(set(used)), key)
        for r in rows:
            self.assertEqual(len({aid for aid, _t in r["pins"]}), len(r["pins"]))     # one a product a day

    def test_clock_middle_last_day_and_outside(self):
        with mock.patch.object(auto, "listed_today", return_value=1):
            rows = self.plan(2027, 1, 2)
        self.assertEqual((rows[0]["day"], len(rows)), (dt.date(2027, 1, 2), 9))
        self.assertEqual([len(r["packs"]) for r in rows][:3], [1, 2, 2])              # today's cap counts today's listing
        self.assertEqual(len(self.plan(2027, 1, 10)), 1)
        late = dt.datetime(2027, 1, 10, 19, tzinfo=dt.timezone.utc)                   # already 11 January in India
        self.assertEqual(new_year_plan.plan(self.db, self.root, late), [])
        for when in ((2027, 1, 11), (2026, 11, 30), (2027, 6, 1)):
            self.assertEqual(self.plan(*when), [])
            self.assertEqual(new_year_plan.sunday_line(self.at(*when)), "")

    def test_text_names_the_switches_and_changes_nothing(self):
        text = new_year_plan.text(self.db, self.root, self.at(2026, 12, 23))
        self.assertIn("26 Dec: packs #1 #2 · articles 3 (Article 0) · pins 5 · channel 1", text)
        self.assertIn("31 Dec: packs - · articles - · pins - · channel -", text)
        for switch in ("/autolist on", "Todo yes articles", "/setup", "/channel @name"):
            self.assertIn(switch, text)
        self.assertEqual(text.count("Next:"), 1)
        with guardrails.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM approvals").fetchone()[0], 0)

    def test_more_newyear_goes_through_the_inbox(self):
        import telegram_inbox
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "7"}), \
                mock.patch("telegram_inbox.send_text", return_value=True):
            handled, reply = telegram_inbox.call_plugins("/more newyear", "TEST", 7, db_path=self.db, now=NOW)
        self.assertTrue(handled)
        self.assertTrue(reply["text"].startswith("New Year plan"))


if __name__ == "__main__":
    unittest.main()
