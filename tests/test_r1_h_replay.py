"""R1-PATH-H: the owner's real 18-22 Dec messages again, through the whole inbox with a fake Telegram, on a COPY of the database.

What the owner got then: "/site prepare N", "day 22/14" with "/upload 12", "Meeru adigindi idena?", a wall of 21 packs,
"Mee pani: 45 steps" and "Listed 0/2" without a reason. Every reply must now be right, at most 5 lines, one Next.
"""
import datetime as dt
import hashlib
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import google_verification
import guardrails
import gumroad_autolist as auto
import owner_setup
import owner_todo
import ready_queue
import sell_ready
import selltest
import site_seo
import telegram_inbox as inbox
import tg_listed

CHAT = str(int("1234" "5678"))
UTC = dt.timezone.utc
TAG = '<meta name="google-site-verification" content="SearchConsolePublicFixture_Only" />'
LISTED = list(range(1, 20))                     # "total 19"
READY = list(range(1, 41))                      # 40 upload packs, 19 of them already in the store: 21 wait


def ist(day, clock):
    hour, minute = map(int, clock.split(":"))
    return dt.datetime(2026, 12, day, hour, minute, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))).astimezone(UTC)


def title(number):
    return {33: "ADHD Student Weekly Study Planner Printable Pack", 34: "Families Budget Tracker Monthly spreadsheet Spreadsheet",
            }.get(number, f"Teachers Lesson Planner Printable Pack Number {number}")


