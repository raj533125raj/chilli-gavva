"""S1-F / S1-G / S1-H: articles after ONE owner Yes (3 a day), Pinterest feeds that really exist on the live site (also
when the publish job has no Pillow), and /setup steps that tick themselves."""
import datetime as dt
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listed_site  # noqa: E402
import owner_setup  # noqa: E402
import owner_todo  # noqa: E402
import pinterest_rss  # noqa: E402
import site_articles  # noqa: E402
import site_launch_check  # noqa: E402
import tg_listed  # noqa: E402
import tg_todo  # noqa: E402
import mockups  # noqa: E402
from test_cxcd_listing import CHAT, NOW, ReadyPacksFixture  # noqa: E402
import tests.test_x26_setup as x26_setup_tests
from tests.only_own import only_own_tests

DEC = dt.datetime(2026, 12, 23, 6, tzinfo=dt.timezone.utc)
SENTENCE = "Write each cost on the day you pay it so the list stays easy to read later. "


def write_articles(folder, names, code):
    for name in names:
        (folder / f"{name}.md").write_text(
            f"# {name.replace('-', ' ').capitalize()}\n\n**Meta description:** {name.replace('-', ' ')} in simple steps.\n\n"
            + SENTENCE * 10 + f"\n\n## Use a sheet\n\nStart with this one: [the sheet](product:{code})\n", encoding="utf-8")


