"""V3-G: /shelves through the real plugin road, one task at a time; links, sales and the quiet evening line with a faked clock."""
import datetime as dt
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

try:
    import PIL  # noqa: F401
except ImportError:
    PIL = None
import book_pages
import ebook_words
import money_card
import second_shelves as s
import telegram_inbox

NOW = dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc)
BOOKS = len(ebook_words.BOOKS)
PACKS = {"focus sheets": "/none/11-focus", "craft fair": "/none/12-fair", "time block": "/none/10-time"}


class Desk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.db = str(self.dir / "test.db")
        for patch in (mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "77", "CHILLI_DB": self.db}), mock.patch.object(s, "packs", lambda products_dir=None: dict(PACKS))):
            patch.start()
            self.addCleanup(patch.stop)

    def say(self, text, chat="77", now=NOW):
        self.sent = []

        def keep(token, chat_id, path, caption="", **k):
            self.sent.append((Path(path).name, Path(path).read_bytes(), caption))
            return True
        with mock.patch.object(telegram_inbox, "send_document", keep), mock.patch.object(telegram_inbox, "send_photo", keep), \
                mock.patch.object(telegram_inbox, "_send_text_kw", lambda *a, **k: self.sent.append(("text", a[2], "")) or True):
            done, reply = telegram_inbox.call_plugins(text, "t", chat, db_path=self.db, now=now, plugins=None)
        said = (reply or {}).get("text", "") if done else None
        if chat == "77" and said is not None:
            lines = said.splitlines()
            self.assertLessEqual(len(lines), 5, said)
            self.assertEqual(sum("Next:" in x for x in lines), 1, said)
            self.assertTrue(lines[-1].startswith("Next:"), said)
        return said


class Tasks(Desk):
    @unittest.skipUnless(PIL, "Pillow needed")
    def test_a_real_book_folder_from_go_to_live(self):
        said = self.say("/shelves")
        self.assertIn(f"Google Play Books {BOOKS}/0/0", said)
        self.assertIn("itch.io 3/0/0", said)
        said = self.say("/shelves go")
        self.assertIn("Google Play Books: A Year of Small Budgets", said)
        self.assertEqual([n for n, _d, _c in self.sent], ["cover.jpg", "google-small-budgets.zip", "google-small-budgets-copy-page.html"])
        (self.dir / "x.zip").write_bytes(self.sent[1][1])
        with zipfile.ZipFile(self.dir / "x.zip") as z:
            self.assertEqual(sorted(Path(n).name for n in z.namelist()), ["UPLOAD.html", "book.epub", "cover.jpg"])
        self.assertIn("check lo", self.say("/shelves done"))
        said = self.say("/shelves done https://play.google.com/store/books/details/Our_Book?hl=en&id=AbCd_12345&utm_source=me")
        self.assertIn("live", said)
        self.assertEqual(s.book_links(self.db), {"small-budgets": {"Google Play Books": "https://play.google.com/store/books/details?id=AbCd_12345"}})
        self.assertEqual(book_pages.shop_links({"db": self.db}, "small-budgets"), s.book_links(self.db)["small-budgets"])
        self.assertIn(f"{BOOKS}/0/0", self.say("/shelves").split("Kindle")[1])
        self.assertEqual(s.task(self.db, NOW)["item"], "calm-job-search")

    def test_the_task_stays_the_same_and_the_week_has_a_limit(self):
        self.say("/shelves kindle")
        first = s.task(self.db, NOW)
        self.assertEqual(first, s.task(self.db, NOW))
        self.say("/shelves done")
        s.task(self.db, NOW)
        self.assertIn("inka 0", self.say("/shelves done"))
        self.assertNotEqual(s.task(self.db, NOW)["place"], "kindle")
        self.assertEqual(s.left_this_week("kindle", self.db, NOW + dt.timedelta(days=4)), 2)      # Amazon counts from Sunday
        self.say("/shelves back")
        self.assertEqual(s.left_this_week("kindle", self.db, NOW), 1)

    def test_skip_and_nothing_left(self):
        for place in ("google", "kindle", "itch", "pothi"):
            self.assertIn(f"/shelves {place}", self.say("/shelves skip"))
        self.assertIsNone(s.task(self.db, NOW))
        self.assertIn("account ready", self.say("/shelves go"))
        self.assertIn("open pani ledu", self.say("/shelves done"))
        self.say("/shelves itch")
        self.assertEqual(s.task(self.db, NOW), {"place": "itch", "item": "focus sheets", "title": s.titles("pack")["focus sheets"]})

    def test_every_pack_name_has_a_page(self):
        self.assertLessEqual(set(PACKS), set(s.titles("pack")))

    def test_links_of_other_sites_are_refused(self):
        for bad in ("https://evil.example.com/?u=https://a.itch.io/b", "http://a.itch.io/b", "https://itch.io.example.com/x", "https://pothi.com.example.com/abc", "javascript:alert(1)",
                    "https://play.google.com/store/apps/details?id=com.example", "https://a.itch.io/b c"):
            self.assertEqual(s.place_of_link(bad), "", bad)
        self.assertEqual(s.clean_link("itch", "https://chilli.itch.io/focus-sheets?ref=x"), "https://chilli.itch.io/focus-sheets")
        self.assertEqual(s.clean_link("pothi", "https://store.pothi.com/book/ebook-a-b/?x=1"), "https://store.pothi.com/book/ebook-a-b")
        self.assertIn("link la ledu", self.say("/shelves done https://example.com/x"))

    def test_strangers_and_wrong_words(self):
        for text in ("/shelves", "/shelves go", "/shelves price"):
            answer = self.say(text, chat="5")
            self.assertNotIn("4.99", str(answer))
            self.assertFalse([x for x in self.sent if x[0].endswith(".zip")])
        self.assertIn("ardham kaledu", self.say("/shelves fly"))
        self.assertIn("4.99", self.say("/shelves price small-budgets"))
        self.assertIn("book ledu", self.say("/shelves price nothing"))


