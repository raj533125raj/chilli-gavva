"""CVD-1: the owner sees new designs first (/pics N before|after + Approve/Reject); nothing changes on
Gumroad until Approve; approved -> covers/previews only, max 3 a day, same link. Fake Gumroad API; the
plugin is reached through telegram_inbox.call_plugins with fake send functions."""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import design_review
import gumroad_autolist as auto
import tg_pictures

try:
    import mockups
    from PIL import Image
    READY = mockups.available()
except Exception:
    READY = False

SAMPLE_CHAT_ID = int("1234" "5678")
NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.timezone.utc)
_ROOT = None
_BUILT = None


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cvd1_")


def tearDownModule():
    global _BUILT
    shutil.rmtree(_ROOT, ignore_errors=True)
    _BUILT = None                  # the cached pack lived in _ROOT


def built_pack():
    global _BUILT
    if _BUILT is None:
        import product_builder as pb
        import test_mockups as fixture
        out = os.path.join(_ROOT, "built")
        os.makedirs(out)
        niche = "ADHD Planners Agent"
        spec, reason = pb.parse_spec(fixture._reply("adhd", fixture.REPLIES[niche]), niche)
        assert reason is None, reason
        _BUILT = Path(out) / pb.build_product(spec, 12, out)
    return _BUILT


class FakeClient:
    def __init__(self, change_name=False, fail=False):
        self.product = {"id": "p12", "name": "Calm Planner", "description": "d", "price": 700,
                        "short_url": "https://example.gumroad.com/l/calm", "published": True, "covers": []}
        self.uploads, self.change_name, self.fail = [], change_name, fail

    def get_product(self, pid):
        assert pid == "p12"
        return dict(self.product)

    def upload_image(self, pid, path, thumbnail=False):
        if self.fail:
            from gumroad_api import APIError
            raise APIError("upload fail")
        self.uploads.append((pid, Path(path).name, thumbnail))
        if self.change_name:
            self.product["name"] = "Changed"

    def update_listing(self, *a, **k):     # never allowed here
        raise AssertionError("listing text must not change")

    update_product = update_listing


def fake_images(folder):
    """Candidate files as the drawing step writes them (tiny PNGs, for the flow tests)."""
    from PIL import Image as _Image
    import premium_covers
    import sell_previews
    prem = Path(folder) / "premium"
    (prem / "previews").mkdir(parents=True, exist_ok=True)
    for i, name in enumerate([premium_covers.FILES["cover"], premium_covers.FILES["thumb"]]):
        _Image.new("RGB", (600, 600) if "thumb" in name else (1280, 720), (10 * i, 80, 90)).save(prem / name)
    for i, name in enumerate(sell_previews.NAMES):
        _Image.new("RGB", (1280, 720), (20, 30 + i, 40)).save(prem / "previews" / name)
    _Image.new("RGB", (1280, 720), (200, 200, 200)).save(Path(folder) / "cover.png")
    _Image.new("RGB", (1280, 720), (190, 200, 200)).save(Path(folder) / "preview-1.png")


