"""CVE-1: one honest upgrade page per live pack (How to use, else Quick start checklist), appended inside
its own A4 + Letter PDFs in the same zip; footers renumbered; contents text updated; truth check passes.
Real-like packs: built by product_builder from the mockups fixture replies, in temp folders."""
from __future__ import annotations

import test_cache  # a pack another test already built is only copied
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import pack_upgrade as pu
import pdf_design
import truth_check

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.timezone.utc)
_ROOT = None
_BUILT = {}


def setUpModule():
    global _ROOT
    _ROOT = tempfile.mkdtemp(prefix="cve1_")


def tearDownModule():
    global _BUILT
    shutil.rmtree(_ROOT, ignore_errors=True)
    _BUILT = {}                  # the cached pack lived in _ROOT


def build(niche, number):
    if niche not in _BUILT:
        import product_builder as pb
        import test_mockups as fixture
        out = os.path.join(_ROOT, "built", niche.split()[0])
        os.makedirs(out)
        spec, reason = pb.parse_spec(fixture._reply(niche.split()[0].lower(), fixture.REPLIES[niche]), niche)
        assert reason is None, reason
        _BUILT[niche] = Path(out) / test_cache.build_product(spec, number, out)
    return _BUILT[niche]


def copy(niche, number):
    target = Path(tempfile.mkdtemp(dir=_ROOT)) / build(niche, number).name
    shutil.copytree(build(niche, number), target)
    return target


def titles(pdf):
    return [[t for *_, t in page["items"]] for page in truth_check._pdf_pages(str(pdf))]


class PdfTests(unittest.TestCase):
    def test_how_to_page_is_added_when_missing(self):
        pdf = pdf_design.Pdf("A4", footer="Plain pack · A4 · for personal use")
        for title in ("Plain pack", "Weekly plan", "Notes page"):
            pdf.new_page()
            pdf.text(42, 780, title, 22, bold=True)
            pdf.line(42, 700, 550, 700)
        folder = Path(tempfile.mkdtemp(dir=_ROOT))
        pdf.save(str(folder / "plain-A4.pdf"), title="Plain pack")
        pdf2 = pdf_design.Pdf("Letter", footer="Plain pack · Letter · for personal use")
        for title in ("Plain pack", "Weekly plan", "Notes page"):
            pdf2.new_page()
            pdf2.text(42, 730, title, 22, bold=True)
        pdf2.save(str(folder / "plain-Letter.pdf"), title="Plain pack")
        (folder / "README.md").write_text("# Plain pack\n\n## How to use\n\n1. Print the weekly plan.\n"
                                          "2. Fill one page each Sunday.\n\n## What you get\n\n- `plain-A4.pdf`\n",
                                          encoding="utf-8")
        result = pu.upgrade_folder(folder)
        self.assertEqual(result["kind"], "how_to")
        self.assertEqual(result["pages"], 4)
        for name in ("plain-A4.pdf", "plain-Letter.pdf"):
            pages = titles(folder / name)
            self.assertEqual(len(pages), 4)
            self.assertEqual(pages[-1][0], "How to use")
            self.assertIn("Print the weekly plan.", pages[-1])               # the pack's own steps
            for n, page in enumerate(pages, 1):
                self.assertIn(f"Page {n} of 4", page)
        self.assertIn("Plain pack · Letter · for personal use", pages[-1])     # the same footer text
        readme = (folder / "README.md").read_text(encoding="utf-8")
        self.assertIn("- How to use page (new, the last page of each PDF)", readme)
        # a second run adds the quick start checklist, a third finds nothing missing
        self.assertEqual(pu.upgrade_folder(folder)["kind"], "quick_start")
        self.assertIsNone(pu.upgrade_folder(folder)["kind"])

    def test_real_planner_gets_quick_start_and_stays_true(self):
        folder = copy("ADHD Planners Agent", 501)
        before = truth_check.check(str(folder), with_images=False)
        n = truth_check.facts(str(folder))["pages"]
        result = pu.upgrade_folder(folder)
        self.assertEqual(result["kind"], "quick_start")
        self.assertEqual(sorted(result["files"]), sorted(n for n in os.listdir(folder) if n.endswith(".pdf")))
        after = truth_check.check(str(folder), with_images=False)
        self.assertEqual(after["verdict"], before["verdict"])
        self.assertEqual(truth_check.facts(str(folder))["pages"], n + 1)
        pages = titles(next(folder.glob("*-A4.pdf")))
        self.assertEqual(pages[-1][0], "Quick start checklist")
        self.assertIn("Try the 'Brain Dump' page once", pages[-1])              # real page titles only
        listing = (folder / "listing.md").read_text(encoding="utf-8")
        self.assertIn(f"{n + 1} printable pages", listing)
        self.assertNotIn(f"- {n} printable pages", listing)

    def test_not_our_pdf_is_left_alone(self):
        folder = Path(tempfile.mkdtemp(dir=_ROOT))
        (folder / "x-A4.pdf").write_bytes(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
                                         b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
                                         b"3 0 obj\n<< /Type /Page /Filter /FlateDecode >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n")
        before = (folder / "x-A4.pdf").read_bytes()
        with self.assertRaises(pu.NotOurPdf):
            pu.upgrade_folder(folder)
        self.assertEqual((folder / "x-A4.pdf").read_bytes(), before)

    def test_sheets_pack_already_has_instructions(self):
        folder = copy("Budget Sheets Agent", 502)
        result = pu.upgrade_folder(folder)
        self.assertIsNone(result["kind"])
        self.assertIn("Instructions", result["note"])


