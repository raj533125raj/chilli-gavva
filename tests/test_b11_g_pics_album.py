"""CC-BIG-11 G-1: /pics N sends ONE album per product, every picture BEFORE | AFTER side by side, with buttons
Approve / Reject / Approve all. Gumroad changes only after Approve, through the existing guarded
design_review.apply_approved (images only, max 3 a day). Fake API; reached through call_plugins."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

try:
    from PIL import Image
except ImportError:
    Image = None

import design_review  # noqa: E402
import guardrails  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import tg_pictures  # noqa: E402

NOW = dt.datetime(2026, 12, 15, 14, 0, tzinfo=dt.timezone.utc)
SAMPLE_CHAT_ID = int("1234" "5678")


class FakeAPI:
    def __init__(self):
        self.products = {}
        self.uploads = []

    def get_product(self, pid):
        return dict(self.products.setdefault(pid, {"id": pid, "name": "N", "price": 1, "published": True,
                                                   "short_url": f"https://example.gumroad.com/l/{pid}"}))

    def upload_image(self, pid, path, thumbnail=False):
        assert Path(path).is_file()
        self.uploads.append((pid, Path(path).name, thumbnail))

    def update_listing(self, *a, **k):
        raise AssertionError("text must never change here")


@unittest.skipUnless(Image, "Pillow required")
class PicsAlbum(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = str(self.root / "robot.db")
        guardrails.connect(self.db).close()
        self.before = []
        for name in ("cover.png", "preview-1.png"):
            Image.new("RGB", (1280, 720), (200, 200, 200)).save(self.root / name)
            self.before.append(str(self.root / name))
        self.after = []
        for i in range(7):
            path = self.root / f"after-{i}.png"
            Image.new("RGB", (1280, 1280 if i == 6 else 720), (30 * i, 90, 160)).save(path)
            self.after.append(str(path))
        self.after[-1] = str(Path(self.after[-1]).rename(self.root / "thumb-premium.png"))
        with design_review.connect(self.db) as conn:
            for aid in (12, 13, 14, 15):
                conn.execute("INSERT INTO design_reviews(aid,product_id,url,digest,folder,state,created) VALUES "
                             "(?,?,?,?,?,'pending','2026-12-15T09:00:00')",
                             (aid, f"p{aid}", f"https://example.gumroad.com/l/p{aid}", "same", str(self.root)))
        for target, value in (("design_review.before_images", self.before), ("design_review.after_images", self.after),
                              ("design_review._digest", "same"), ("design_review._folder", str(self.root))):
            patcher = mock.patch(target, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        self.sent = {"albums": [], "text": [], "photos": []}

    @staticmethod
    def size(path):
        with Image.open(path) as picture:
            return picture.size

    def call(self, text):
        import telegram_inbox
        fake = {"send_text": lambda t, keyboard=None: self.sent["text"].append((t, keyboard)) or True,
                "send_media_group": lambda paths, caption="": self.sent["albums"].append(
                    (caption, [self.size(p) for p in paths])) or True,
                "send_photo": lambda p, caption="": self.sent["photos"].append(caption) or True,
                "send_document": lambda p, caption="": True}
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins(text, "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
        self.assertTrue(handled, text)
        return reply

    def test_one_album_before_after_side_by_side_with_three_buttons(self):
        api = FakeAPI()
        self.call("/pics 12")
        self.assertEqual(len(self.sent["albums"]), 1)
        caption, sizes = self.sent["albums"][0]
        self.assertTrue(caption.startswith("Pack #12 BEFORE | AFTER"))
        self.assertEqual(len(sizes), 7)                        # cover + 5 previews + thumbnail
        self.assertTrue(all(w > h for w, h in sizes))          # two panels side by side
        text, keyboard = self.sent["text"][-1]
        self.assertEqual(keyboard, [["/pics approve 12", "/pics reject 12"], ["/pics approve all 4"]])
        self.assertEqual(design_review.apply_approved(self.db, api, NOW), [])   # nothing before Approve
        self.assertEqual(api.uploads, [])

    def test_approve_all_then_guarded_apply_three_a_day(self):
        reply = self.call("/pics approve all 4")
        self.assertIn("4 Packs kotha designs Approve ayyayi", reply["text"])
        self.assertEqual(design_review.pending(self.db), [])
        api = FakeAPI()
        self.assertEqual(len(design_review.apply_approved(self.db, api, NOW)), 3)
        self.assertEqual(len(design_review.apply_approved(self.db, api, NOW + dt.timedelta(days=1))), 1)
        self.assertTrue(all(name for _pid, name, _thumb in api.uploads))
        self.assertEqual(sum(1 for *_x, thumb in api.uploads if thumb), 4)

    def test_reject_changes_nothing_and_owner_off_blocks_apply(self):
        self.call("/pics reject 12")
        self.call("/pics approve 13")
        auto.put("owner_off", True, self.db)
        api = FakeAPI()
        self.assertEqual(design_review.apply_approved(self.db, api, NOW), [])
        self.assertEqual(api.uploads, [])
        self.assertEqual(design_review.review(12, self.db)["state"], "rejected")

    def test_side_by_side_marks_missing_live_pictures(self):
        out = self.root / "out"
        out.mkdir()
        paths = tg_pictures.side_by_side(self.before, self.after, out)
        self.assertEqual([Path(p).name for p in paths], [f"compare-{i}.jpg" for i in range(1, 8)])

    def test_parse(self):
        self.assertEqual(tg_pictures.parse_pics("/pics approve all 6"), ("approve_all", None, None))
        self.assertEqual(tg_pictures.parse_pics("pics approve all"), ("approve_all", None, None))
        self.assertEqual(tg_pictures.parse_pics("/pics approve 6"), ("approve", 6, None))


if __name__ == "__main__":
    unittest.main()
