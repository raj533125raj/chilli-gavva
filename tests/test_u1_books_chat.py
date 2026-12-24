"""U1-F, U1-G, U1-J: price helper, /books through the real plugin road, the weekly line and the calendar with a faked clock."""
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
import kdp_books
import kdp_desk
import kdp_rules
import telegram_inbox

UTC = dt.timezone.utc
XMAS = dt.datetime(2026, 12, 24, 10, tzinfo=UTC)


class Desk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.db = str(self.dir / "test.db")
        env = mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": "77", "CHILLI_DB": self.db})
        env.start()
        self.addCleanup(env.stop)

    def say(self, text, chat="77", now=XMAS):
        self.sent = []
        plugin = telegram_inbox.discover_plugins()

        def keep(token, chat_id, path, caption="", **k):
            data = Path(path).read_bytes()
            self.sent.append((Path(path).name, data, caption))
            return True
        with mock.patch.object(telegram_inbox, "send_document", keep), mock.patch.object(telegram_inbox, "send_photo", keep), \
                mock.patch.object(telegram_inbox, "_send_text_kw", lambda *a, **k: self.sent.append(("text", a[2], "")) or True):
            done, reply = telegram_inbox.call_plugins(text, "t", chat, db_path=self.db, now=now, plugins=None)
        return (reply or {}).get("text", "") if done else None


class Price(unittest.TestCase):
    def test_never_a_price_under_the_line(self):
        for trim in kdp_rules.TRIMS:
            for count in range(110, 161, 2):
                best = kdp_desk.suggest(trim, count)
                self.assertGreaterEqual(best, kdp_rules.RATE_LINE)
                self.assertGreaterEqual(kdp_rules.royalty(best, trim, count), kdp_desk.FAIR_SHARE * best)
                low, mid, high = kdp_desk.price_table(trim, count)
                self.assertEqual((low[2], mid[2], high[2]), (False, True, True))
                self.assertLess(low[1], mid[1])


@unittest.skipUnless(PIL, "Pillow needed")
class Chat(Desk):
    def good(self, text):
        self.assertTrue(text)
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 5, text)
        self.assertEqual(sum("Next:" in x for x in lines), 1, text)
        self.assertTrue(lines[-1].startswith("Next:"), text)

    def test_shelf_and_files(self):
        said = self.say("/books")
        self.good(said)
        self.assertIn(f"ready {len(kdp_books.SHELF)}", said)
        self.assertIn("/books 5 pampandi", said)      # 24 December: too late to start with a 2027 planner
        said = self.say("/books 8")
        self.good(said)
        names = [s[0] for s in self.sent]
        self.assertEqual(names, ["front.png", "amazon-book-08-car-log.zip"])
        pack = self.dir / "x.zip"
        pack.write_bytes(self.sent[1][1])
        with zipfile.ZipFile(pack) as z:
            self.assertEqual(sorted(z.namelist()), ["UPLOAD.txt", "cover.pdf", "inside.pdf"])
            self.assertIn("List price: 9.99 USD", z.read("UPLOAD.txt").decode())
        for _, _, caption in self.sent:
            self.assertLessEqual(len(caption.splitlines()), 5)

    def test_from_ready_to_sold(self):
        self.good(self.say("/books 8 sale"))
        self.assertEqual(kdp_desk.rows(self.db), {})
        self.good(self.say("/books 8 done"))
        self.assertEqual(kdp_desk.left_this_week(self.db, XMAS), 1)
        self.assertIn("Adi Amazon book link la ledu", self.say("/books 8 done https://amazon.example.com/dp/B0ABCDEF12"))
        said = self.say("/books 8 done https://www.amazon.com/Car-Log/dp/B0ABCDEF12/ref=sr_1?tag=someone")
        self.good(said)
        self.assertIn("https://www.amazon.com/dp/B0ABCDEF12", said)
        self.assertNotIn("someone", said)
        self.say("/books 8 sale")
        self.assertIn("mottham sales 2", self.say("/books 8 sale"))
        self.assertIn("mottham sales 1", self.say("/books 8 sale undo"))
        said = self.say("/books")
        self.good(said)
        self.assertIn("live 1, sales 1", said)
        self.say("/books 9 done")
        self.assertIn("Ee vaaram 2 books ayipoyayi", self.say("/books"))
        self.assertEqual(kdp_desk.left_this_week(self.db, XMAS + dt.timedelta(days=4)), 2)
        self.good(self.say("/books 9 back"))
        self.assertEqual(kdp_desk.left_this_week(self.db, XMAS), 1)

    def test_price_is_private_and_warns(self):
        said = self.say("/books 8 price")
        self.good(said)
        self.assertIn("9.99 -> 3.62", said)
        self.assertIn("50 %", said)
        self.assertIn("takkuva rate", self.say("/books 8 price 9.50"))
        self.assertIn("ila rayandi", self.say("/books 8 price abc"))
        for text in ("/books", "/books 8", "/books 8 price"):
            answer = self.say(text, chat="5")
            self.assertNotIn("3.62", str(answer))
            self.assertFalse([s for s in self.sent if s[0].endswith(".zip")])

    def test_wrong_numbers(self):
        for text in ("/books 0", "/books 99", "/books 3 fly", "/books hello"):
            self.good(self.say(text))
            self.assertFalse(self.sent)


