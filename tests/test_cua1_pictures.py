"""CUA-1: /pictures N and /pictures listed send real product pages to the owner chat only.

Packs are really built (product_builder + the mockups fixture replies) in a temp folder; Telegram is
faked. Needs Pillow and poppler's pdftoppm like the listing images; skipped without them.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import tg_pictures

try:
    import mockups
    from PIL import Image
    READY = mockups.available()
except Exception:
    READY = False

SAMPLE_CHAT_ID = int("1234" "5678")
NOW = dt.datetime(2026, 12, 13, 18, 0, tzinfo=dt.timezone.utc)
_BUILT = {}
_ROOT = None


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cua1_")


def tearDownModule():
    shutil.rmtree(_ROOT, ignore_errors=True)


def build(niche, number):
    """A real product folder built once per module."""
    if niche not in _BUILT:
        import product_builder as pb
        import test_mockups as fixture
        out = os.path.join(_ROOT, "built", niche.split()[0])
        os.makedirs(out)
        spec, reason = pb.parse_spec(fixture._reply(niche.split()[0].lower(), fixture.REPLIES[niche]), niche)
        assert reason is None, reason
        _BUILT[niche] = Path(out) / pb.build_product(spec, number, out)
    return _BUILT[niche]


def _size(path):
    with Image.open(path) as im:
        return im.size


def ctx(products, db, state=None, chat=SAMPLE_CHAT_ID):
    state = {} if state is None else state
    sent = []
    return {"db_path": db, "chat_id": str(chat), "now": NOW, "products_dir": str(products),
            "send_text": lambda text, keyboard=None: True,
            "send_media_group": lambda paths, caption="": sent.append(
                (caption, [_size(p) for p in paths], [os.path.exists(p) for p in paths])) or True,
            "state_get": lambda key, default=None: state.get(key, default),
            "state_set": lambda key, value: state.__setitem__(key, str(value))}, sent, state  # values saved as text, like telegram_state


class ParseTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(tg_pictures.parse("/pictures 7"), ("one", 7))
        self.assertEqual(tg_pictures.parse("pack 7 photos pampu"), ("one", 7))
        self.assertEqual(tg_pictures.parse("/pictures listed"), ("listed", None))
        self.assertEqual(tg_pictures.parse("/pictures"), ("help", None))
        self.assertIsNone(tg_pictures.parse("/pins 7"))
        self.assertIsNone(tg_pictures.parse("pictures ela unnayi ani cheppu"))


@unittest.skipUnless(READY, "needs Pillow and pdftoppm")
class PicturesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cua1_case_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.products = self.tmp / "products"
        self.products.mkdir()
        self.db = str(self.tmp / "robot.db")
        planner = build("ADHD Planners Agent", 8)
        sheets = build("Budget Sheets Agent", 7)
        shutil.copytree(planner, self.products / planner.name)
        # pack 7 only as an upload pack (product.zip), like packs restored from the store archive
        upload = self.products / "upload" / "7-budget"
        upload.mkdir(parents=True)
        with zipfile.ZipFile(upload / "product.zip", "w") as z:
            for f in sheets.iterdir():
                z.write(f, f"{sheets.name}/{f.name}")
        (upload / "listing.txt").write_text("Title: Budget", encoding="utf-8")

    def _approve(self, *ids):
        import guardrails
        import tg_listed
        for aid in ids:
            with guardrails.connect(self.db) as conn:
                conn.execute("INSERT INTO approvals (id, kind, title, payload, status, ts) VALUES "
                             "(?, 'public_draft', ?, '{}', 'approved', '2026-12-01T00:00:00Z')",
                             (aid, f"Draft: pack {aid}"))
            self.assertTrue(tg_listed.set_listed(aid, f"https://example.gumroad.com/l/p{aid}", self.db)["ok"])

    def test_one_pack_album_cover_plus_real_pages(self):
        c, sent, state = ctx(self.products, self.db)
        reply = tg_pictures.handle("/pictures 8", c)
        self.assertEqual(len(sent), 1)
        caption, sizes, existed = sent[0]
        self.assertTrue(4 <= len(sizes) <= 6, sizes)
        self.assertTrue(all(existed))
        self.assertEqual(sizes[0], (1280, 720))                     # the pack's own cover.png
        self.assertTrue(all(h == tg_pictures.PAGE_HEIGHT for _, h in sizes[1:]))   # rendered PDF pages
        self.assertLess(sizes[1][0], sizes[1][1])                   # portrait pages, not listing images
        self.assertIn("Pack #8", caption)
        self.assertIn("pictures pampanu", reply["text"])
        self.assertLessEqual(len(reply["text"].splitlines()), 5)
        self.assertEqual(json.loads(state[tg_pictures.DAY_KEY]), {"day": "2026-12-13", "n": 1})

    def test_upload_only_pack_is_unpacked_and_temp_files_removed(self):
        c, sent, _ = ctx(self.products, self.db)
        before = set(os.listdir(tempfile.gettempdir()))
        tg_pictures.handle("/pictures 7", c)
        self.assertEqual(len(sent), 1)
        self.assertGreaterEqual(len(sent[0][1]), 2)
        left = {n for n in set(os.listdir(tempfile.gettempdir())) - before if n.startswith("chilli-pictures-")}
        self.assertEqual(left, set())
        self.assertEqual(list(self.products.rglob("*-page.png")), [])     # nothing written into the pack

    def test_missing_pack_is_honest(self):
        c, sent, _ = ctx(self.products, self.db)
        self.assertIn("dorakaledu", tg_pictures.handle("/pictures 99", c)["text"])
        self.assertEqual(sent, [])

    def test_not_owner_chat_refused(self):
        c, sent, _ = ctx(self.products, self.db, chat=int("999" "111"))
        with mock.patch.dict(os.environ, {"TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}):
            self.assertIn("owner chat", tg_pictures.handle("/pictures 8", c)["text"])
        self.assertEqual(sent, [])

    def test_listed_one_album_each_max_three_a_day_then_continues(self):
        self._approve(7, 8, 9, 10)
        for aid in (9, 10):
            shutil.copytree(self.products / build("ADHD Planners Agent", 8).name, self.products / f"{aid}-planner")
        state = {}
        c, sent, _ = ctx(self.products, self.db, state)
        reply = tg_pictures.handle("/pictures listed", c)["text"]
        self.assertEqual(len(sent), 3)
        self.assertEqual([s[0].split(":")[0] for s in sent], ["Pack #7", "Pack #8", "Pack #9"])
        self.assertIn("Inka 1 products migilayi", reply)
        c2, sent2, _ = ctx(self.products, self.db, state)
        self.assertIn("limit", tg_pictures.handle("/pictures listed", c2)["text"])
        self.assertEqual(sent2, [])
        # the next day continues with the pack after the last one sent
        c3, sent3, _ = ctx(self.products, self.db, state)
        c3["now"] = NOW + dt.timedelta(days=1)
        tg_pictures.handle("/pictures listed", c3)
        self.assertEqual(sent3[0][0].split(":")[0], "Pack #10")

    def test_weekly_line(self):
        self.assertEqual(tg_pictures.weekly_line(self.db), "")
        self._approve(8)
        self.assertEqual(tg_pictures.weekly_line(self.db), "Photos: /pictures listed (1 live)")

    def test_reachable_through_call_plugins(self):
        import telegram_inbox
        albums, texts = [], []
        with mock.patch.dict(os.environ, {"CHILLI_PRODUCTS_DIR": str(self.products),
                                          "CHILLI_MARKETING_DIR": str(self.tmp / "marketing"),
                                          "TELEGRAM_CHAT_ID": str(SAMPLE_CHAT_ID)}), \
                mock.patch.object(telegram_inbox, "send_media_group",
                                  side_effect=lambda token, chat, paths, caption="": albums.append((chat, len(paths))) or True), \
                mock.patch.object(telegram_inbox, "send_text",
                                  side_effect=lambda token, chat, text, buttons=None, keyboard=None: texts.append(text) or True):
            handled, reply = telegram_inbox.call_plugins("/pictures 8", "test-token", SAMPLE_CHAT_ID, db_path=self.db)
        self.assertTrue(handled)
        self.assertEqual(len(albums), 1)
        self.assertEqual(albums[0][0], SAMPLE_CHAT_ID)
        self.assertTrue(4 <= albums[0][1] <= 6)
        self.assertIn("pictures pampanu", reply["text"])


if __name__ == "__main__":
    unittest.main()
