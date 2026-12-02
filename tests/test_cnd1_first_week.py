"""CND-1: a 7-day first-week plan per LISTED pack from switched-ON free channels; ONE daily owner line."""
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import guardrails
import tg_listed
from marketing import first_week, team

LISTED = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)      # owner day 2026-12-02


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "agent_data.db")
        guardrails.connect(self.db).close()

    def listed(self, aid, when=LISTED):
        with guardrails.connect(self.db) as conn:
            conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, status) VALUES "
                         "(?, '2026-11-30T00:00:00', 'public_draft', 'Draft: x', 'PRODUCT NAME: x', 'approved')", (aid,))
        tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db, when)


class Plan(Base):
    def test_seven_days_only_switched_on_channels(self):
        self.listed(5)
        rows = first_week.plan(5, tg_listed.get_listed(5, self.db)["listed_ts"], self.db, env={})
        self.assertEqual(rows[0]["date"], "2026-12-02")
        self.assertEqual({r["day_no"] for r in rows} - {1, 2, 3, 4, 5, 6, 7}, set())
        self.assertLessEqual(max(r["day_no"] for r in rows), 7)
        cubes = {r["cube"] for r in rows}
        self.assertNotIn("telegram_channel", cubes)                # no /channel set
        self.assertTrue(all(r["manual"] for r in rows if r["cube"] == "pinterest"))   # no token: owner uploads
        team.set_on("community_drafts", False, self.db)
        rows = first_week.plan(5, tg_listed.get_listed(5, self.db)["listed_ts"], self.db, env={})
        self.assertNotIn("community_drafts", {r["cube"] for r in rows})

    def test_with_token_and_channel_pins_are_automatic(self):
        import gumroad_autolist
        self.listed(6)
        gumroad_autolist.put("public_channel", "@chilli_buyers", self.db)
        rows = first_week.plan(6, tg_listed.get_listed(6, self.db)["listed_ts"], self.db,
                               env={"PINTEREST_ACCESS_TOKEN": "t"})
        self.assertIn("telegram_channel", {r["cube"] for r in rows})
        self.assertFalse(any(r["manual"] for r in rows if r["cube"] == "pinterest"))
        manual = {r["cube"] for r in rows if r["manual"]}
        self.assertTrue(manual <= {"community_drafts", "email_followers"})

    def test_plan_text_marks_owner_steps(self):
        self.listed(7)
        text = first_week.plan_text(7, self.db, env={})
        self.assertTrue(text.startswith("Day 1: page"))
        self.assertIn("(meeru)", text)


class OwnerLine(Base):
    def at(self, day):
        return dt.datetime(2026, 12, day, 4, 0, tzinfo=dt.timezone.utc)

    def test_one_manual_action_a_day(self):
        self.listed(8)
        self.listed(9)
        env = {"PINTEREST_ACCESS_TOKEN": "t"}
        self.assertEqual(first_week.owner_line(self.db, self.at(2), env), "")   # day 1: everything automatic
        line = first_week.owner_line(self.db, self.at(4), env)                   # day 3: community answer
        self.assertEqual(line, "Ee roju: Reddit lo ee answer post cheyandi (/drafts community)")
        self.assertEqual(line.count("("), 1)
        self.assertEqual(first_week.owner_line(self.db, self.at(10), env), "")  # after the first week

    def test_without_pinterest_token_day1_names_the_pin_upload_of_the_newest_pack(self):
        self.listed(8)
        self.listed(9)
        line = first_week.owner_line(self.db, self.at(2), {})
        self.assertEqual(line, "Ee roju: Pinterest lo ee pin upload cheyandi (/pins 9)")
        team.add_job("2026-12-02", "pinterest", 9, "pin-1", self.db)
        team.finish("2026-12-02", "pinterest", 9, "pin-1", "done", "ready file pin-1.png", self.db)
        self.assertIn("(/pins 8)", first_week.owner_line(self.db, self.at(2), {}))

    def test_robot_never_posts_communities_or_dms(self):
        import inspect
        source = inspect.getsource(first_week)
        for word in ("send_message", "sendMessage", "urlopen", "requests.", "post_pin("):
            self.assertNotIn(word, source)

    def test_morning_card_carries_the_one_line(self):
        import message_diet
        self.listed(12)
        with mock.patch("marketing.first_week.owner_line",
                        return_value="Ee roju: Reddit lo ee answer post cheyandi (/drafts community)"):
            morning = message_diet.card("morning", self.db, self.at(4))
            evening = message_diet.card("evening", self.db, self.at(4))
        self.assertEqual(morning.count("Ee roju: Reddit lo"), 1)
        self.assertLessEqual(len(morning.splitlines()), 5)
        self.assertEqual(morning.count("Next:"), 1)
        self.assertNotIn("Ee roju: Reddit", evening)

    def test_save_keeps_the_plans(self):
        self.listed(11)
        self.assertEqual(first_week.save(self.db, self.at(3), {}), 1)
        with team.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT aid FROM first_week_plans").fetchall(), [(11,)])


if __name__ == "__main__":
    unittest.main()
