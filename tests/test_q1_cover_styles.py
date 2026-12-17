"""Q1-H-1: three cover style mockups for the owner's /pics pick. Mockups only: no live cover changes.
Temporary folders and databases only."""
import hashlib
import importlib.util
import os
import re
import tempfile
import unittest
from pathlib import Path

import cover_styles
import mockups

ROOT = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("q1_cover_mockups", ROOT / "tools" / "q1_cover_mockups.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Commands(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(cover_styles.parse("/pics styles"), ("show", None))
        self.assertEqual(cover_styles.parse("pics style"), ("show", None))
        self.assertEqual(cover_styles.parse("/pics style B"), ("pick", "b"))
        for other in ("/pics", "/pics 12", "/pics approve 3", "/pics style d", "hello"):
            self.assertIsNone(cover_styles.parse(other), other)

    def test_caption_is_short_tenglish_without_money(self):
        text = cover_styles.caption()
        self.assertLessEqual(len(text.splitlines()), 5)
        self.assertIn("live covers maaravu", text)
        self.assertNotRegex(text, r"[$₹]|\d+\s*(?:USD|INR)")

    def test_committed_mockups_are_real_pngs(self):
        paths = cover_styles.files()
        self.assertEqual(len(paths), 6)
        for path in paths:
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(8), b"\x89PNG\r\n\x1a\n")
            self.assertLess(os.path.getsize(path), 400_000)
        self.assertTrue((cover_styles.MOCKUP_DIR / "INDEX.txt").is_file())

    def test_show_and_pick_change_nothing_live(self):
        sent = []
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "t.db")
            ctx = {"db_path": db, "send_media_group": lambda paths, caption: sent.append((paths, caption))}
            self.assertEqual(cover_styles.handle("/pics styles", ctx), {"handled": True})
            self.assertEqual(len(sent[0][0]), 6)
            self.assertIsNone(cover_styles.chosen(db))
            reply = cover_styles.handle("/pics style c", ctx)
            self.assertIn("Live covers ippude maaravu", reply["text"])
            self.assertEqual(cover_styles.chosen(db), "c")
            self.assertEqual(cover_styles.handle("/pics style a", {"db_path": db}, owner=False),
                             {"text": "Designs owner chat lo matrame."})
            self.assertEqual(cover_styles.chosen(db), "c")
        self.assertIsNone(cover_styles.handle("/pics 12", {}))

    def test_handoff_patch_hooks_pics(self):
        patch = (ROOT / "docs" / "Q1-HANDOFF-pics-cover-styles.patch").read_text(encoding="utf-8")
        self.assertIn("+++ b/tg_pictures.py", patch)
        self.assertIn("cover_styles.handle(text, ctx, owner=_owner_chat(ctx))", patch)


@unittest.skipUnless(mockups.available(), "needs Pillow + poppler (installed in CI)")
class Drawing(unittest.TestCase):
    def test_tool_draws_three_styles_and_live_code_is_untouched(self):
        live = hashlib.sha256((ROOT / "mockups.py").read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            written = _tool().make(tmp)
            self.assertEqual(sorted(Path(p).name for p in written),
                             sorted(f"style-{s}-{k}.png" for s in "abc" for k in ("planner", "sheet")))
            from PIL import Image
            for path in written:
                with Image.open(path) as im:
                    self.assertEqual(im.size, mockups.COVER_SIZE)
            self.assertIn("NOT live", (Path(tmp) / "INDEX.txt").read_text())
        self.assertEqual(hashlib.sha256((ROOT / "mockups.py").read_bytes()).hexdigest(), live)


if __name__ == "__main__":
    unittest.main()