class Weekly(Desk):
    def test_one_line_a_week_and_quiet_when_asked(self):
        self.assertEqual(kdp_books.evening_line(self.db, XMAS), "")
        kdp_books.run(self.db, XMAS)
        line = kdp_books.evening_line(self.db, XMAS)
        self.assertIn("/books later", line)
        self.assertNotIn("\n", line)
        kdp_books.mark_reported(self.db, XMAS)
        for days, want in ((1, False), (6, False), (7, True)):
            kdp_books.run(self.db, XMAS + dt.timedelta(days=days))
            self.assertEqual(bool(kdp_books.evening_line(self.db, XMAS + dt.timedelta(days=days))), want, days)
        kdp_desk.note("quiet", "yes", self.db)
        kdp_books.run(self.db, XMAS + dt.timedelta(days=30))
        self.assertEqual(kdp_books.evening_line(self.db, XMAS + dt.timedelta(days=30)), "")


class Calendar(Desk):
    def first(self, *day):
        return [r["n"] for r in kdp_desk.book_calendar(self.db, dt.datetime(*day, tzinfo=UTC))]

    def test_dated_books_come_first_and_leave_in_time(self):
        dated = [n for n, b in enumerate(kdp_books.SHELF, 1) if b.get("year")]
        self.assertEqual(self.first(2026, 12, 8)[:4], dated)          # live by 5 January even when the check takes 4 weeks
        make = [b["make"] for b in kdp_books.SHELF]
        for day in ((2026, 12, 24), (2027, 1, 3)):                    # too late for four of them: one tries, the season's books lead
            order = self.first(*day)
            self.assertEqual([make[n - 1] for n in order[:3]], ["income_expense", make[0], "garden_log"])
            self.assertEqual(order[-3:], dated[1:])
        self.assertEqual(self.first(2027, 1, 4)[-4:], dated)          # Amazon's check would end after January
        self.assertEqual(self.first(2027, 1, 31)[-4:], dated)
        for day in ((2027, 2, 1), (2027, 5, 31)):
            self.assertFalse(set(self.first(*day)) & set(dated))
        self.assertEqual(self.first(2027, 6, 1)[:4], dated)
        shelf = kdp_desk.shelf(self.db, dt.datetime(2027, 9, 1, tzinfo=UTC))
        self.assertIn("2028", shelf[0]["title"])
        self.assertEqual(shelf[0]["key"], "planner_2028")

    def test_seasons(self):
        def lead(make, *day):
            order = [kdp_books.SHELF[n - 1]["make"] for n in self.first(*day)]
            return order.index(make)
        self.assertLess(lead("garden_log", 2027, 2, 10), lead("job_search", 2027, 2, 10))
        self.assertLess(lead("kids_reading", 2027, 5, 1), lead("car_log", 2027, 5, 1))
        self.assertGreater(lead("garden_log", 2027, 8, 1), lead("car_log", 2027, 8, 1))

    @unittest.skipUnless(PIL, "Pillow needed")
    def test_next_year_is_a_real_book(self):
        for n in (1, 4):
            folder = kdp_books.build(n, self.dir, 2028)
            self.assertEqual(kdp_rules.check_book(folder), [])
            words = (folder / "UPLOAD.txt").read_text()
            self.assertIn("2028", words)
            self.assertNotIn("2027", words)


if __name__ == "__main__":
    unittest.main()