class Sales(Desk):
    def test_reading_numbers(self):
        for text, want in (("itch 2", ("itch", 2, False)), ("2 pothi", ("pothi", 2, False)), ("Kindle dashboard\nUnits sold\n7\nRoyalties $ 12.40", ("kindle", 7, True)),
                           ("itch.io purchases: 3 revenue $30", ("itch", 3, True)), ("google sales 4 units 5", ("google", None, True)), ("google 12.40", ("google", None, False)),
                           ("3", ("", 3, False)), ("itch revenue $30", ("itch", None, False))):
            self.assertEqual(s.read_sale(text), want, text)

    def test_sales_reach_the_money_card_and_a_total_is_not_added_twice(self):
        self.assertIn("2 kotha", self.say("/shelves sale itch 2"))
        self.assertIn("3 kotha", self.say("/shelves sale itch.io purchases: 5"))
        self.assertIn("kotha sales levu", self.say("/shelves sale itch.io purchases: 5"))
        self.assertIn("1 kotha", self.say("/shelves sale\nPothi.com\nCopies 1"))
        day = NOW.date().isoformat()
        self.assertEqual(money_card.others(day, day, self.db), {"Itch.io": 5, "Pothi.com": 1})
        self.assertIn("Sales: 6", self.say("/shelves"))
        self.assertIn("number kavali", self.say("/shelves sale itch"))


class Evening(Desk):
    def test_only_when_something_changed(self):
        self.assertEqual(s.evening_line(self.db, NOW), "")
        s.run(self.db, NOW)
        line = s.evening_line(self.db, NOW)
        self.assertIn(f"{BOOKS + len(PACKS)} titles", line)
        self.assertNotIn("\n", line)
        s.mark_reported(self.db)
        s.run(self.db, NOW + dt.timedelta(days=9))
        self.assertEqual(s.evening_line(self.db, NOW + dt.timedelta(days=9)), "")
        s.mark("pothi", "study-plans", "uploaded", self.db, NOW)
        self.assertIn("check lo 1, live 0", s.evening_line(self.db, NOW))
        self.say("/shelves later")
        self.assertEqual(s.evening_line(self.db, NOW), "")


if __name__ == "__main__":
    unittest.main()
