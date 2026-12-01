"""KMA: NEEDS FIX packs auto-repair - listing promises, raw markdown in images, missing images, hold after 2 rounds."""
import os
import shutil
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import pdf_design
import product_repair
import truth_check


class TestKMARepair(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "test.db")
        self.out = os.path.join(self.tmp, "products")
        os.makedirs(self.out, exist_ok=True)
        self.conn = product_repair.connect(self.db)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sheet_pack(self, aid, folder, listing, readme=None):
        root = os.path.join(self.out, folder)
        os.makedirs(root, exist_ok=True)
        with zipfile.ZipFile(os.path.join(root, "pack.xlsx"), "w") as z:
            z.writestr("xl/workbook.xml",
                       '<workbook><sheets><sheet name="Budget"/><sheet name="Summary"/></sheets></workbook>')
            z.writestr("xl/worksheets/sheet1.xml", "<worksheet></worksheet>")
        with open(os.path.join(root, "listing.md"), "w", encoding="utf-8") as f:
            f.write(listing)
        with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
            f.write(readme or "# Pack\n\n## Description\n\nSimple pack.\n")
        self.conn.execute("INSERT OR REPLACE INTO product_builds (approval_id,status,tries,folder,note) VALUES (?,?,?,?,?)",
                          (aid, "needs_fix", 1, folder, "needs fix"))
        self.conn.execute("INSERT OR REPLACE INTO truth_checks (approval_id,verdict,score,notified) VALUES (?,?,?,?)",
                          (aid, "needs fix", 60, "needs fix"))
        self.conn.commit()
        return root

    def test_nov30_reasons_removed_from_listing(self):
        listing = (
            "# Budget Pack\n\n**Buyer:** Freelancers  \n**Platform:** Gumroad\n\n"
            "## Description\n\n"
            "Includes **charts** and progress bars, MRR tracker, CurrencyRates tab, stickers, "
            "and a **bonus** dashboard.\n"
        )
        root = self._sheet_pack(1, "1-pack", listing)
        init = truth_check.check(root, with_images=False)
        self.assertEqual(init["verdict"], "needs fix")
        res = product_repair.repair_product(1, "1-pack", db_path=self.db, out_dir=self.out)
        self.assertEqual(res["verdict"], "ready")
        text = open(os.path.join(root, "listing.md"), encoding="utf-8").read().lower()
        self.assertNotIn("**", text)
        self.assertNotIn("sticker", text)
        self.assertNotIn("mrr tracker", text)
        self.assertNotIn("currencyrates", text)
        # charts/progress bars should be rewritten to safe words
        self.assertNotIn("progress bars", text)

    def test_raw_markdown_in_images_triggers_redraw(self):
        root = self._sheet_pack(2, "2-pack", "# Pack\n\n**Buyer:** X  \n**Platform:** Gumroad\n\n## Description\n\nSimple sheet pack.\n")
        from PIL import Image
        for name in product_repair.REQUIRED_IMAGES:
            Image.new("RGB", (1280, 720), (255, 255, 255)).save(os.path.join(root, name))
        with patch("truth_check.image_texts", return_value=["**Bold title**", "ok"]):
            problems, _, _ = product_repair._unmet_claims_and_problems(root)
        self.assertTrue(any("raw **" in p.lower() for p in problems))
        called = {}
        real = __import__("product_builder").write_listing_images

        def fake_write(folder, spec=None):
            called["ok"] = True
            return real(folder, spec)

        def fake_truth(folder, with_images=True):
            if called.get("ok"):
                return {"verdict": "ready", "score": 100, "problems": [], "proven": ["ok"], "kind": "sheets", "pages": 0, "files": []}
            return {"verdict": "needs fix", "score": 80, "problems": ["raw ** symbols in the listing images"], "proven": [], "kind": "sheets", "pages": 0, "files": []}

        with patch("product_builder.write_listing_images", side_effect=fake_write):
            with patch("truth_check.check", side_effect=fake_truth):
                with patch("truth_check.image_texts", return_value=["**Bold title**"]):
                    res = product_repair.repair_product(2, "2-pack", db_path=self.db, out_dir=self.out)
        self.assertTrue(called.get("ok"))
        self.assertIn("redraw_images", res.get("actions", []))

    def test_missing_image_is_made_from_real_files(self):
        root = self._sheet_pack(3, "3-pack", "# Pack\n\n**Buyer:** X  \n**Platform:** Gumroad\n\n## Description\n\nSimple sheet pack.\n")
        # no images present
        self.assertTrue(product_repair._missing_or_invalid_images(root))
        res = product_repair.repair_product(3, "3-pack", db_path=self.db, out_dir=self.out)
        for name in product_repair.REQUIRED_IMAGES:
            self.assertTrue(os.path.exists(os.path.join(root, name)))
        self.assertNotEqual(res["verdict"], "held")

    def test_two_rounds_then_hold(self):
        root = self._sheet_pack(4, "4-pack", "# Pack\n\n**Buyer:** X  \n**Platform:** Gumroad\n\n## Description\n\nSimple sheet pack.\n")
        now = __import__("datetime").datetime(2026, 12, 1, tzinfo=__import__("datetime").timezone.utc)
        bad = {"verdict": "needs fix", "score": 50, "problems": ["broken layout"], "proven": [], "kind": "sheets", "pages": 0, "files": []}
        with patch("product_builder.truth_check_folder", return_value={"verdict": "needs fix", "score": 50, "problems": ["broken layout"]}):
            with patch("truth_check.check", return_value=bad):
                r1 = product_repair.repair_product(4, "4-pack", db_path=self.db, out_dir=self.out, now=now)
                r2 = product_repair.repair_product(4, "4-pack", db_path=self.db, out_dir=self.out, now=now)
                r3 = product_repair.repair_product(4, "4-pack", db_path=self.db, out_dir=self.out, now=now)
        self.assertEqual(r1["verdict"], "needs fix")
        self.assertEqual(r2["verdict"], "held")
        self.assertEqual(r3["verdict"], "held")
        self.assertIn("2 repair rounds", " ".join(r3.get("problems", [])))

    def test_daily_report_line(self):
        summary = {"repaired": 4, "held": 1}
        line = product_repair.daily_report_line(summary)
        self.assertIn("4 packs READY ayyayi", line)
        self.assertIn("1 hold", line)


if __name__ == "__main__":
    unittest.main()
