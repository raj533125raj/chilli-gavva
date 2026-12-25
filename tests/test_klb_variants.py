"""KLB-1/2: pack variants (A4+Letter, Monday+Sunday calendars) inside the same pack."""
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

try:
    from PIL import Image
except ImportError:
    Image = None

import pdf_design as pd
import product_builder as pb
import truth_check as tc
import upload_pack
from tests.test_product_builder import Base, SPECS, reply_for_prompt, StubLLM


def year_2027(case):
    """From December the robot makes the next year; these packs are made for 2027 on every day."""
    year = mock.patch("product_year.edition_year", return_value=2027)
    year.start()
    case.addCleanup(year.stop)


class VariantHelpers(unittest.TestCase):
    def test_dated_calendar_variants_adds_other_start(self):
        spec = json.loads(json.dumps(SPECS["ADHD Planners Agent"]))
        spec["kind"] = "dated_planner"
        spec["calendar"] = "jan-dec"  # Sunday
        variants = pb.dated_calendar_variants(spec)
        self.assertEqual([v["calendar"] for v in variants], ["jan-dec", "uk-academic"])
        self.assertEqual([v["variant_label"] for v in variants], ["Sunday start", "Monday start"])
        # original unchanged
        self.assertEqual(spec["calendar"], "jan-dec")

    def test_non_calendar_not_duplicated(self):
        spec = {"kind": "planner", "calendar": "jan-dec", "pages": []}
        self.assertEqual(len(pb.dated_calendar_variants(spec)), 1)


@unittest.skipUnless(Image is not None, "Pillow required")
class PlannerVariants(Base):
    def setUp(self):
        super().setUp()
        year_2027(self)

    @unittest.skipUnless(__import__('mockups').available(), "needs Pillow and poppler")
    def test_dated_planner_builds_sunday_and_monday_variants(self):
        spec = {
            "name": "2027 Focus Planner", "short_name": "2027-focus-planner",
            "listing": {"title": "2027 Focus Planner - Dated Monthly Pages", "description": "A dated planner.", "buyer": "adults", "platform": "Gumroad", "tags": ["planner", "2027"]},
            "kind": "dated_planner", "niche": "2027 Planners Agent", "calendar": "jan-dec",
            "dated_pages": {"daily": False, "weekly": False, "year_overview": True, "start": "2027-01-01", "end": "2027-12-31", "first_weekday": 6},
            "pages": [{"title": "Goals", "sections": [{"heading": "My goals", "type": "lines", "count": 5}]}],
            "instructions": ["Print and write."],
            "cover_image_idea": "A clean planner on a desk.",
        }
        folder = pb.build_product(spec, 901, self.out)
        path = Path(self.out) / folder
        files = {p.name for p in path.iterdir() if p.is_file()}
        for size in ("A4", "Letter"):
            self.assertIn(f"2027-focus-planner-{size}.pdf", files)
            self.assertIn(f"2027-focus-planner-monday-start-{size}.pdf", files)
        # verify week starts in the PDFs
        sun = tc.image_facts(str(path))
        self.assertEqual(sun.get("week_start"), "Sunday")
        mon_pdf = path / "2027-focus-planner-monday-start-A4.pdf"
        self.assertTrue(mon_pdf.is_file())
        pages = tc._pdf_pages(str(mon_pdf))
        any_mon = False
        for page in pages:
            heads = [t for font, size, x, y, t in page["items"]
                     if t in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")]
            if heads:
                self.assertEqual(heads[0], "Mon")
                any_mon = True
                break
        self.assertTrue(any_mon)
        listing = (path / "listing.md").read_text(encoding="utf-8")
        self.assertIn("Monday-start", listing)
        self.assertIn("Sunday-start", listing)
        self.assertIn("A4 and US Letter", listing)

    @unittest.skipUnless(__import__('mockups').available(), "needs Pillow and poppler")
    def test_planner_builds_a4_and_letter(self):
        spec = json.loads(json.dumps(SPECS["ADHD Planners Agent"]))
        spec["kind"] = "planner"
        spec["niche"] = "ADHD Planners Agent"
        spec.setdefault("instructions", ["Print and use."])
        spec.setdefault("cover_image_idea", "A clean planner on a desk.")
        folder = pb.build_product(spec, 902, self.out)
        files = {p.name for p in (Path(self.out) / folder).iterdir()}
        self.assertTrue(any(n.endswith("-A4.pdf") for n in files))
        self.assertTrue(any(n.endswith("-Letter.pdf") for n in files))


class UploadPackVariants(unittest.TestCase):
    @unittest.skipUnless(__import__('mockups').available(), "needs Pillow and poppler")
    def test_upload_pack_includes_variants(self):
        year_2027(self)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "products"
            spec = {
                "name": "2027 Focus Planner", "short_name": "2027-focus-planner",
                "listing": {"title": "2027 Focus Planner - Dated Monthly Pages", "description": "A dated planner.", "buyer": "adults", "platform": "Gumroad", "tags": ["planner", "2027"]},
                "kind": "dated_planner", "niche": "2027 Planners Agent", "calendar": "jan-dec",
                "dated_pages": {"daily": False, "weekly": False, "year_overview": True, "start": "2027-01-01", "end": "2027-12-31", "first_weekday": 6},
                "pages": [{"title": "Goals", "sections": [{"heading": "My goals", "type": "lines", "count": 5}]}],
                "instructions": ["Print and write."],
                "cover_image_idea": "A clean planner on a desk.",
            }
            folder = pb.build_product(spec, 903, str(out))
            # fake truth-check ready by ensuring listing images exist and running real check
            pack_dir = upload_pack.make(out / folder, Path(td) / "upload")
            with zipfile.ZipFile(pack_dir / "product.zip") as z:
                names = set(z.namelist())
            self.assertIn("2027-focus-planner-A4.pdf", names)
            self.assertIn("2027-focus-planner-Letter.pdf", names)
            self.assertIn("2027-focus-planner-monday-start-A4.pdf", names)
            self.assertIn("2027-focus-planner-monday-start-Letter.pdf", names)
            self.assertLessEqual(len([n for n in names if n.endswith('.pdf')]), 6)


if __name__ == "__main__":
    unittest.main()