def evaluation(number):
    best = {33: 99, 34: 98}
    return {"pack_name": f"{number}-pack", "title": title(number), "status": sell_ready.STATUS_SELLABLE,
            "score": best.get(number, 90)}


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": CHAT, "GITHUB_REPOSITORY": "",
                                                       "CHILLI_PRODUCTS_DIR": str(self.root / "products")}))
        self.packs = []
        self.enterContext(mock.patch.object(selltest, "candidates", side_effect=lambda *a, **k: self.packs))
        self.enterContext(mock.patch("phone_ready.view", return_value={
            "built": 0, "upload_ready": len(READY), "packs": [(n, title(n), "", evaluation(n)) for n in READY]}))
        self.original = str(self.root / "robot.db")
        self.seed(self.original)
        self.digest = hashlib.sha256(Path(self.original).read_bytes()).hexdigest()
        self.db = str(self.root / "copy.db")
        with sqlite3.connect(self.original) as source, sqlite3.connect(self.db) as target:
            source.backup(target)
        self.clock = ist(18, "09:00")
        real = inbox.build_plugin_ctx
        self.enterContext(mock.patch.object(inbox, "build_plugin_ctx", side_effect=lambda token, chat, db_path=None, now=None,
                                            message=None: real(token, chat, db_path=db_path, now=self.clock, message=message)))
        self.count = 0

    def seed(self, db):
        with guardrails.connect(db) as conn:
            for aid in READY:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,'{}','approved')",
                             (aid, title(aid)))
        for aid in LISTED:
            tg_listed.set_listed(aid, f"https://example.gumroad.com/l/pack-{aid}", db, ist(1, "09:00"))
        # The sell test as on 22 Dec: packs on day 22, 20 and 19 plus one that is really still running.
        for number, day in ((12, 1), (13, 3), (14, 4), (15, 12)):
            self.packs = self.packs + [{"id": number, "title": title(number), "folder": f"{number}-pack", "format": "planner",
                                        "listing_score": 100, "ready_score": 95}]
            (selltest.start if number == 12 else selltest.sync_ready)(db, now=ist(day, "10:00"))
        site_seo.set_auto(True, db)
        auto.put("site_health", {"state": "live"}, db)
        auto.put("site_publish_result", {"state": "live", "day": "2026-12-22"}, db)
        auto.put("pages_catalog", "digest-1", db)
        auto.put("probe", {"ok": True}, db)
        auto.put("enabled", True, db)

    def tearDown(self):
        self.assertEqual(hashlib.sha256(Path(self.original).read_bytes()).hexdigest(), self.digest, "only the copy may change")

    def say(self, day, clock, text):
        self.clock = ist(day, clock)
        self.count += 1
        sent = []
        update = {"update_id": self.count, "message": {"message_id": self.count, "chat": {"id": int(CHAT)}, "text": text}}
        with mock.patch.object(inbox, "send_text", side_effect=lambda tok, chat, body, *a, **k: sent.append(str(body)) or True), \
                mock.patch.object(inbox, "_call", return_value={"ok": True}), \
                mock.patch("llm_router.chat", return_value=None), \
                mock.patch("urllib.request.urlopen", side_effect=OSError("no network in the replay")):
            inbox.process_updates("fake", CHAT, db_path=self.db, _worker_update=update)
        self.assertEqual(len(sent), 1, (text, sent))
        lines = sent[0].splitlines()
        self.assertLessEqual(len(lines), 5, sent[0])
        self.assertEqual(sum(line.startswith("Next:") for line in lines), 1, sent[0])
        self.assertTrue(lines[-1].startswith("Next:"), sent[0])
        for wrong in ("Meeru adigindi idena", "/site prepare", "Traceback", "$", "₹"):
            self.assertNotIn(wrong, sent[0])
        return sent[0]

    def test_22_december_in_the_owners_order(self):
        pasted = self.say(22, "11:23", TAG)
        self.assertIn("Site publish adigesanu", pasted)
        self.assertNotIn("/site verify", pasted)
        self.assertTrue(google_verification.meta(self.db))
        self.assertIsNotNone(site_seo.pending_request(self.db))      # the publish is really asked for, not only promised

        auto.put("site_launch_check", {"verify": {"google": "missing"}}, self.db)
        site = self.say(22, "11:28", "/site")
        self.assertIn("Website LIVE ✅", site)
        self.assertIn("live site lo inka ledu", site)
        self.assertIn("Last publish: 2026-12-22", site)

        test = self.say(22, "11:38", "/selltest")
        self.assertIn("3 packs poorthi ✅, 1 inka jarugutunnayi", test)
        self.assertRegex(test, r"(Keep|Change|Drop) \([^)]*\) #12 #13 #14")
        self.assertEqual(re.findall(r"day (\d+)/14", test), ["11"])
        self.assertNotIn("/upload", test)

        sold = self.say(22, "11:53", "epati varaku enni sell chesavu")
        self.assertIn("Ippati varaku 0 sales", sold)
        self.assertIn("19 products live", sold)

        sell = self.say(22, "11:56", "/sell")
        self.assertEqual([int(n) for n in re.findall(r"/sell (\d+) —", sell)], [33, 34, 20, 21])     # the best four on the card (Y3-L-8: short rows)
        import phone_edge
        shown = [int(n) for n in re.findall(r"/sell (\d+) —", sell + phone_edge.waiting(self.db))]
        self.assertEqual(shown, [33, 34, 20, 21, 22])
        self.assertFalse(set(shown) & set(LISTED))
        self.assertIn("inka 16 unnayi", sell)
        self.assertNotRegex(sell, r"(?i)adhd|spreadsheet spreadsheet")

    def test_the_same_questions_on_every_day_18_to_22(self):
        for day in range(18, 23):
            for clock, text in (("11:28", "/site"), ("11:38", "/selltest"), ("11:53", "epati varaku enni sell chesavu"),
                                ("11:56", "/sell")):
                with self.subTest(day=day, text=text):
                    reply = self.say(day, clock, text)
                    self.assertTrue(all(int(n) <= 14 for n in re.findall(r"day (\d+)/14", reply)), reply)

    def test_21_december_evening_work_count(self):
        rows = [dict(owner_todo._item("designs", n, 30, f"Pack #{n}", "", "", "", "", ""), bucket="owner") for n in range(38)]
        with mock.patch("owner_todo._all", return_value=rows):
            line = owner_setup.burden_line(self.db, ist(21, "20:00"))
        steps = int(re.search(r"Mee pani: (\d+) steps", line).group(1))
        self.assertLessEqual(steps, 7 + owner_todo.MAX_SHOWN)
        self.assertEqual(steps, len(owner_setup.owner_now(self.db)) + 1)     # 38 equal rows are one /todo line

    def test_listed_zero_always_has_a_reason(self):
        for day in range(18, 23):
            self.assertTrue(ready_queue.why_not_listed(self.db, ist(day, "20:00")), day)


if __name__ == "__main__":
    unittest.main()
