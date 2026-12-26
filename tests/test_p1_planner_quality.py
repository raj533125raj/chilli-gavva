"""P1-F-1: hyperlinked digital planner packs: every link lands on a page in the file, no link leaves it, all
side tabs on every page, landscape AND portrait editions, a per-PDF size cap, visual QA with zero flags."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import builder_digital_planner as bdp


@unittest.skipUnless(bdp.HAS_PILLOW, "needs Pillow")
class PlannerQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.names = bdp.build({"title": "Hyperlinked Digital Planner", "year": 2027, "portrait": True}, cls.folder)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_six_editions_both_orientations(self):
        pdfs = sorted(n for n in self.names if n.endswith(".pdf"))
        self.assertEqual(len(pdfs), 6)
        report = bdp.quality_report(self.folder)
        self.assertEqual(report["flags"], [])
        self.assertTrue(report["ok"])
        shapes = {name: info["orientation"] for name, info in report["pdfs"].items()}
        self.assertEqual(shapes["digital_planner_portrait.pdf"], "portrait")
        self.assertEqual(shapes["digital_planner_undated_portrait.pdf"], "portrait")
        self.assertEqual(shapes["digital_planner.pdf"], "landscape")

    def test_every_link_inside_and_tabs_on_every_page(self):
        for name, info in bdp.quality_report(self.folder)["pdfs"].items():
            self.assertEqual((info["bad"], info["external"]), (0, 0), name)
            self.assertGreaterEqual(info["min_links"], len(bdp.TAB_KEYS), name)
            self.assertLessEqual(info["bytes"], bdp.MAX_PDF_BYTES, name)

    def test_portrait_has_same_pages_as_landscape(self):
        pdfs = bdp.quality_report(self.folder)["pdfs"]
        self.assertEqual(pdfs["digital_planner_portrait.pdf"]["pages"], pdfs["digital_planner.pdf"]["pages"])
        self.assertEqual(pdfs["digital_planner_undated_portrait.pdf"]["pages"],
                         pdfs["digital_planner_undated.pdf"]["pages"])

    def test_default_orientation_restored_after_build(self):
        self.assertEqual((bdp.PAGE_W, bdp.PAGE_H), bdp.ORIENTATIONS["landscape"])
        self.assertEqual(bdp.CONTENT_R, bdp.PAGE_W - bdp.TAB_W - 22.0)

    def test_qa_flags_a_broken_pack(self):
        with tempfile.TemporaryDirectory() as temp:
            broken = Path(temp)
            (broken / "digital_planner.pdf").write_bytes((self.folder / "digital_planner.pdf").read_bytes())
            flags = bdp.quality_report(broken)["flags"]
            self.assertIn("no portrait edition", flags)
            data = (self.folder / "digital_planner.pdf").read_bytes().replace(b"/Dest [", b"/Dest [9999", 1)
            (broken / "digital_planner.pdf").write_bytes(data)
            self.assertTrue(any("point to no page" in f for f in bdp.quality_report(broken)["flags"]))

    def test_readme_names_the_portrait_files(self):
        readme = (self.folder / "README.txt").read_text(encoding="utf-8")
        self.assertIn("digital_planner_portrait.pdf", readme)
        self.assertNotRegex(readme, r"\b2026\b")

    def test_portrait_passes_the_tablet_print_contract(self):
        import pdf_print_check
        for name in ("digital_planner_portrait.pdf", "digital_planner.pdf"):
            kinds = {p["kind"] for p in pdf_print_check.check(self.folder / name)}
            self.assertFalse(kinds & {"print_navigation", "print_paper_size", "print_page_numbers", "print_safe_margin"}, (name, kinds))

    def test_print_check_still_strict_for_a_portrait_pdf_without_tabs(self):
        import pdf_print_check
        data = (self.folder / "digital_planner_portrait.pdf").read_bytes()
        broken = data.replace(b"/Dest [", b"/Dest [9999", 3)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "digital_planner_portrait.pdf"
            path.write_bytes(broken)
            self.assertIn("print_navigation", {p["kind"] for p in pdf_print_check.check(path)})

    def test_portrait_default_on_after_handoff(self):
        # Q1-0B: the lead applied docs/P1-HANDOFF-planner-portrait.patch (PORTRAIT_DEFAULT = True), so the
        # default build now has the portrait editions; an explicit False still turns them off.
        self.assertTrue(bdp.PORTRAIT_DEFAULT)
        self.assertTrue(bdp.normalize_spec({})["portrait"])
        self.assertFalse(bdp.normalize_spec({"portrait": False})["portrait"])

    def test_visual_qa_zero_flags(self):
        import visual_qa
        if not visual_qa.available():
            self.skipTest("needs poppler pdftoppm + pdftotext: visual QA renders every page to a picture and reads its "
                          "text (cloud CI installs poppler-utils; see docs/Q1-CLOUD-TESTS.md)")
        with tempfile.TemporaryDirectory() as out:
            flags = []
            # The landscape files are looked at in tests/test_y2_tablet_planner_pages.py (each page once per test run).
            pdfs = sorted(self.folder.glob("digital_planner*portrait*.pdf"))
            self.assertEqual(len(pdfs), 2)
            for pdf in pdfs:
                report = visual_qa.check_pdf(pdf, Path(out) / pdf.stem, "digital_planner")
                self.assertGreater(len(report["pages"]), 400)
                flags += report["flags"]
            self.assertEqual(flags, [])


if __name__ == "__main__":
    unittest.main()
