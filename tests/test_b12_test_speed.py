"""B12-U2: the speed caches are never stale, and a truth verdict line is not blocked by our own write lock."""
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
os.environ.setdefault("CHILLI_TEST", "1")

try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def _pdf(path, words):
    import pdf_design
    pdf = pdf_design.Pdf("A4")
    for word in words:
        pdf.new_page()
        pdf.text(60, 700, word, 14)
    pdf.save(str(path))


class PdfPagesCache(unittest.TestCase):
    def test_new_bytes_are_read_again_and_callers_get_their_own_lists(self):
        import truth_check
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "a.pdf")
            _pdf(path, ["First page", "Second page"])
            first = truth_check._pdf_pages(str(path))
            self.assertEqual(len(first), 2)
            first[0]["items"].append(("F1", 9.0, 0.0, 0.0, "changed by a caller"))
            again = truth_check._pdf_pages(str(path))
            self.assertNotIn("changed by a caller", [item[4] for item in again[0]["items"]])
            self.assertEqual(again, truth_check._parse_pdf_pages(path.read_bytes().decode("latin-1")))
            _pdf(path, ["Only one new page"])              # same path, new bytes
            self.assertEqual([i[4] for p in truth_check._pdf_pages(str(path)) for i in p["items"]
                              if i[4] == "Only one new page"], ["Only one new page"])
            self.assertEqual(len(truth_check._pdf_pages(str(path))), 1)

    def test_cache_stays_bounded(self):
        import truth_check
        with tempfile.TemporaryDirectory() as tmp:
            for n in range(truth_check._PAGES_CACHE_MAX + 5):
                path = Path(tmp, f"{n}.pdf")
                _pdf(path, [f"Page number {n}"])
                truth_check._pdf_pages(str(path))
        self.assertLessEqual(len(truth_check._PAGES_CACHE), truth_check._PAGES_CACHE_MAX)


@unittest.skipUnless(HAVE_PIL, "Pillow needed for the listing images")
class ImageTextsCache(unittest.TestCase):
    def test_changed_folder_or_patched_drawer_is_never_served_from_cache(self):
        import mockups
        import truth_check
        if not mockups.available():
            self.skipTest("image tools missing")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "listing.md").write_text("# Calm Planner\n", encoding="utf-8")

            def drawer(text):
                def make(_folder):
                    mockups.DRAWN.append(text)
                return make
            with mock.patch.object(mockups, "make_images", drawer("first")):
                self.assertEqual(truth_check.image_texts(str(folder)), ["first"])
            with mock.patch.object(mockups, "make_images", drawer("**bold**")):
                self.assertEqual(truth_check.image_texts(str(folder)), ["**bold**"])
                (folder / "listing.md").write_text("# Calm Planner v2\n", encoding="utf-8")
                calls = []
                original = mockups.make_images

                def counting(_folder):
                    calls.append(1)
                    original(_folder)
                with mock.patch.object(mockups, "make_images", counting):
                    truth_check.image_texts(str(folder))
                    truth_check.image_texts(str(folder))     # same files, same code: served from the cache
                    self.assertEqual(len(calls), 1)
                    (folder / "listing.md").write_text("# Calm Planner v3\n", encoding="utf-8")
                    truth_check.image_texts(str(folder))     # new bytes: drawn again
                self.assertEqual(len(calls), 2)


class TextWidthCache(unittest.TestCase):
    @unittest.skipUnless(HAVE_PIL, "Pillow needed")
    def test_same_width_as_the_font(self):
        import mockups
        weight = next(iter(mockups.FONTS))
        face = mockups.font(weight, 22)
        for text in ("Calm weekly planner", "", "W" * 40):
            self.assertEqual(mockups.text_w(text, face), face.getlength(text))
            self.assertEqual(mockups.text_w(text, face, 2), face.getlength(text) + 2 * max(0, len(text) - 1))


@unittest.skipUnless(HAVE_PIL, "Pillow needed for the builders")
class TruthLineNotBlockedByOwnLock(unittest.TestCase):
    def test_notify_can_write_the_same_database_at_once(self):
        import product_builder
        import sell_proof
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "agent.db")
            product_builder.connect(db).close()
            folder = product_builder.build_product(sell_proof.spec_for("planner"), 5, out_dir=tmp)
            waited = []

            def notify(text):
                started = time.time()
                conn = sqlite3.connect(db, timeout=0.2)    # the message queue writes the same file
                try:
                    conn.execute("CREATE TABLE IF NOT EXISTS queued(text TEXT)")
                    conn.execute("INSERT INTO queued VALUES (?)", (text,))
                    conn.commit()
                finally:
                    conn.close()
                waited.append(time.time() - started)
                return True
            result = product_builder.truth_check_folder(5, folder, db_path=db, out_dir=tmp, notify_fn=notify)
            self.assertEqual(len(waited), 1)
            self.assertLess(waited[0], 0.2)
            conn = sqlite3.connect(db)
            self.assertEqual(conn.execute("SELECT verdict, notified FROM truth_checks WHERE approval_id=5").fetchone(),
                             (result["verdict"], result["verdict"]))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM queued").fetchone()[0], 1)
            conn.close()


if __name__ == "__main__":
    unittest.main()
