"""Q1-C-1: buyer complaints as builder checks: How to use + Start here, A4 + US Letter, Actual Size printing line,
optional print test page, no extra paid app, a real .xlsx for spreadsheets. Real builds in temporary folders."""
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

import buyer_complaints
import draft_writer
import pdf_print_test
import product_builder
import proven_specs_p1


def spec_text(job):
    spec = next(s for s in draft_writer.PROVEN if s["job"] == job)
    return draft_writer.compose(spec, spec["angles"][0])


class Built(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = temp.name
        proven_specs_p1.install(draft_writer)
        self.addCleanup(proven_specs_p1.uninstall, draft_writer)

    def build(self, niche, job, **extra):
        spec, why = product_builder.fallback_spec(niche, spec_text(job))
        self.assertIsNotNone(spec, why)
        spec.update(extra)
        return Path(self.out) / product_builder.build_product(spec, 7, out_dir=self.out)

    def test_sheets_pack_passes(self):
        folder = self.build("Budget Sheets Agent", "Wedding Budget Planner")
        report = buyer_complaints.check(folder, "sheets")
        self.assertTrue(buyer_complaints.passed(report), report)
        self.assertEqual(set(report["checks"]), {"how_to", "no_extra_app", "sheets_file", "print_note", "print_test", "sizes"})
        self.assertEqual(buyer_complaints.line(report), "complaints 5/5")

    def test_planner_pack_passes_with_printing_line(self):
        folder = self.build("2027 Planners Agent", "2027 Self-Care Habit Tracker")
        report = product_builder.buyer_checks(folder, "dated_planner")
        self.assertTrue(buyer_complaints.passed(report), report)
        self.assertTrue(report["checks"]["sizes"] and report["checks"]["print_note"])
        self.assertFalse(report["checks"]["print_test"])                 # off by default (needs owner /pics)
        readme = (folder / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Printing", readme)
        self.assertIn("Actual Size", readme)
        self.assertFalse((folder / product_builder.PRINT_TEST_NAME).exists())

    def test_print_test_opt_in(self):
        folder = self.build("2027 Planners Agent", "2027 Self-Care Habit Tracker", print_test=True)
        page = folder / product_builder.PRINT_TEST_NAME
        self.assertTrue(page.is_file())
        self.assertTrue(buyer_complaints.check(folder)["checks"]["print_test"])
        self.assertIn(product_builder.PRINT_TEST_NAME, (folder / "README.md").read_text(encoding="utf-8"))
        data = page.read_bytes().decode("latin-1")
        self.assertIn("10 cm", data)
        self.assertIn("Actual Size", data)


class Rules(unittest.TestCase):
    def folder(self, files, readme="", listing=""):
        temp = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, temp)
        for name, body in files.items():
            Path(temp, name).write_bytes(body)
        Path(temp, "README.md").write_text(readme, encoding="utf-8")
        if listing:
            Path(temp, "listing.txt").write_text(listing, encoding="utf-8")
        return Path(temp)

    GOOD = "# P\n\n## How to use\n\n1. a\n2. b\n3. c\n\n## Start here\n\n## Printing\n\n- Actual Size\n"

    def test_missing_letter_and_print_line_fail(self):
        report = buyer_complaints.check(self.folder({"x-A4.pdf": b"%PDF"}, "## How to use\n1. a\n2. b\n3. c\nStart here"))
        self.assertFalse(report["checks"]["sizes"])
        self.assertFalse(report["checks"]["print_note"])
        self.assertEqual(len(report["fixes"]), 2)
        self.assertTrue(buyer_complaints.line(report).startswith("complaints 2/4: "))

    def test_paper_read_from_mediabox(self):
        a4 = b"%PDF-1.4\n<< /MediaBox [0 0 595.28 841.89] >>"
        letter = b"%PDF-1.4\n<< /MediaBox [0 0 792 612] >>"
        report = buyer_complaints.check(self.folder({"one.pdf": a4, "two.pdf": letter}, self.GOOD))
        self.assertTrue(report["checks"]["sizes"])

    def test_extra_app_wording_fails(self):
        report = buyer_complaints.check(self.folder({}, self.GOOD, "Requires GoodNotes on iPad."))
        self.assertFalse(report["checks"]["no_extra_app"])
        ok = buyer_complaints.check(self.folder({}, self.GOOD, "Works in GoodNotes or any PDF app."))
        self.assertTrue(ok["checks"]["no_extra_app"])

    def test_no_how_to_fails(self):
        self.assertFalse(buyer_complaints.check(self.folder({}, "# P\n"))["checks"]["how_to"])

    def test_sheets_pack_without_xlsx_fails(self):
        report = buyer_complaints.check(self.folder({"a.csv": b"x"}, self.GOOD), "sheets")
        self.assertFalse(report["checks"]["sheets_file"])

    def test_zip_contents_count(self):
        folder = self.folder({}, self.GOOD)
        with zipfile.ZipFile(folder / "product.zip", "w") as archive:
            archive.writestr("p-A4.pdf", b"%PDF")
            archive.writestr("p-Letter.pdf", b"%PDF")
        self.assertTrue(buyer_complaints.check(folder)["checks"]["sizes"])

    def test_tablet_only_planner_skips_paper_checks(self):
        report = buyer_complaints.check(self.folder({"digital_planner.pdf": b"%PDF"}, self.GOOD))
        self.assertNotIn("sizes", report["checks"])

    def test_print_test_page_measures(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pdf_print_test.make(os.path.join(tmp, "p.pdf"))
            self.assertEqual(buyer_complaints._paper(path), "A4")
            data = path.read_bytes().decode("latin-1")
        self.assertIn("4 inches", data)
        self.assertTrue(buyer_complaints.SOURCES)


if __name__ == "__main__":
    unittest.main()