class LiveTests(unittest.TestCase):
    def setUp(self):
        import gumroad_autolist as auto
        self.tmp = Path(tempfile.mkdtemp(dir=_ROOT))
        self.db = str(self.tmp / "robot.db")
        self.products = self.tmp / "products"
        upload = self.products / "upload" / "12-adhd"
        upload.mkdir(parents=True)
        src = build("ADHD Planners Agent", 503)
        with zipfile.ZipFile(upload / "product.zip", "w") as z:
            for p in sorted(src.iterdir()):
                if p.suffix in (".pdf", ".md", ".txt"):
                    z.write(p, f"adhd/{p.name}")
        # T2-E: the deep planner has more pages than the old four; the count comes from the file itself
        self.pages = len(titles(next(src.glob("*-A4.pdf"))))
        (upload / "listing.txt").write_text(f"Title: ADHD planner\n{self.pages} printable pages\n", encoding="utf-8")
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES (12,1,'2026-12-01','listed','p12',"
                         "'https://example.gumroad.com/l/x','planner','ADHD planner')")
        self.upload = upload

    def test_live_pack_zip_is_upgraded_once_and_reported(self):
        names_before = zipfile.ZipFile(self.upload / "product.zip").namelist()
        out = pu.upgrade_live(self.db, self.products, NOW)
        self.assertEqual(out, [(12, "upgraded", "Quick start checklist")])
        with zipfile.ZipFile(self.upload / "product.zip") as z:
            self.assertEqual(z.namelist(), names_before)                   # same files, same layout
            a4 = next(n for n in z.namelist() if n.endswith("-A4.pdf"))
            tmp = self.tmp / "a4.pdf"
            tmp.write_bytes(z.read(a4))
        self.assertEqual(titles(tmp)[-1][0], "Quick start checklist")
        self.assertIn(f"{self.pages + 1} printable pages", (self.upload / "listing.txt").read_text(encoding="utf-8"))
        self.assertEqual(pu.upgrade_live(self.db, self.products, NOW), [])  # once per pack
        line = pu.evening_line(self.db, NOW)
        self.assertEqual(line, f"Kotha page: #12 Quick start checklist ({self.pages + 1} pages) — /files 12 tho kotha zip teesukoni Gumroad lo file marchandi")
        pu.mark_reported(self.db)
        self.assertEqual(pu.evening_line(self.db, NOW), "")


if __name__ == "__main__":
    unittest.main()
