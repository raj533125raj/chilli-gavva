"""W6-E-1 / E-2: the importer for Cowork pins, articles and channel posts, and the channel draft queue.
Every kind goes through the existing gates; hidden or unlisted product codes are dropped (posts, pins) or unlinked
(articles); every drop is printed. Channel posts and articles only reach /list as drafts."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

import cowork_channel  # noqa: E402
import guardrails  # noqa: E402
import import_cowork_content as importer  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 0, tzinfo=dt.timezone.utc)
FILLER = " ".join(["Write each row on the same day so the details stay fresh and easy to find later."] * 30)

PIN_FILE = """# E-1 — Pin texts

### Pin 1
- **Title** (55 chars): Job Application Tracker Spreadsheet for Remote Applicants
- **Description** (120 chars): A plain Excel log of each job you apply for, with dates and status. Personal use.
- **Board:** Job Search Tools

### Pin 2
- **Title** (40 chars): Monthly Bills Planner Sheet for Households
- **Description** (100 chars): One sheet to list each bill, its due date and the amount paid. Personal use.
"""


class PinsImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        src = self.dir / "src"
        src.mkdir()
        (src / "pack-58.md").write_text(PIN_FILE, encoding="utf-8")
        (src / "pack-12.md").write_text(PIN_FILE, encoding="utf-8")
        self.out = self.dir / "pin_texts.json"
        self.src = src

    def test_pin_lines_are_parsed(self):
        parsed = importer.parse_pin_file(PIN_FILE)
        self.assertEqual(len(parsed["titles"]), 2)
        self.assertEqual(parsed["titles"][0], "Job Application Tracker Spreadsheet for Remote Applicants")
        self.assertEqual(len(parsed["descriptions"]), 2)

    def test_hidden_product_pins_are_dropped_and_logged(self):
        imported, dropped = importer.import_pins(self.src, self.out, frozenset({"pack-12"}))
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertIn("pack-58", data)
        self.assertNotIn("pack-12", data)
        self.assertEqual(imported, 1)
        self.assertTrue(any(line.startswith("pack-12: hidden") for line in dropped), dropped)

    def test_existing_pin_entries_are_kept_for_other_products(self):
        self.out.write_text(json.dumps({"pack-17": {"titles": ["Old"], "descriptions": []}}), encoding="utf-8")
        importer.import_pins(self.src, self.out, frozenset())
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertEqual(data["pack-17"]["titles"], ["Old"])
        self.assertIn("pack-58", data)


class ChannelImport(unittest.TestCase):
    POSTS = """# D-1 — posts

**Post 1** · 17 Dec 2026 · tip only · 160 chars

Start your year-end money check with one page: list your bank accounts and the date each one is due.

**Post 2** · 18 Dec 2026 · soft link · 228 chars

Pick one day each month to look at your spending. If you want a ready sheet, the Pet Tracker is here: https://rajster3184.gumroad.com/l/pack-31

**Post 3** · 19 Dec 2026 · soft link · 228 chars

A hidden sheet is here: https://rajster3184.gumroad.com/l/pack-12

**Post 4** · 20 Dec 2026 · tip only · 90 chars

Pay $10 for the sheet and track it every week.
"""
    TABLE = """| Post | Day | Text (count shown) | Product link |