@unittest.skipUnless(mockups.available(), "Pillow and Poppler required")
class Site(ReadyPacksFixture):
    PACKS = ((51, "sheets"),)
    NAMES = ("a-cost-list", "b-weekly-check", "c-monthly-check", "d-simple-log", "z-january-reset")

    def setUp(self):
        super().setUp()
        tg_listed.set_listed(51, "https://example.gumroad.com/l/pack-51", self.db, NOW)
        self.folder = Path(self.products).parent / "articles"
        self.folder.mkdir()
        write_articles(self.folder, self.NAMES, "pack-51")
        write_articles(self.folder, ("e-other-product",), "pack-99")
        self.enterContext(mock.patch.object(site_articles, "ARTICLES_DIR", self.folder))
        self.site = self.products / "listed-site"

    def day(self, n):
        with mock.patch.object(auto, "local_day", return_value=(DEC + dt.timedelta(days=n)).date().isoformat()):
            listed_site.prepare(self.db, self.products)
        return sorted(p.name for p in (self.site / "blog").iterdir()) if (self.site / "blog").is_dir() else []

    def say(self, text):
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(CHAT)}):
            return tg_todo.handle(text, {"db_path": self.db, "chat_id": CHAT, "now": DEC})["text"]

    def test_one_question_then_three_a_day_january_first(self):
        self.assertEqual(self.day(0), [])                                   # nothing without the owner's Yes
        rows = [r for r in owner_todo.items(self.db, DEC) if r["kind"] == "articles"]
        self.assertEqual(len(rows), 1)
        self.assertIn("5 articles ready; rooju 3 publish", rows[0]["what"])
        self.assertTrue(rows[0]["why"].startswith("Z january reset; "), rows[0]["why"])
        self.assertIn("1 product live ayye varaku wait", self.say("Todo articles"))
        text = self.say(rows[0]["yes"])
        self.assertEqual(text.count("Next:"), 1)
        self.assertEqual([r for r in owner_todo.items(self.db, DEC) if r["kind"] == "articles"], [])
        self.assertEqual(site_articles.queue(self.db, DEC), [])             # no single rows in /list any more
        first = self.day(1)
        self.assertEqual(len(first), 3)
        self.assertIn("z-january-reset", first)
        self.assertEqual(self.day(1), first)                                # a second run of the same day adds none
        self.assertEqual(self.day(2), sorted(self.NAMES))
        self.assertEqual(self.day(3), sorted(self.NAMES))                   # the one without a live product waits
        sitemap = (self.site / "sitemap.xml").read_text()
        for name in self.NAMES:
            self.assertIn(f"/blog/{name}/", sitemap)
            self.assertIn("/listed-51/", (self.site / "blog" / name / "index.html").read_text())

    def test_no_and_owner_off_publish_nothing(self):
        self.day(0)
        self.say("Todo no articles")
        self.assertEqual(self.day(1), [])
        self.say("Todo yes articles")
        with mock.patch.object(guardrails, "automation_allowed", return_value=False):
            self.assertEqual(self.day(2), [])

    def test_a_rejected_article_never_comes_back_and_publish_job_releases_nothing(self):
        aid = site_articles.queue(self.db, DEC)[0]
        guardrails.decide(aid, False, self.db)
        self.day(0)
        self.say("Todo yes articles")
        listed_site.build(self.db, self.products / "public", self.products)   # the GitHub publish job
        self.assertFalse((self.products / "public" / "blog").exists())
        for n in range(1, 4):
            built = self.day(n)
        self.assertNotIn("a-cost-list", built)

    # ---- G
    def test_feed_files_exist_without_pillow_like_the_publish_job(self):
        listed_site.prepare(self.db, self.products)                          # the robot's own run has Pillow
        good = pinterest_rss.png_size(self.site / "pins" / "51.png")
        self.assertEqual(good, (1000, 1500))
        for ready in (True, False):
            public = self.products / f"public-{ready}"
            if not ready:
                (self.site / "pins" / "51.png").unlink()
            with mock.patch.dict(sys.modules, {"PIL": None}), \
                    mock.patch.object(listed_site.selltest_site.landing_page, "HAS_PILLOW", False):
                built = listed_site.build(self.db, public, self.products)
            self.assertEqual(built, ["listed-51"])
            feeds = list((public / "pins").glob("*.xml"))
            self.assertEqual(len(feeds), 1)
            item = ET.parse(feeds[0]).getroot().find("channel/item")
            size = pinterest_rss.png_size(public / "pins" / "51.png")
            media = item.find("{http://search.yahoo.com/mrss/}content")
            self.assertEqual((int(media.get("width")), int(media.get("height"))), size)
            self.assertEqual(size == (1000, 1500), ready)
            self.assertEqual(int(item.find("enclosure").get("length")), (public / "pins" / "51.png").stat().st_size)

    def test_site_check_says_zero_pin_feeds_and_setup_shows_only_a_live_feed(self):
        listed_site.prepare(self.db, self.products)
        url = pinterest_rss.owner_feeds(self.db)[0]["url"]          # U3: the six board feeds
        for key, value in (("site_health", {"state": "live"}), ("connected_public_channel", "@example"),
                           ("setup_bio_done", True), ("site_publish_result", {"state": "live"})):
            auto.put(key, value, self.db)
        live = {"feed": False}

        def fetch(link):
            if link == url:
                return (200, (self.site / "boards" / url.rsplit("/", 1)[1]).read_text()) if live["feed"] else (404, "")
            return 200, "<html>ok</html>"
        row = site_launch_check.run(self.db, fetch, self.site, NOW)
        self.assertIn("0 pin feeds live (6 built)", row["seo"])
        self.assertFalse(row["ok"])
        self.assertNotIn(url, owner_setup.reply(self.db)["text"])
        self.assertNotIn(url, pinterest_rss.owner_steps(self.db))
        self.assertEqual(pinterest_rss.todo_rows(self.db), [])
        live["feed"] = True
        row = site_launch_check.run(self.db, fetch, self.site, NOW)
        self.assertFalse([p for p in row["seo"] if "pin feeds" in p])
        self.assertIn(url, owner_setup.reply(self.db)["text"])
        self.assertEqual(len(pinterest_rss.todo_rows(self.db)), 1)

    def test_a_failed_feed_build_is_named_in_the_site_check(self):
        no_boards = mock.patch("pin_factory.build", side_effect=ValueError("x"))      # U3: neither these feeds nor the old ones
        no_boards.start()
        self.addCleanup(no_boards.stop)
        with mock.patch.object(pinterest_rss, "build", side_effect=ValueError("x")):
            listed_site.prepare(self.db, self.products)
        self.assertEqual(pinterest_rss.live_problem(self.db), "0 pin feeds (ValueError)")
        with mock.patch.object(pinterest_rss, "png_size", side_effect=ValueError("bad cover")):
            listed_site.prepare(self.db, self.products)
        self.assertEqual(pinterest_rss.live_problem(self.db), "0 pin feeds")


