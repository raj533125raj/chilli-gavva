"""CTG-1 / CTG-2: the API's live list vs what a visitor sees on the public profile page (saved HTML fixtures,
fake fetch: no network). One evening line only when the numbers differ; /hidden names the products."""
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

import public_store  # noqa: E402
import truth_packs  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
NOW = dt.datetime(2026, 12, 9, 7, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


def page(name):
    return (FIXTURES / name).read_text()


class Compare(unittest.TestCase):
    def test_visible_links_from_saved_page(self):
        seen = public_store.visible_permalinks(page("public_store_9_of_12.html"))
        self.assertEqual(len(seen), 9)
        self.assertIn("pack-31", seen)
        self.assertNotIn("pack-41", seen)

    def test_nine_of_twelve_with_reason(self):
        result = public_store.compare(truth_packs.live_products(), page("public_store_9_of_12.html"))
        self.assertEqual((result["public"], result["api"]), (9, 12))
        self.assertEqual({h["id"] for h in result["hidden"]}, {"p41", "p62", "p70"})
        self.assertTrue(all("section" in h["reason"] for h in result["hidden"]))

    def test_lead_case_fifteen_pages_six_only_by_direct_link(self):
        codes = [12, 13, 15, 16, 17, 22, 30, 31, 32, 35, 41, 56, 57, 58, 62]
        rows = [dict(id=f"p{n}", name=f"Pack {n}", published=True, short_url=f"https://seller.gumroad.com/l/pack-{n}")
                for n in codes]
        rows.append(dict(id="p99", name="Old draft", published=False, short_url="https://seller.gumroad.com/l/pack-99"))
        hidden_codes = {12, 13, 15, 22, 30, 56}
        html_page = "".join(f'<a href="https://seller.gumroad.com/l/pack-{n}">x</a>' for n in codes if n not in hidden_codes)
        result = public_store.compare(rows, html_page)
        self.assertEqual((result["public"], result["api"]), (9, 15))
        self.assertEqual({h["id"] for h in result["hidden"]}, {f"p{n}" for n in hidden_codes} | {"p99"})
        self.assertIn("unpublished", next(h for h in result["hidden"] if h["id"] == "p99")["reason"])

    def test_detail_reasons_unpublished_deleted_and_paging(self):
        rows = truth_packs.live_products()
        details = {"p41": {"published": False}, "p62": {"published": True, "deleted": True}}
        result = public_store.compare(rows, page("public_store_9_of_12.html"), details)
        reasons = {h["id"]: h["reason"] for h in result["hidden"]}
        self.assertTrue(reasons["p41"].startswith("unpublished"))
        self.assertTrue(reasons["p62"].startswith("deleted"))
        paged = page("public_store_9_of_12.html").replace("</main>", '<button>Load more</button></main>')
        self.assertIn("max-per-page", public_store.compare(rows, paged)["hidden"][0]["reason"])

    def test_all_visible(self):
        result = public_store.compare(truth_packs.live_products(), page("public_store_12_of_12.html"))
        self.assertEqual((result["public"], result["api"], result["hidden"]), (12, 12, []))

    def test_profile_url_from_api_rows(self):
        self.assertEqual(public_store.profile_url(truth_packs.live_products()), "https://example.gumroad.com/")
        self.assertEqual(public_store.profile_url([]), "")


class DailyRun(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "robot.db")
        self.client = mock.Mock()
        self.client.list_products.return_value = truth_packs.live_products()
        self.client.get_product.side_effect = lambda pid: {"id": pid, "published": True}
        self.fetched = []

    def fetch(self, name):
        def get(url):
            self.fetched.append(url)
            if url.endswith("/robots.txt"):
                return "User-agent: *\nAllow: /\n"
            return page(name)
        return get

    def test_once_a_day_read_only_and_evening_line(self):
        result = public_store.run(self.db, self.client, NOW, self.fetch("public_store_9_of_12.html"))
        self.assertEqual((result["public"], result["api"]), (9, 12))
        # Q2-A-1 (old test changed): after robots + profile, each live product's own public page is read once too
        self.assertEqual(self.fetched[:2], ["https://example.gumroad.com/robots.txt", "https://example.gumroad.com/"])
        self.assertTrue(all("/l/" in url for url in self.fetched[2:]))
        first = len(self.fetched)
        public_store.run(self.db, self.client, NOW, self.fetch("public_store_9_of_12.html"))
        self.assertEqual(len(self.fetched), first)      # once a day
        self.assertEqual(public_store.evening_line(self.db, NOW), "Public lo 9/12 kanipistunnayi — /hidden")
        called = {c[0] for c in self.client.method_calls}
        self.assertLessEqual(called, {"list_products", "get_product"})   # never a write

    def test_no_line_when_numbers_match(self):
        public_store.run(self.db, self.client, NOW, self.fetch("public_store_12_of_12.html"))
        self.assertEqual(public_store.evening_line(self.db, NOW), "")

    def test_robots_disallow_means_no_page_read(self):
        def fetch(url):
            self.fetched.append(url)
            return "User-agent: *\nDisallow: /\n" if url.endswith("robots.txt") else page("public_store_9_of_12.html")
        self.assertIsNone(public_store.run(self.db, self.client, NOW, fetch))
        self.assertEqual(self.fetched, ["https://example.gumroad.com/robots.txt"])

    def test_fetch_error_saved_quietly(self):
        def fetch(url):
            raise OSError("offline")
        result = public_store.run(self.db, self.client, NOW, fetch)
        self.assertNotIn("api", result)   # robots unreachable is fine, page unreachable is an error
        self.assertEqual(public_store.evening_line(self.db, NOW), "")

    def test_hidden_command_through_call_plugins(self):
        public_store.run(self.db, self.client, NOW, self.fetch("public_store_9_of_12.html"))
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
            handled, reply = telegram_inbox.call_plugins("/hidden", "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled)
        self.assertIn("Public lo 9/12 kanipistunnayi", reply["text"])
        self.assertIn("Debt Payoff Tracker", reply["text"])
        self.assertTrue(reply["text"].splitlines()[-1].startswith("Next:"))

    def test_http_get_refuses_plain_http(self):
        with self.assertRaises(OSError):
            public_store.http_get("http://example.gumroad.com/")

    def test_live_gap_closed(self):
        self.assertEqual(public_store.visible_permalinks('<a href="https://example.gumroad.com/l/pack-31">x</a>'),
                         {"pack-31"})



class OfflineInTests(unittest.TestCase):
    def test_no_real_fetch_during_tests(self):
        import public_store
        from unittest import mock
        client = mock.Mock()
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(public_store, "http_get", side_effect=AssertionError("network in a test")):
            self.assertIsNone(public_store.run(os.path.join(tmp, "robot.db"), client))
        client.list_products.assert_not_called()

if __name__ == "__main__":
    unittest.main()