|---|---|---|---|
| 1 | Day 1 | Tip 1: Write each cost on the same day you pay it. (101) | no |
| 3 | Day 3 | Tip 3 for pet owners: keep one row per purchase. Pet Expense Tracker: https://rajster3184.gumroad.com/l/pack-31 | pack-31 |
"""

    def test_numbered_posts_and_table_rows_are_parsed(self):
        posts = importer.parse_channel(self.POSTS)
        self.assertEqual([p["n"] for p in posts], [1, 2, 3, 4])
        table = importer.parse_channel(self.TABLE)
        self.assertEqual([p["n"] for p in table], [1, 3])
        self.assertEqual(table[1]["codes"], ["pack-31"])
        self.assertEqual(table[0]["text"], "Tip 1: Write each cost on the same day you pay it.")

    def test_hidden_money_and_long_posts_are_dropped_and_store_urls_never_kept(self):
        posts = importer.parse_channel(self.POSTS)
        kept = {p["n"]: importer.clean_channel_post(p, frozenset({"pack-12"})) for p in posts}
        self.assertIsNone(kept[3][0])
        self.assertEqual(kept[3][1], "hidden or unlisted product link")
        self.assertIsNone(kept[4][0])                       # a money amount
        self.assertIsNotNone(kept[2][0])
        self.assertNotIn("http", kept[2][0]["text"])
        self.assertEqual(kept[2][0]["codes"], ["pack-31"])
        long_post = {"n": 9, "day": "x", "text": "word " * 80, "codes": []}
        self.assertIsNone(importer.clean_channel_post(long_post)[0])

    def test_import_writes_the_queue_file_with_a_drop_report(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "posts.md"
        src.write_text(self.POSTS, encoding="utf-8")
        out = Path(tmp.name) / "cowork_content" / "channel_posts.json"
        count, dropped = importer.import_channel([src], out, frozenset({"pack-12"}))
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(count, len(data))
        self.assertEqual([p["n"] for p in data], [1, 2])
        self.assertTrue(any("post 3" in line for line in dropped), dropped)


class ArticlesImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        src = self.dir / "src"
        src.mkdir()
        body = (f"{FILLER}\n\nSee the [pet tracker](https://rajster3184.gumroad.com/l/pack-31) for the sheet.\n\n"
                f"{FILLER}\n")
        (src / "good-article.md").write_text("# How to keep one monthly record\n\n**Meta description:** Keep one "
                                             "record each month.\n\n" + body, encoding="utf-8")
        (src / "hidden-link.md").write_text("# How to keep one weekly record\n\n**Meta description:** Keep one.\n\n"
                                            + body.replace("pack-31", "pack-12"), encoding="utf-8")
        (src / "short.md").write_text("# Short note\n\n**Meta description:** Short.\n\nToo short.\n", encoding="utf-8")
        self.src = src
        self.out = self.dir / "site_articles"

    def test_good_article_is_imported_and_short_one_is_not(self):
        imported, dropped = importer.import_articles([self.src], self.out, frozenset())
        names = sorted(p.name for p in self.out.glob("*.md"))
        self.assertIn("good-article.md", names)
        self.assertNotIn("short.md", names)
        self.assertEqual(imported, len([n for n in names]))
        self.assertTrue(any(line.startswith("short: NOT imported") for line in dropped), dropped)
        self.assertNotIn("gumroad.com", (self.out / "good-article.md").read_text(encoding="utf-8"))

    def test_hidden_product_link_is_unlinked_and_then_the_article_needs_another_link(self):
        imported, dropped = importer.import_articles([self.src], self.out, frozenset({"pack-12"}))
        self.assertFalse((self.out / "hidden-link.md").exists())
        self.assertTrue(any(line.startswith("hidden-link: NOT imported") for line in dropped), dropped)


class ChannelQueue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "robot.db")
        guardrails.connect(self.db).close()
        self.posts = Path(tmp.name) / "channel_posts.json"
        self.posts.write_text(json.dumps([{"n": n, "day": "17 Dec 2026", "text": f"Tip number {n} for a calm week.",
                                           "codes": []} for n in range(1, 8)]), encoding="utf-8")

    def test_posts_go_to_the_list_as_drafts_three_a_day(self):
        first = cowork_channel.queue(self.db, NOW, self.posts)
        self.assertEqual(len(first), 3)
        self.assertEqual(cowork_channel.queue(self.db, NOW, self.posts), [])          # today's cap is used
        second = cowork_channel.queue(self.db, NOW + dt.timedelta(days=1), self.posts)
        self.assertEqual(len(second), 3)
        with guardrails.connect(self.db) as conn:
            kinds = {r[0] for r in conn.execute("SELECT kind FROM approvals")}
            status = {r[0] for r in conn.execute("SELECT status FROM approvals")}
        self.assertEqual(kinds, {cowork_channel.KIND})
        self.assertEqual(status, {"pending"})

    def test_nothing_is_offered_to_the_channel_until_the_owner_approves(self):
        ids = cowork_channel.queue(self.db, NOW, self.posts)
        self.assertEqual(cowork_channel.approved_texts(self.db), [])
        with guardrails.connect(self.db) as conn:
            conn.execute("UPDATE approvals SET status='approved' WHERE id=?", (ids[0],))
        texts = cowork_channel.approved_texts(self.db)
        self.assertEqual(len(texts), 1)
        self.assertIn("Tip number 1", texts[0])


class PinsMerge(unittest.TestCase):
    def test_existing_texts_for_the_same_product_are_kept_and_new_ones_added(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "src"
        src.mkdir()
        (src / "pack-31.md").write_text(PIN_FILE, encoding="utf-8")
        out = Path(tmp.name) / "pin_texts.json"
        out.write_text(json.dumps({"pack-31": {"titles": ["Existing Title Sheet"], "descriptions": []}}), encoding="utf-8")
        importer.import_pins(src, out, frozenset())
        got = json.loads(out.read_text(encoding="utf-8"))["pack-31"]
        self.assertEqual(got["titles"][0], "Existing Title Sheet")
        self.assertIn("Job Application Tracker Spreadsheet for Remote Applicants", got["titles"])


if __name__ == "__main__":
    unittest.main()
