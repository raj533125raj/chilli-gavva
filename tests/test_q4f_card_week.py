"""Q4-F-1: 7 simulated days (Thu 17 Dec .. Wed 23 Dec 2026, Sunday 20 Dec included), morning + evening card
through the REAL scheduled() path: every card <= 3800 characters, at most 5 lines, no repeated line or part, and
every number on the card equals its source (drafts, packs, listed, sales, event counts, Sunday health/proposals,
the "+N /more" overflow count)."""
import datetime as dt
import os
import re
import tempfile
import unittest
from unittest import mock

import daily_report
import guardrails
import gumroad_autolist as auto
import gumroad_sales
import message_diet

START = dt.date(2026, 12, 17)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def at(day, hour, minute):
    return dt.datetime(day.year, day.month, day.day, hour, minute, tzinfo=IST).astimezone(dt.timezone.utc)


class CardWeek(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        guardrails.connect(self.db).close()
        self.cards = []
        self.enterContext(mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "", "TELEGRAM_BOT_TOKEN": ""}))

    def send(self, text):
        self.cards.append(text)
        return True

    def fill_day(self, n, day):
        now = at(day, 10, 0)
        for i in range(n % 3 + 1):                                   # product drafts waiting
            guardrails.request_approval("public_draft", f"Draft: week {n}-{i}", "body", db_path=self.db)
        with auto.connect(self.db) as conn:                           # listed today
            for aid in range(n % 2 + 1):
                conn.execute("INSERT OR IGNORE INTO gumroad_success(day,aid) VALUES(?,?)", (day.isoformat(), 100 + n * 10 + aid))
        with guardrails.connect(self.db) as conn:                     # sales today (real table shape)
            conn.execute("CREATE TABLE IF NOT EXISTS gumroad_sales (sale_id TEXT PRIMARY KEY, aid INTEGER NOT NULL, "
                         "ts TEXT NOT NULL, day TEXT NOT NULL, ledger_id INTEGER NOT NULL, active INTEGER NOT NULL, "
                         "notified INTEGER NOT NULL DEFAULT 0)")
            for s in range(n % 2):
                conn.execute("INSERT INTO gumroad_sales VALUES(?,?,?,?,?,1,1)",
                             (f"sale-{n}-{s}", 31, now.isoformat(), day.isoformat(), n * 10 + s))
        for text in (f"Draft #{n} ready for review", f"Draft #{n} ready for review", "Robot run OK",
                     f"Pin plan for day {n} post", "Trend: planners up this week", "Proposal: shorter titles"):
            message_diet.enqueue(text, self.db, now)

    def check(self, text, kind, now):
        self.assertLessEqual(len(text), 3800)
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 5, text)
        self.assertEqual(len(lines), len(set(lines)), text)
        parts = [p for line in lines for p in line.split("; ")]
        self.assertEqual(len(parts), len(set(parts)), text)
        self.assertTrue(lines[-1].startswith("Next:"))
        facts = daily_report.product_path(self.db, now)
        sales = sum(r["sales"] for r in gumroad_sales.counts(self.db) if r["day"] == message_diet.day(now))
        found = re.search(r"Drafts (\d+) waiting", text)
        self.assertEqual(int(found.group(1)), facts["drafts_waiting"])
        found = re.search(r"Packs (\d+) build", text)
        self.assertEqual(int(found.group(1)), facts["built"])
        found = re.search(r"Listed (\d+)/2", text) or re.search(r"listed today (\d+)", text)
        if found:
            self.assertEqual(int(found.group(1)), auto.listed_today(self.db, now))
        found = re.search(r"Sales (\d+)", text)
        if found:
            self.assertEqual(int(found.group(1)), sales)
        with message_diet.connect(self.db) as conn:
            events = dict(conn.execute("SELECT category,COUNT(*) FROM message_events WHERE carded=0 GROUP BY category"))
        for name, category in (("Draft updates", "draft"), ("Post updates", "post"), ("Robot updates", "robot"),
                               ("Trends", "trend")):
            found = re.search(name + r" (\d+)", text)
            if found:
                self.assertEqual(int(found.group(1)), events.get(category, 0), name)
        found = re.search(r"\+(\d+) /more", text)
        if found:
            with message_diet._overflow_connect(self.db) as conn:
                saved = conn.execute("SELECT COUNT(*) FROM card_overflow WHERE day=? AND kind=?",
                                     (message_diet.day(now), kind)).fetchone()[0]
            self.assertEqual(int(found.group(1)), saved)                  # every hidden part is in /more
        if now.astimezone(IST).weekday() == 6:
            import robot_health
            found = re.search(r"Robot health (\d+)/100", text)
            if found:
                self.assertEqual(int(found.group(1)), robot_health.snapshot(self.db, now)["score"])
            found = re.search(r"Rule proposals (\d+)", text)
            if found:
                self.assertEqual(int(found.group(1)), facts["rule_proposals"])
            found = re.search(r"Proposal updates (\d+)", text)
            if found:
                self.assertEqual(int(found.group(1)), events.get("proposal", 0))
        # every label is used for one number only (16 Dec idea: "Proposals 4 ... Proposals 0" on one card)
        week = re.search(r"Vaaram: [^;\n]+", text)       # the weekly score part has its own labels (this week)
        day_text = text.replace(week.group(0), "") if week else text
        labels = re.findall(r"([A-Z][a-z]+(?: [a-z]+)?) \d+", day_text)
        self.assertEqual(len(labels), len(set(labels)), text)
        if week:
            import weekly_score
            score = weekly_score.facts(self.db, now)
            found = re.search(r"Kotha (\d+) \(mundu (\d+)\)", week.group(0))
            self.assertEqual((int(found.group(1)), int(found.group(2))), score["listed"])
            found = re.search(r"Sales (\d+) \(mundu (\d+)\)", week.group(0))
            if found:
                self.assertEqual((int(found.group(1)), int(found.group(2))), score["sales"])
        return lines

    def test_seven_days_with_sunday(self):
        sundays = 0
        for n in range(7):
            day = START + dt.timedelta(days=n)
            self.fill_day(n, day)
            for kind, (hour, minute) in (("morning", (8, 45)), ("evening", (19, 45))):
                now = at(day, hour, minute)
                text = message_diet.card(kind, self.db, now)              # what scheduled() will send
                self.check(text, kind, now)
                before = len(self.cards)
                self.assertTrue(message_diet.scheduled(self.send, self.db, now), (day, kind))
                self.assertEqual(len(self.cards), before + 1)
                self.assertFalse(message_diet.scheduled(self.send, self.db, now))   # never twice
            sundays += day.weekday() == 6
        self.assertEqual(sundays, 1)
        self.assertEqual(len(self.cards), 14)
        sunday = self.cards[2 * 3 + 1]                                     # Sun 20 Dec evening
        self.assertIn("Sunday: Robot health", sunday)
        self.assertNotIn("Sunday:", self.cards[2 * 2 + 1])                 # Sat 19 Dec evening
        for text in self.cards:
            self.assertLessEqual(len(text), 3800)
            lines = text.splitlines()
            self.assertEqual(len(lines), len(set(lines)))


if __name__ == "__main__":
    unittest.main()
