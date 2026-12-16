"""P2-G-1: the 6 waiting designs go to the morning card as ONE album, once; buttons Approve all + one pair per
design; ONE reminder after 7 days; then quiet. 'Approve all' works through call_plugins (existing /pics path)."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import design_review  # noqa: E402
import guardrails  # noqa: E402

NOW = dt.datetime(2026, 12, 17, 3, 0, tzinfo=dt.timezone.utc)
CHAT = int("1234" "5678")
AIDS = (12, 13, 16, 17, 31, 35)


class MorningAlbum(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()
        self.covers = {}
        with design_review.connect(self.db) as conn:
            for aid in AIDS:
                folder = self.root / f"{aid}-pack"
                folder.mkdir()
                cover = folder / "new-cover.png"
                cover.write_bytes(b"png")
                self.covers[str(folder)] = [str(cover)]
                conn.execute("INSERT INTO design_reviews(aid,product_id,url,digest,folder,state,created) "
                             "VALUES(?,?,'u',?,?,'pending','2026-12-16T01:00:00')", (aid, f"p{aid}", f"d{aid}", str(folder)))
        for target, kw in (("design_review.after_images", {"side_effect": lambda f: self.covers.get(str(f), [])}),
                           ("design_review._digest", {"side_effect": lambda paths: "d" + Path(paths[0]).parent.name.split("-")[0]})):
            patch = mock.patch(target, **kw)
            patch.start()
            self.addCleanup(patch.stop)

    def day(self, n):
        return NOW + dt.timedelta(days=n)

    def test_one_album_once_then_one_reminder_after_7_days(self):
        album = design_review.morning_album(self.db, NOW)
        self.assertEqual(album["kind"], "new")
        self.assertEqual(len(album["paths"]), 6)                       # ONE album, one cover per design
        self.assertEqual(album["keyboard"][0], ["/pics approve all 6"])
        self.assertEqual(album["keyboard"][1:], [[f"/pics approve {a}", f"/pics reject {a}"] for a in AIDS])
        self.assertLessEqual(len(album["caption"].splitlines()), 5)
        design_review.mark_album_sent(album, self.db, NOW)
        for n in range(1, 7):
            self.assertIsNone(design_review.morning_album(self.db, self.day(n)))   # once: not again on day 1..6
        reminder = design_review.morning_album(self.db, self.day(7))
        self.assertEqual(reminder["kind"], "reminder")
        self.assertEqual(reminder["paths"], [])                        # a text line with buttons, no album again
        self.assertIn("Reminder (7 rojulu): 6 designs", reminder["caption"])
        design_review.mark_album_sent(reminder, self.db, self.day(7))
        for n in range(8, 30, 3):
            self.assertIsNone(design_review.morning_album(self.db, self.day(n)))   # one reminder only

    def test_not_marked_when_not_sent(self):
        self.assertIsNotNone(design_review.morning_album(self.db, NOW))
        self.assertIsNotNone(design_review.morning_album(self.db, NOW))   # nothing marked: shown again tomorrow

    def test_new_design_later_gets_its_own_album_only(self):
        design_review.mark_album_sent(design_review.morning_album(self.db, NOW), self.db, NOW)
        folder = self.root / "39-pack"
        folder.mkdir()
        (folder / "new-cover.png").write_bytes(b"png")
        self.covers[str(folder)] = [str(folder / "new-cover.png")]
        with design_review.connect(self.db) as conn:
            conn.execute("INSERT INTO design_reviews(aid,product_id,url,digest,folder,state,created) "
                         "VALUES(39,'p39','u','d39',?,'pending','2026-12-18T01:00:00')", (str(folder),))
        album = design_review.morning_album(self.db, self.day(1))
        self.assertEqual((album["kind"], len(album["paths"])), ("new", 1))
        self.assertEqual(album["keyboard"][0], ["/pics approve all 7"])

    def test_no_waiting_designs_no_album(self):
        with design_review.connect(self.db) as conn:
            conn.execute("UPDATE design_reviews SET state='approved'")
        self.assertIsNone(design_review.morning_album(self.db, NOW))

    def test_approve_all_button_through_call_plugins(self):
        import telegram_inbox
        import tg_pictures
        handled, reply = telegram_inbox.call_plugins("/pics approve all 6", "t", CHAT, db_path=self.db, now=NOW,
                                                     plugins=[tg_pictures])
        self.assertTrue(handled)
        self.assertIn("6 Packs kotha designs Approve ayyayi", reply["text"])
        self.assertIsNone(design_review.morning_album(self.db, NOW))


if __name__ == "__main__":
    unittest.main()
