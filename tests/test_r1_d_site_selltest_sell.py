"""R1-PATH-D: /site, /selltest and /sell answer what the owner asked (22 Dec: "/site prepare N", "day 22/14", 21-pack wall)."""
import datetime as dt
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import google_verification
import guardrails
import sell_ready
import selltest
import selltest_auto
import tg_listed
import tg_sell

CHAT = str(int("1234" "5678"))
START = dt.datetime(2026, 12, 1, 7, tzinfo=dt.timezone.utc)
NOW = dt.datetime(2026, 12, 22, 7, tzinfo=dt.timezone.utc)


def pack(number, **more):
    return dict({"id": number, "title": f"Teachers Lesson Planner Printable Pack {number}", "folder": f"{number}-plan",
                 "format": "planner", "listing_score": 100, "ready_score": 95}, **more)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()
        self.enterContext(mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": CHAT}))
        self.packs = []
        self.enterContext(mock.patch.object(selltest, "candidates", side_effect=lambda *a, **k: self.packs))

    def ask(self, text, now=NOW):
        import telegram_inbox
        sent = []
        ctx = {"db_path": self.db, "products_dir": str(self.root / "products"), "now": now, "chat_id": CHAT,
               "send_text": lambda body, keyboard=None, **k: sent.append(body) or True}
        with mock.patch.object(telegram_inbox, "build_plugin_ctx", return_value=ctx):
            handled, reply = telegram_inbox.call_plugins(text, "unused", CHAT, db_path=self.db, now=now)
        self.assertTrue(handled, text)
        pages = sent + ([reply["text"]] if reply.get("text") else [])
        self.assertEqual(len(pages), 1, pages)
        self.assertLessEqual(len(pages[0].splitlines()), 5, pages[0])
        self.assertEqual(len(re.findall(r"^Next:", pages[0], re.M)), 1, pages[0])
        self.assertTrue(pages[0].splitlines()[-1].startswith("Next:"), pages[0])
        return pages[0]



class Site(Base):
    def live(self, **verify):
        auto.put("site_auto", True, self.db)
        auto.put("site_health", {"state": "live"}, self.db)
        auto.put("site_publish_result", {"state": "live", "day": "2026-12-22"}, self.db)
        if verify:
            auto.put("site_launch_check", {"verify": verify}, self.db)

    def test_live_site_with_saved_but_missing_tag(self):
        google_verification.set_code("public-code-example", self.db)
        self.live(google="missing")
        text = self.ask("/site")
        self.assertIn("Website LIVE ✅", text)
        self.assertIn("Google tag save ayyindi, live site lo inka ledu", text)
        self.assertIn("Last publish: 2026-12-22 LIVE ✅", text)
        self.assertNotIn("prepare", text)

    def test_live_tag_and_no_tag(self):
        self.live()
        self.assertIn("Google tag inka ivvaledu", self.ask("/site"))
        google_verification.set_code("public-code-example", self.db)
        self.live(google="live")
        self.assertIn("Google tag LIVE ✅", self.ask("/site"))

    def test_site_down_never_says_live(self):
        auto.put("site_health", {"state": "off"}, self.db)
        text = self.ask("/site")
        self.assertIn("❌", text)
        self.assertNotIn("Website LIVE", text)
        self.assertIn("inka check cheyaledu", Site.fresh(self))

    def fresh(self):
        auto.put("site_health", {}, self.db)
        return self.ask("/site")

    def test_unknown_site_word_points_to_help(self):
        self.assertIn("Next: /site help", self.ask("/site xyz"))


class SellTest(Base):
    def begin(self, count=3, now=START):
        self.packs = [pack(n) for n in range(11, 11 + count)]
        selltest.start(self.db, now=now)

    def test_finished_test_gives_the_result_and_no_day_counter(self):
        self.begin()
        selltest.save_stats(11, 60, 2, self.db, START)
        selltest_auto._save(12, 14, "2026-12-14", "Drop", "250 views, 0 sales", ["unlisted"], "done", self.db)
        with mock.patch.object(tg_listed, "listed_ids", return_value=[11, 12, 13]):
            for text in ("/selltest", "/selltest list", "/selltest start"):
                reply = self.ask(text)
                self.assertIn("poorthi ✅", reply)
                self.assertIn("Keep (alage unchandi) #11", reply)
                self.assertIn("Change (title/cover marchali) #13", reply)
                self.assertIn("Drop (aapeyali) #12", reply)
                self.assertNotRegex(reply, r"day \d+/14")
                self.assertNotIn("/upload", reply)

    def test_a_sale_always_wins_over_an_older_change_decision(self):
        self.begin(1)
        selltest.save_stats(11, 60, 1, self.db, START)
        selltest_auto._save(11, 14, "2026-12-14", "Change", "x", [], "done", self.db)
        self.assertEqual(selltest.results(selltest.active(self.db), self.db, NOW), {11: "Keep"})

    def test_mixed_packs_show_only_real_days(self):
        self.begin(2)
        self.packs = [pack(n) for n in range(11, 15)]
        selltest.sync_ready(self.db, now=START + dt.timedelta(days=10))
        with mock.patch.object(tg_listed, "listed_ids", return_value=[11, 12, 13, 14]):
            reply = self.ask("/selltest")
        self.assertIn("2 packs poorthi ✅, 2 inka jarugutunnayi", reply)
        self.assertIn("#13 day 12/14", reply)
        for day in re.findall(r"day (\d+)/14", reply):
            self.assertLessEqual(int(day), 14)

    def test_running_test_never_offers_upload_for_a_listed_pack(self):
        self.begin(2)
        with mock.patch.object(tg_listed, "listed_ids", return_value=[11]):
            text = selltest.plan_text(selltest.active(self.db), START, {11})
        self.assertNotIn("/upload 11", text)
        self.assertIn("/upload 12", text)


class Sell(Base):
    def evaluations(self, count, status=None):
        return [{"pack_name": f"{n}-plan", "title": f"Teachers Lesson Planner Printable Pack {n}", "score": 80 + n % 20,
                 "status": status or sell_ready.STATUS_SELLABLE} for n in range(1, count + 1)]

    def show(self, rows, listed=()):
        with mock.patch("product_counts.snapshot", return_value={
                "built": 21, "upload_ready": len(rows), "packs": [(0, "", "", row) for row in rows]}), \
                mock.patch.object(tg_listed, "listed_ids", return_value=list(listed)):
            return self.ask("/sell")

    def test_21_packs_is_one_message_with_the_best_five_not_listed(self):
        text = self.show(self.evaluations(21), listed=[19, 18])
        self.assertEqual(re.findall(r"/sell (\d+) —", text), ["17", "16", "15", "14", "13"])
        self.assertIn("inka 14 unnayi", text)
        self.assertIn("Next: /sell 17", text)

    def test_sellable_comes_before_almost(self):
        rows = self.evaluations(2)
        rows[1].update(status=sell_ready.STATUS_ALMOST, score=99)
        self.assertEqual(re.findall(r"/sell (\d+) —", self.show(rows)), ["1", "2"])

    def test_everything_already_listed(self):
        text = self.show(self.evaluations(3), listed=[1, 2, 3])
        self.assertIn("already store lo unnayi", text)
        self.assertNotIn("/sell 1", text)

    def test_missing_private_database_is_not_created(self):
        missing = self.root / "none.db"
        self.assertEqual(tg_sell._listed({"db_path": str(missing)}), set())
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
