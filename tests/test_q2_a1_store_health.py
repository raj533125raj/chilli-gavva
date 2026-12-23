"""Q2-A-1: store health from every live product's PUBLIC page (17 Dec fixture). One /todo row per real problem
type (merged, <= 5), reachable through call_plugins; a done row never comes back for the same products; a new
product with the same problem makes a new row; hidden products are not repeated (public_store rows own them)."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gumroad_autolist as auto
import guardrails
import owner_todo
import public_store
import store_health
import tg_listed
from tests import q2_store_17dec as live

NOW = dt.datetime(2026, 12, 17, 9, 0, tzinfo=dt.timezone.utc)
CHAT = int("1234" "5678")


class StoreHealth(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        with guardrails.connect(self.db) as conn:
            for aid, name, _v, _c in live.ROWS:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,?,?,?,?)",
                             (aid, "public_draft", name, "x", "approved"))
        for aid, *_ in live.ROWS:
            self.assertTrue(tg_listed.set_listed(aid, live.url(aid), self.db, NOW)["ok"])
        self.pages = live.pages()
        self.fetched = []

    def fetch(self, url):
        self.fetched.append(url)
        if url.endswith("/robots.txt"):
            return "User-agent: *\nAllow: /\n"
        page = url[:-5] if url.endswith(".json") else url
        if page not in self.pages:
            raise OSError("404")
        if page != url:   # T5-K-1: the public data address holds the same product fields as the page
            import html
            import json
            import re
            data = html.unescape(re.search(r'data-page="([^"]+)"', self.pages[page])[1])
            return json.dumps(json.loads(data)["props"]["product"])
        return self.pages[url]

    def run_check(self, now=NOW):
        return store_health.run(self.db, live.api_rows(), self.fetch, now, visible=9)

    def test_page_facts_reads_the_public_page_data(self):
        facts = store_health.page_facts(live.product_page("Owners Expense Tracker Spreadsheet", 2, ["https://x/l/s"]))
        self.assertEqual((facts["name"], facts["covers"], facts["links"]), ("Owners Expense Tracker Spreadsheet", 2, ["https://x/l/s"]))
        self.assertIsNone(store_health.page_facts("<html>nothing</html>"))
        self.assertIsNone(store_health.page_facts('<div data-page="{not json"></div>'))

    def test_17_dec_real_problems(self):
        result = self.run_check()
        self.assertEqual((result["listed"], result["checked"], result["visible"]), (21, 21, 9))
        groups = store_health.by_problem(result)
        self.assertEqual({p["aid"] for p in groups["cover"]}, live.NO_COVER)
        self.assertEqual({p["aid"] for p in groups["title"]}, live.SAME_TITLE)
        self.assertNotIn("year", groups)          # no past year on 17 Dec
        self.assertNotIn("page", groups)          # every page opened
        self.assertNotIn("sample", groups)        # no sample links saved in this db
        self.assertEqual(len(self.fetched), 21)   # one GET per product, nothing else
        self.assertTrue(all(url.endswith(".json") for url in self.fetched))   # T5-K-1: no product page is opened
        self.assertIsNotNone(self.run_check())
        self.assertEqual(len(self.fetched), 21)   # once a day

    def test_sample_year_and_broken_page(self):
        with guardrails.connect(self.db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS sell_test_sample_links (approval_id INTEGER PRIMARY KEY, url TEXT NOT NULL)")
            conn.execute("INSERT INTO sell_test_sample_links VALUES(31, ?)", (live.HOST + "/l/pack-31-sample",))
            conn.execute("INSERT INTO sell_test_sample_links VALUES(36, ?)", (live.HOST + "/l/pack-36-sample",))
        self.pages = live.pages({36: [live.HOST + "/l/pack-36-sample?utm_source=site"]})   # 36 links its sample
        self.pages[live.url(22)] = live.product_page("2026 Students Goal-Tracking Planner", 1)
        del self.pages[live.url(15)]
        groups = store_health.by_problem(self.run_check())
        self.assertEqual([p["aid"] for p in groups["sample"]], [31])
        self.assertEqual([p["aid"] for p in groups["year"]], [22])       # 2026 in December = old for buyers
        self.assertEqual([p["aid"] for p in groups["page"]], [15])
        self.assertEqual(store_health.old_year("2026 Planner", dt.datetime(2026, 6, 1)), [])
        self.assertEqual(store_health.old_year("2025 Planner", dt.datetime(2026, 6, 1)), ["2025"])

    def test_todo_rows_merged_max_five_and_done_never_returns(self):
        self.run_check()
        rows = [r for r in owner_todo.items(self.db, NOW) if r["kind"] == "health"]
        self.assertEqual([r["key"].split(":")[0] for r in rows], ["cover", "title"])   # one row per problem type
        self.assertLessEqual(len(rows), 5)
        self.assertIn("7 product(s)", rows[0]["what"])
        self.assertIn("#32", rows[0]["what"])
        self.assertIn("Cover", rows[0]["why"])
        shown, _rest = owner_todo.shown_and_rest(self.db, NOW)
        self.assertLessEqual(len(shown), owner_todo.MAX_SHOWN)
        import telegram_inbox
        import tg_todo
        handled, reply = telegram_inbox.call_plugins("Todo done health cover", "t", CHAT, db_path=self.db, now=NOW,
                                                     plugins=[tg_todo])
        self.assertTrue(handled)
        self.assertIn("teesesanu", reply["text"])
        self.assertEqual([r["key"].split(":")[0] for r in owner_todo.items(self.db, NOW) if r["kind"] == "health"], ["title"])
        next_day = NOW + dt.timedelta(days=1)
        self.run_check(next_day)                  # same 7 products still without a cover: done row stays done
        self.assertEqual([r["key"].split(":")[0] for r in owner_todo.items(self.db, next_day) if r["kind"] == "health"], ["title"])
        self.pages[live.url(31)] = live.product_page("Owners Expense Tracker Spreadsheet", 0)   # NEW product lost its cover
        day3 = NOW + dt.timedelta(days=2)
        self.run_check(day3)
        keys = [r["key"].split(":")[0] for r in owner_todo.items(self.db, day3) if r["kind"] == "health"]
        self.assertEqual(keys, ["cover", "title"])
        handled, reply = telegram_inbox.call_plugins("Todo done health year", "t", CHAT, db_path=self.db, now=day3,
                                                     plugins=[tg_todo])
        self.assertIn("ippudu ledu", reply["text"])

    def test_public_store_run_reads_the_product_pages_once_a_day(self):
        client = mock.Mock()
        client.list_products.return_value = live.api_rows()
        client.get_product.side_effect = lambda pid: {"id": pid, "published": True}
        visible = [aid for aid, _n, shown, _c in live.ROWS if shown]
        self.pages[live.HOST + "/"] = "".join(f'<a href="{live.url(a)}">x</a>' for a in visible)
        with mock.patch("hidden_actions.decorate", side_effect=ValueError):
            result = public_store.run(self.db, client, NOW, self.fetch)
        self.assertEqual((result["public"], result["api"]), (9, 21))
        saved = auto.get(store_health.STATE_KEY, {}, self.db)
        self.assertEqual((saved["checked"], saved["visible"]), (21, 9))
        self.assertEqual(store_health.sunday_line(self.db), "Store: 9 visible / 21, 12 need fix — /todo")
        self.assertFalse(any(c[0].startswith(("update", "edit", "delete", "create")) for c in client.method_calls))


if __name__ == "__main__":
    unittest.main()
