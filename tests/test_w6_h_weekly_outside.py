"""W6-H-1: the robot's Monday outside check on saved HTML (no network): counts, titles, price, banned words,
garbled text, the comparison with last week, one /more line and /todo rows only for changes."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import gumroad_autolist as auto  # noqa: E402
import guardrails  # noqa: E402
import weekly_outside as wo  # noqa: E402

STORE = "https://seller.gumroad.com"
MON = dt.datetime(2026, 12, 21, 9, 0, tzinfo=dt.timezone.utc)   # a Monday
NEXT_MON = MON + dt.timedelta(days=7)


def store_page(codes):
    return "<html><body>" + "".join(f'<a href="https://seller.gumroad.com/l/{c}">x</a>' for c in codes) + "</body></html>"


def product_page(title, price="5", extra=""):
    return ("<html><head><title>x</title><script>var a=1</script></head><body><h1>" + title + "</h1>"
            "<p>Price $" + price + ". " + extra + "</p></body></html>")


class Fetch:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        if url.endswith("/robots.txt"):
            return ""
        if url not in self.pages:
            raise OSError("not here")
        return self.pages[url]


class WeeklyOutside(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def pages(self, title31="Pet Expense Tracker Spreadsheet", extra=""):
        return {
            STORE + "/": store_page(["pack-31", "pack-35", "pack-37", "pack-90"]),
            STORE + "/l/pack-31": product_page(title31, extra=extra),
            STORE + "/l/pack-35": product_page("Event Vendor List Sheet"),
            STORE + "/l/pack-37": product_page("Families Budget Spreadsheet"),
            STORE + "/l/pack-90": product_page("Resume Pack"),
        }

    def test_first_run_reads_count_titles_and_price_and_changes_nothing_yet(self):
        fetch = Fetch(self.pages())
        result = wo.run(self.db, MON, fetch=fetch, store_url=STORE)
        self.assertEqual(result["shown"], 4)
        self.assertEqual(len(result["pages"]), wo.SAMPLE_SIZE)
        first = next(iter(result["pages"].values()))
        self.assertEqual(first["price"], "5")
        self.assertEqual(result["changes"], [])
        self.assertEqual(wo.line(self.db), "")
        self.assertTrue(all(u.startswith(STORE) for u in fetch.calls))   # only the store and its own product pages

    def test_second_run_same_week_does_not_fetch_again(self):
        wo.run(self.db, MON, fetch=Fetch(self.pages()), store_url=STORE)
        again = Fetch(self.pages())
        wo.run(self.db, MON + dt.timedelta(days=2), fetch=again, store_url=STORE)
        self.assertEqual(again.calls, [])

    def test_a_changed_title_price_and_banned_word_show_as_changes_for_next_week(self):
        wo.run(self.db, MON, fetch=Fetch(self.pages()), store_url=STORE)
        changed = self.pages(title31="Owners Expense Tracker Spreadsheet", extra="Guaranteed savings, best value.")
        changed[STORE + "/l/pack-35"] = product_page("Event Vendor List Sheet", price="7")
        result = wo.run(self.db, NEXT_MON, fetch=Fetch(changed), store_url=STORE)
        joined = "; ".join(result["changes"])
        self.assertIn("pack-31 title changed", joined)
        self.assertIn("pack-31 banned words: best, guarantee", joined)
        self.assertIn("price 5 -> 7", joined)
        self.assertTrue(wo.line(self.db).startswith("Outside check: "))
        self.assertEqual(wo.todo_rows(self.db), result["changes"])

    def test_shown_count_change_is_reported(self):
        wo.run(self.db, MON, fetch=Fetch(self.pages()), store_url=STORE)
        smaller = self.pages()
        smaller[STORE + "/"] = store_page(["pack-31", "pack-35"])
        result = wo.run(self.db, NEXT_MON, fetch=Fetch(smaller), store_url=STORE)
        self.assertIn("shown 4 -> 2", result["changes"])

    def test_page_that_does_not_load_is_written_as_an_error_not_a_guess(self):
        fetch = Fetch({})   # nothing loads
        result = wo.run(self.db, MON, fetch=fetch, store_url=STORE)
        self.assertEqual(result, {"week": wo.week_key(MON), "error": "OSError"})
        self.assertEqual(wo.line(self.db), "")

    def test_sample_rotates_by_week(self):
        codes = [f"pack-{n}" for n in range(10)]
        self.assertNotEqual(wo.sample_codes(codes, "2026-W51"), wo.sample_codes(codes, "2026-W52"))
        self.assertEqual(len(wo.sample_codes(codes, "2026-W51")), wo.SAMPLE_SIZE)


class TodoRow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()

    def test_changes_make_one_todo_row_and_done_removes_it(self):
        import owner_todo
        import tg_todo
        wo.run(self.db, MON, fetch=Fetch(WeeklyOutside.pages(self)), store_url=STORE)
        changed = WeeklyOutside.pages(self, title31="Owners Expense Tracker Spreadsheet")
        wo.run(self.db, NEXT_MON, fetch=Fetch(changed), store_url=STORE)
        rows = [i for i in owner_todo._all(self.db, NEXT_MON) if i["kind"] == "outside"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(owner_todo.counts(self.db, NEXT_MON)["owner"]["outside"], 1)
        tg_todo.handle("todo done outside", {"db_path": self.db, "now": NEXT_MON})
        self.assertEqual(owner_todo.counts(self.db, NEXT_MON).get("done"), {"outside": 1})

    def test_no_changes_no_todo_row(self):
        import owner_todo
        wo.run(self.db, MON, fetch=Fetch(WeeklyOutside.pages(self)), store_url=STORE)
        self.assertEqual([i for i in owner_todo._all(self.db, MON) if i["kind"] == "outside"], [])


if __name__ == "__main__":
    unittest.main()
