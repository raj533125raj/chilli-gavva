"""W6-D-1: regression tests for the six newest live listings (cowork-out4 path-o, 16 Dec). The texts are the
exact phrases quoted in that re-check (titles, download wording, opening line, bundle item names); the rest of
each page is not in the note, so these are fixture listings, not full copies of the live pages.
Each new listing of this kind must be held by the truth check, and the bundle lines must match live titles."""
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import listing_truth  # noqa: E402

OPENER = "Scattered records make your next financial check harder than it needs to be."


def xlsx(sheet):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as book:
        book.writestr("xl/workbook.xml", f'<workbook><sheets><sheet name="{sheet}" sheetId="1"/></sheets></workbook>')
    return buf.getvalue()


def pack_facts(tmp, entries):
    """entries: {zip path: bytes}. Writes <tmp>/product.zip and returns file_facts.read of it."""
    folder = Path(tmp) / "pack"
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(folder / "product.zip", "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return folder, file_facts.read(folder)


def live(name):
    return {"id": name, "name": name, "published": True}


LIVE_OTHERS = [live(n) for n in (
    "Families Budget Spreadsheet Organizing Daily Records", "Students Daily College Student Spreadsheet",
    "Applicants Resume Bundle Pack", "Freelancers Budget Spreadsheet Template", "Owners Expense Tracker Spreadsheet",
    "Freelancers Invoice Tracker Template", "Saas Revenue Tracker Spreadsheet for Managers")]
BUNDLE_LINKS = "https://ex.gumroad.com/l/a1"


class NewestSingles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def facts(self, sub, sheet, fname):
        return pack_facts(Path(self.tmp) / sub, {f"{fname}": xlsx(sheet), "README.txt": b"Start here"})

    def test_pack_36_download_says_zip_but_buyer_gets_one_xlsx(self):
        folder, facts = self.facts("p36", "Revenue", "saas-revenue-tracker.xlsx")
        product = {"id": "36", "name": "Saas Revenue Tracker Spreadsheet for Managers",
                   "description": "<p>Track SaaS revenue, churn and monthly plans in one sheet.</p>"
                                  "<p>Download product.zip and unzip it, then open the file.</p>",
                   "files": [{"name": "saas-revenue-tracker.xlsx"}]}
        reasons = listing_truth.check(product["name"], product["description"], facts, LIVE_OTHERS,
                                      file_facts.delivered(product))
        self.assertIn("download text says zip, buyer gets separate files", reasons)
        fields, why = __import__("listing_repairs").truth_plan(product, folder, [product])
        self.assertIn("description", fields)            # queued for the guarded repair, not left as it is

    def test_pack_37_opening_line_and_topic_do_not_match_the_files(self):
        _folder, facts = self.facts("p37", "Gear Plan", "gear-upgrade-planner.xlsx")
        product = {"id": "37", "name": "Families Gear Budget Spreadsheet",
                   "description": f"<p>{OPENER}</p><p>Plan guitar and studio upgrades month by month.</p>",
                   "files": [{"name": "gear-upgrade-planner.xlsx"}]}
        reasons = listing_truth.check(product["name"], product["description"], facts, LIVE_OTHERS,
                                      file_facts.delivered(product))
        self.assertIn("shared template first sentence", reasons)              # the opener of the 9 Dec pages
        self.assertIn("title names another product type: budget", reasons)   # 'Budget' title, guitar planner

    def test_pack_39_same_shared_opener_is_held(self):
        _folder, facts = self.facts("p39", "Rent", "housing-costs.xlsx")
        product = {"id": "39", "name": "Students Daily College Student Spreadsheet",
                   "description": f"<p>{OPENER}</p><p>Track rent and utilities for each month.</p>",
                   "files": [{"name": "housing-costs.xlsx"}]}
        reasons = listing_truth.check(product["name"], product["description"], facts, [],
                                      file_facts.delivered(product))
        self.assertTrue(reasons)

    def test_pack_110_download_wording_is_held_and_repaired(self):
        folder, facts = self.facts("p110", "Income", "income-log.xlsx")
        product = {"id": "110", "name": "Freelancers Small Online Spreadsheet for Freelancers",
                   "description": "<p>Track income by client each month.</p><p>Download product.zip to start.</p>",
                   "files": [{"name": "income-log.xlsx"}]}
        reasons = listing_truth.check(product["name"], product["description"], facts, LIVE_OTHERS,
                                      file_facts.delivered(product))
        self.assertIn("download text says zip, buyer gets separate files", reasons)
        fields, why = __import__("listing_repairs").truth_plan(product, folder, [product])
        self.assertIn("description", fields)


class NewestBundles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def bundle(self, sub, nested):
        names = {"CONTENTS.txt": b"c", "README.txt": b"r", "LICENSE.txt": b"l"}
        if nested:
            names.update({"1-a/invoice.xlsx": xlsx("Invoices"), "2-b/rate.xlsx": xlsx("Rates")})
        else:
            names.update({"invoice.xlsx": xlsx("Invoices"), "rate.xlsx": xlsx("Rates")})
        return pack_facts(Path(self.tmp) / sub, names)[1]

    def text(self, items, folder_claim=True):
        lines = ["<p>4 budget packs in one download. Each pack is the same set of files that is sold on its own page"
                 + (" in its own folder inside the ZIP" if folder_claim else "") + ".</p>", "<p>WHAT YOU GET</p>"]
        for n, item in enumerate(items, 1):
            lines.append(f"<p>{n}. {item} - single pack page: {BUNDLE_LINKS}</p>")
        return "\n".join(lines)

    def test_pack_165_flat_zip_and_old_item_names_are_held(self):
        facts = self.bundle("b165", nested=False)
        reasons = listing_truth.bundle_problems(
            self.text(["Families Maintenance Budget Spreadsheet", "Students Daily College Student Spreadsheet"]),
            facts, LIVE_OTHERS)
        self.assertIn("bundle text says own folder in the ZIP, the ZIP has none", reasons)
        self.assertIn("bundle item is not a live title: Families Maintenance Budget Spreadsheet", reasons)
        self.assertNotIn("bundle item is not a live title: Students Daily College Student Spreadsheet", reasons)

    def test_pack_167_wrong_item_name_is_held_even_with_folders(self):
        facts = self.bundle("b167", nested=True)
        reasons = listing_truth.bundle_problems(
            self.text(["Students Expense Tracker Spreadsheet", "Applicants Resume Bundle Pack"]), facts, LIVE_OTHERS)
        self.assertEqual(reasons, ["bundle item is not a live title: Students Expense Tracker Spreadsheet"])

    def test_a_correct_bundle_passes(self):
        facts = self.bundle("good", nested=True)
        self.assertEqual(listing_truth.bundle_problems(
            self.text(["Applicants Resume Bundle Pack", "Students Daily College Student Spreadsheet"]),
            facts, LIVE_OTHERS), [])


if __name__ == "__main__":
    unittest.main()