@unittest.skipUnless(READY, "needs Pillow")
class FlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="flow_", dir=_ROOT))
        self.db = str(self.tmp / "robot.db")
        self.products = self.tmp / "products"
        self.folder = self.products / "upload" / "12-calm-planner"
        self.folder.mkdir(parents=True)
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES (12,1,'2026-12-01','listed','p12',"
                         "'https://example.gumroad.com/l/calm','planner','Calm Planner')")
        auto.put("enabled", True, self.db)
        auto.put("probe", {"ok": True}, self.db)
        draw = mock.patch.object(design_review, "_draw", side_effect=lambda folder, tmp: fake_images(folder))
        draw.start()
        self.addCleanup(draw.stop)

    def test_prepare_then_nothing_changes_until_approve(self):
        self.assertEqual(design_review.prepare(self.db, self.products, NOW), [12])
        self.assertEqual(design_review.prepare(self.db, self.products, NOW), [])      # one open review per pack
        self.assertEqual(design_review.evening_line(self.db, NOW), "1 kotha designs ready — /pics 12")
        client = FakeClient()
        self.assertEqual(design_review.apply_approved(self.db, client, NOW), [])       # pending: nothing uploaded
        self.assertEqual(client.uploads, [])
        self.assertEqual(design_review.decide(12, True, self.db, NOW), "approved")
        self.assertEqual(design_review.apply_approved(self.db, client, NOW), [12])
        names = [n for _, n, thumb in client.uploads if not thumb]
        self.assertEqual(names[0], "cover-premium.png")
        self.assertEqual(len(names), 6)                                                 # cover + 5 previews
        self.assertEqual([n for _, n, thumb in client.uploads if thumb], ["thumb-premium.png"])
        self.assertIn("Gumroad lo kotha photos: #12", design_review.evening_line(self.db, NOW))
        design_review.mark_reported(self.db)
        self.assertEqual(design_review.evening_line(self.db, NOW), "")

    def test_reject_is_final_for_the_same_designs(self):
        design_review.prepare(self.db, self.products, NOW)
        self.assertEqual(design_review.decide(12, False, self.db, NOW), "rejected")
        client = FakeClient()
        self.assertEqual(design_review.apply_approved(self.db, client, NOW), [])
        self.assertEqual(client.uploads, [])
        self.assertEqual(design_review.prepare(self.db, self.products, NOW + dt.timedelta(days=1)), [])

    def test_guard_stops_when_the_listing_changes_or_switch_is_off(self):
        design_review.prepare(self.db, self.products, NOW)
        design_review.decide(12, True, self.db, NOW)
        auto.put("enabled", False, self.db)                                             # /autolist off
        client = FakeClient()
        self.assertEqual(design_review.apply_approved(self.db, client, NOW), [])
        self.assertEqual(client.uploads, [])
        auto.put("enabled", True, self.db)
        changed = FakeClient(change_name=True)
        self.assertEqual(design_review.apply_approved(self.db, changed, NOW), [])
        self.assertEqual(design_review.review(12, self.db)["state"], "failed")
        self.assertIn("photos update aagindi: #12", design_review.evening_line(self.db, NOW))

    def test_max_three_a_day(self):
        with auto.connect(self.db) as conn:
            for aid in (13, 14, 15, 16):
                conn.execute("INSERT INTO gumroad_attempts VALUES (?,1,'2026-12-01','listed','p12',"
                             "'https://example.gumroad.com/l/calm','planner','T')", (aid,))
                (self.products / "upload" / f"{aid}-pack").mkdir(parents=True)
        made = design_review.prepare(self.db, self.products, NOW)
        self.assertEqual(len(made), 3)
        for aid in made:
            design_review.decide(aid, True, self.db, NOW)
        client = FakeClient()
        self.assertEqual(len(design_review.apply_approved(self.db, client, NOW)), 3)
        more = design_review.prepare(self.db, self.products, NOW + dt.timedelta(days=1))
        self.assertEqual(len(more), 2)

    def test_files_changed_after_the_owner_saw_them(self):
        design_review.prepare(self.db, self.products, NOW)
        Image.new("RGB", (1280, 720), (1, 2, 3)).save(self.folder / "premium" / "cover-premium.png")
        self.assertEqual(design_review.decide(12, True, self.db, NOW), "changed")
        self.assertEqual(design_review.review(12, self.db)["state"], "pending")

    def test_plugin_before_after_and_buttons_through_call_plugins(self):
        design_review.prepare(self.db, self.products, NOW)
        import telegram_inbox
        sent = {"text": [], "albums": [], "photos": []}
        fake_ctx = {
            "send_text": lambda text, keyboard=None: sent["text"].append((text, keyboard)) or True,
            "send_media_group": lambda paths, caption="": sent["albums"].append((caption, len(paths))) or True,
            "send_photo": lambda path, caption="": sent["photos"].append(caption) or True,
            "send_document": lambda path, caption="": True,
        }
        real = telegram_inbox.build_plugin_ctx

        def ctx(*a, **k):
            c = real(*a, **k)
            c.update(fake_ctx)
            return c
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "build_plugin_ctx", side_effect=ctx):
            handled, reply = telegram_inbox.call_plugins("/pics", "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
            self.assertTrue(handled)
            self.assertIn("/pics 12", reply["text"])
            handled, reply = telegram_inbox.call_plugins("/pics 12", "t", SAMPLE_CHAT_ID, db_path=self.db, now=NOW)
            self.assertTrue(handled)
            self.assertEqual([(c.split(":")[0], n) for c, n in sent["albums"]],
                             [("Pack #12 BEFORE | AFTER", 7)])   # B11-G-1: one album, 7 side-by-side pictures
            self.assertEqual(sent["text"][-1][1], [["/pics approve 12", "/pics reject 12"]])
            handled, reply = telegram_inbox.call_plugins("/pics approve 12", "t", SAMPLE_CHAT_ID,
                                                          db_path=self.db, now=NOW)
            self.assertIn("Approve ayyayi", reply["text"])
            self.assertEqual(design_review.review(12, self.db)["state"], "approved")
            # another chat never decides
            handled, reply = telegram_inbox.call_plugins("/pics 12", "t", 999, db_path=self.db, now=NOW)
            self.assertIn("owner chat", reply["text"])


class ParseTests(unittest.TestCase):
    def test_parse_pics(self):
        self.assertEqual(tg_pictures.parse_pics("/pics"), ("list", None, None))
        self.assertEqual(tg_pictures.parse_pics("/pics 12"), ("show", 12, "both"))
        self.assertEqual(tg_pictures.parse_pics("/pics 12 before"), ("show", 12, "before"))
        self.assertEqual(tg_pictures.parse_pics("pics 12 after"), ("show", 12, "after"))
        self.assertEqual(tg_pictures.parse_pics("✅ pics approve 12"), ("approve", 12, None))
        self.assertEqual(tg_pictures.parse_pics("❌ pics reject 7"), ("reject", 7, None))
        self.assertIsNone(tg_pictures.parse_pics("/pictures 12"))
        self.assertIsNone(tg_pictures.parse_pics("picsart"))


@unittest.skipUnless(READY, "needs Pillow + poppler")
class RealDrawingTests(unittest.TestCase):
    def test_real_pack_candidates_and_live_cover_unchanged(self):
        tmp = Path(tempfile.mkdtemp(prefix="real_", dir=_ROOT))
        folder = tmp / "products" / "12-calm"
        shutil.copytree(built_pack(), folder)
        before = (folder / "cover.png").read_bytes()
        design_review._draw(folder, str(tmp))
        after = design_review.after_images(folder)
        self.assertEqual(len(after), 7)
        self.assertEqual((folder / "cover.png").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