@only_own_tests
class SetupTicks(x26_setup_tests.Setup):
    def step(self, key):
        return next(r for r in owner_setup.steps(self.db) if r["key"] == key)

    def test_bio_and_name_tick_from_the_public_page(self):
        owner_setup.observe_store("<html><title>Someone</title> no bio </html>", self.db)
        self.assertFalse(self.step("bio")["done"])
        page = ('<title>Chilli Gavva</title><div data-page="{&quot;props&quot;:{&quot;bio&quot;:&quot;'
                + owner_setup.BIO + '&quot;}}"></div>')
        self.assertEqual(owner_setup.observe_store(page, self.db), ["bio", "name"])
        self.assertTrue(self.step("bio")["done"])
        self.assertIsNone(owner_setup.optional_step(self.db))
        owner_setup.observe_store("", self.db)
        self.assertTrue(self.step("bio")["done"])

    def test_the_daily_store_check_does_the_ticking(self):
        import public_store
        client = mock.Mock()
        client.list_products.return_value = []
        rows = [{"id": "p1", "name": "Planner", "published": True, "short_url": "https://example.gumroad.com/l/pack-1"}]
        with mock.patch("gumroad_retitle.live_products", return_value=rows):
            public_store.run(self.db, client, NOW, lambda url: "" if url.endswith("robots.txt") else
                             '<a href="https://example.gumroad.com/l/pack-1">Planner</a> ' + owner_setup.BIO)
        self.assertTrue(self.step("bio")["done"])

    def test_bing_import_has_a_done_button_and_name_is_optional_and_last(self):
        for key, value in (("site_health", {"state": "live"}), ("connected_public_channel", "@example"),
                           ("setup_bio_done", True), ("site_launch_check", {"verify": {"google": "live"}})):
            auto.put(key, value, self.db)
        owner_todo.mark_done("pinsrss", "connect", self.db)
        import google_verification
        google_verification.set_code("public-code-example", self.db)
        reply = self.call("/setup")
        self.assertIn("Import from Google Search Console", reply["text"])
        self.assertLessEqual(len(reply["text"].splitlines()), 5)
        self.assertNotIn("Optional", reply["text"])
        self.assertEqual(reply["keyboard"]["inline_keyboard"][0][0]["callback_data"], "Setup done bing")
        after = self.call("Setup done bing")
        self.assertEqual(owner_setup.card_line(self.db), "")                 # the optional step is never counted
        self.assertTrue(after["text"].startswith("Optional: "))
        self.assertLessEqual(len(after["text"].splitlines()), 5)
        self.assertEqual(self.call("Setup skip name")["text"], "Setup 7/7 ✅ anni ayyayi.\nNext: /todo")

    def test_buttons_go_through_the_real_callback_route(self):
        import telegram_inbox
        for data, key in (("Setup done bing", "setup_bing_done"), ("Setup skip name", "setup_name_done")):
            auto.put("site_health", {"state": "live"}, self.db)
            with mock.patch("telegram_inbox.send_text", return_value=True):
                telegram_inbox.handle_callback("TEST", int("1234" "5678"), data, self.db)
            self.assertTrue(auto.get(key, False, self.db), data)


if __name__ == "__main__":
    unittest.main()
