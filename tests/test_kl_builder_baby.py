"""KLB-1 tests: Newborn Daily Routine Tracker builder."""
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import builder_baby
import format_registry

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    Image = None  # type: ignore
    HAS_PILLOW = False


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _pdf_pages(path):
    m = re.search(rb"/Count (\d+)", Path(path).read_bytes())
    return int(m.group(1)) if m else None


def _is_single_color(path):
    with Image.open(path) as im:
        colors = im.convert("RGB").getcolors(maxcolors=1_000_000)
    return colors is not None and len(colors) <= 1


def _is_mostly_one_color(path, threshold=0.92):
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        colors = rgb.getcolors(maxcolors=1_000_000) or []
    if not colors:
        return True
    total = sum(count for count, _ in colors)
    dominant = max(count for count, _ in colors)
    return (dominant / max(1, total)) >= threshold


@unittest.skipUnless(HAS_PILLOW, "Pillow is required for baby tracker builds")
class BabyBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="klb_baby_"))
        cls.spec = {"title": "Newborn Daily Routine Tracker"}
        cls.files = builder_baby.build(cls.spec, cls.tmp)
        cls.manifest = json.loads((cls.tmp / "manifest.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_format_name(self):
        self.assertEqual(builder_baby.FORMAT, "baby_tracker")

    def test_keywords(self):
        kws = {k.lower() for k in builder_baby.KEYWORDS}
        for expected in ["newborn tracker", "baby log", "newborn routine", "baby feeding log", "infant tracker", "newborn checklist"]:
            self.assertIn(expected, kws)

    def test_build_returns_sorted_names(self):
        self.assertEqual(self.files, sorted(self.files))

    def test_all_expected_files_exist(self):
        expected = {
            "baby_tracker_a4.pdf", "baby_tracker_letter.pdf",
            "baby-tracker-ink-saving-A4.pdf", "baby-tracker-ink-saving-Letter.pdf",
            "cover.png", "preview_1.png", "preview_2.png", "preview_3.png",
            "README.txt", "LICENSE.txt", "manifest.json",
        }
        self.assertEqual(set(self.files), expected)
        for name in expected:
            p = self.tmp / name
            self.assertTrue(p.is_file(), name)
            self.assertGreater(p.stat().st_size, 0, name)

    def test_pdfs_open_and_page_count(self):
        for paper in ("a4", "letter"):
            path = self.tmp / f"baby_tracker_{paper}.pdf"
            data = path.read_bytes()
            self.assertTrue(data.startswith(b"%PDF"), paper)
            self.assertGreaterEqual(_pdf_pages(path), 24, paper)

    def test_previews_not_one_colour(self):
        for name in ("cover.png", "preview_1.png", "preview_2.png", "preview_3.png"):
            with Image.open(self.tmp / name) as im:
                self.assertGreaterEqual(im.size[0], 1200, name)
                self.assertGreaterEqual(im.size[1], 800, name)
            self.assertFalse(_is_single_color(self.tmp / name), name)
            self.assertFalse(_is_mostly_one_color(self.tmp / name), name)
            self.assertFalse(_is_mostly_one_color(self.tmp / name), name)

    def test_previews_visually_distinct(self):
        hashes = [_sha256(self.tmp / n) for n in ("cover.png", "preview_1.png", "preview_2.png", "preview_3.png")]
        self.assertEqual(len(set(hashes)), 4)
        self.assertNotEqual(hashes[0], hashes[1])
        self.assertNotEqual(hashes[0], hashes[2])
        self.assertNotEqual(hashes[0], hashes[3])

    def test_manifest_records_format_title_files_page_count(self):
        self.assertEqual(self.manifest["format"], "baby_tracker")
        self.assertEqual(self.manifest["title"], self.spec["title"])
        self.assertGreaterEqual(self.manifest["pages_per_pdf"], 24)
        self.assertEqual(self.manifest["files"], self.files)
        self.assertEqual(self.manifest["paper_sizes"], ["a4", "letter"])

    def test_readme_has_required_sections(self):
        text = (self.tmp / "README.txt").read_text(encoding="utf-8")
        self.assertIn("WHAT IS INSIDE", text)
        self.assertIn("HOW TO PRINT", text)
        self.assertIn("A4", text)
        self.assertIn("US Letter", text)
        self.assertIn("no medical advice", text.lower())

    def test_license_personal_use(self):
        text = (self.tmp / "LICENSE.txt").read_text(encoding="utf-8").lower()
        self.assertIn("personal use only", text)

    def test_no_currency_amounts(self):
        for name in ("README.txt", "LICENSE.txt", "manifest.json"):
            text = (self.tmp / name).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(USD|INR|Rs\.?)\s*\d|\d[\d,.]*\s*(USD|INR|Rs\.?)", text), name)

    def test_classify_returns_format(self):
        format_registry.discover_builders(force_reload=True)
        self.assertEqual(format_registry.classify("Newborn Daily Routine Tracker"), "baby_tracker")

    def test_can_build_true(self):
        format_registry.discover_builders(force_reload=True)
        self.assertTrue(format_registry.can_build({"kind": "baby_tracker"}))
        self.assertTrue(format_registry.can_build("baby feeding log and infant tracker"))

    def test_normalize_spec_defaults(self):
        norm = builder_baby.normalize_spec({})
        self.assertEqual(norm["title"], builder_baby.DEFAULT_TITLE)
        self.assertEqual(norm["baby_name"], "")
        self.assertEqual(norm["caregiver"], "")

    def test_normalize_spec_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            builder_baby.normalize_spec("bad")
        with self.assertRaises(ValueError):
            builder_baby.normalize_spec(["no"])

    def test_build_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d2:
            builder_baby.build(self.spec, d2)
            for name in self.files:
                self.assertEqual(_sha256(self.tmp / name), _sha256(Path(d2) / name), name)

    def test_vaccine_table_is_dates_only_no_medical_advice(self):
        text = (self.tmp / "README.txt").read_text(encoding="utf-8").lower()
        self.assertIn("vaccine date table", text)
        self.assertIn("dates only", text)
        self.assertIn("no medical advice", text)


if __name__ == "__main__":
    unittest.main()
