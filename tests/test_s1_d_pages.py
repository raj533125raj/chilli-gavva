"""S1-D: every product page starts with what you get / who it helps / how it is used, and the exact broken or false
sentences read on the 25 live pages on 23 Dec 2026 are caught and repaired through the guarded path."""
import copy
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import claim_check  # noqa: E402
import file_facts  # noqa: E402
import gumroad_autolist as auto  # noqa: E402
import listing_repairs as repairs  # noqa: E402
import listing_truth  # noqa: E402
import owner_todo  # noqa: E402
import p2_live25  # noqa: E402
import store_kits  # noqa: E402
import upload_pack  # noqa: E402
from tests import test_p2_a2_truth_25 as fixture  # noqa: E402

SHEET_LINE = "XLSX workbook: opens in Microsoft spreadsheet, or import a copy into spreadsheet and check the layout."
PRINT_LINE = "Print the image files at home or at a print shop, or use them on screen."
SPREADSHEET_SUMMARY = "Scattered records make your next financial check harder than it needs to be."
RESUME_SUMMARY = "Starting each job application from scattered documents takes extra effort."
LIVE = [   # (product, exact sentence)
    (12, SHEET_LINE), (32, SHEET_LINE), (35, SHEET_LINE), (57, SHEET_LINE), (89, SHEET_LINE), (90, SHEET_LINE),
    (57, "DOCX: open in a compatible document editor processor."), (89, "DOCX: open in a compatible document editor processor."),
    (90, "DOCX: open in a compatible document editor processor."),
    (57, "Ready templates for, Twitter,,, and personal websites."), (89, "This product does not interviews or job offers."),
    (89, "PNGs for and personal websites."), (12, "Open it with a account."), (12, "Get the tracker instantly on, download and start."),
    (30, "To begin, download the ZIP file from ."), (13, "Track every invoice with a easy access layout."),
    (35, "The Overview overview shows your totals."), (32, "A built-in line summaries shows your costs."),
    (89, "Save it as an printable PDF."),
    (57, "You get lifetime access."), (57, "Includes 30 days email support."), (57, "Join our private community."),
    (57, "7-day refund, no questions asked."), (57, "Includes a 30-day content calendar."),
    (89, "Includes a Slides copy."), (89, "PNG presets are included."), (89, "Add your QR code to the header."),
    (90, "You get seven templates."), (90, "Docs and PDF versions are included."),
    (13, "You receive a Sheets (.gsheet) file."), (15, "The Sheets link is in your receipt."),
    (16, "Choose File \u2192 Make a copy."), (17, "Save it into your Drive."), (31, "Choose File \u2192 Make a copy."),
    (22, "A planner designed specifically for ADHD learners."),
] + [(aid, PRINT_LINE) for aid in (12, 17, 22, 30, 32, 35, 57, 89, 90)] \
  + [(aid, "Download files total 440 KB.") for aid in (12, 13, 15, 16, 17, 22, 30, 31, 32, 35, 56, 57, 58, 89, 90)]
BUNDLES = {"p165", "p167"}      # their text comes from gumroad_bundles (tested below)
WORST = {"p57", "p89", "p90"}
SAMPLES_ARE_RESUMES = (30, 56, 57, 58, 89, 90)


def facts_of(pack):
    return file_facts.read(pack)


class Sentences(unittest.TestCase):
    def test_every_exact_live_sentence_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            packs = p2_live25.make_all(tmp)
            for aid, line in LIVE:
                facts = facts_of(packs[aid])
                name, good = listing_truth.true_title(facts), file_facts.description(facts)
                clean = listing_truth.check(name, good, facts)
                self.assertTrue(set(listing_truth.check(name, line + "\n\n" + good, facts)) - set(clean), (aid, line))

    def test_the_two_shared_summary_lines_count_as_missing(self):
        for line in (SPREADSHEET_SUMMARY, RESUME_SUMMARY, "", "Get it instantly on, download."):
            self.assertTrue(repairs.summary_gap({"custom_summary": line}), line)
        self.assertFalse(repairs.summary_gap({"custom_summary": "A pet care tracker with 4 tabs."}))
        self.assertFalse(repairs.summary_gap({}))

    def test_good_sentences_are_not_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            facts = facts_of(p2_live25.make_all(tmp)[12])
            for line in ("Open an hour before you start.", "It is an XLSX workbook.", "Use an honest estimate.",
                         f"Download files total {facts['zip_kb']} KB."):
                self.assertEqual(listing_truth.live_text_problems("", line, facts), [])
                self.assertEqual(claim_check.check(line, facts)[1], [], line)
                import listing_lint
                self.assertEqual(listing_lint.garble_issues(line), [], line)

    def test_article_is_right_after_a_brand_is_removed(self):
        import title_safety
        self.assertEqual(title_safety.clean_brand_text("A cover letter and an Excel job tracker."), "A cover letter and a job tracker.")
        self.assertEqual(title_safety.clean_brand_text("Take an Excel hour planner."), "Take an hour planner.")
        self.assertEqual(title_safety.fix_known_swaps("an job tracker, an hour, an XLSX file"), "a job tracker, an hour, an XLSX file")
        self.assertEqual(title_safety.fix_known_swaps("DOCX: open in a compatible document editor processor."),
                         "DOCX: open in a compatible word processor.")

    def test_word_cleaner_never_leaves_half_an_import_line(self):
        out = upload_pack._clean_description("Opens in Microsoft Excel, or import a copy into Google Sheets and check the layout.")
        self.assertNotIn("import a copy", out)
        self.assertTrue(out.startswith("Opens in Microsoft Excel."), out)

    def test_shop_pictures_beside_the_zip_are_not_buyer_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with zipfile.ZipFile(folder / "product.zip", "w") as z:
                z.writestr("budget.xlsx", "x")
            (folder / "gallery.png").write_bytes(b"x")
            files = store_kits.gumroad_pack_files(folder)
            self.assertEqual([f["name"] for f in files], ["budget.xlsx"])
            self.assertNotIn("print shop", " ".join(store_kits.gumroad_how_to_use(files)))


class ThreeLines(unittest.TestCase):
    def test_first_three_lines_and_faq_from_the_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            for aid, pack in p2_live25.make_all(tmp).items():
                facts = facts_of(pack)
                text = file_facts.description(facts)
                lines = text.split("\n")
                self.assertEqual(lines[:3], file_facts.intro(facts), aid)
                self.assertEqual(lines[3], "", aid)
                self.assertTrue(lines[1].startswith("For "), lines[1])
                self.assertGreaterEqual(text.count("Q: "), 3, aid)
                self.assertEqual(claim_check.check(text, facts)[1], [], aid)
                for fmt, word in (("pdf", "PDF"), ("xlsx", "workbook"), ("docx", "Word")):
                    if word in lines[2]:
                        self.assertIn(fmt, facts["formats"], (aid, lines[2]))


    def test_bundle_page_starts_with_the_same_three_lines(self):
        from types import SimpleNamespace
        import gumroad_bundles
        members = [SimpleNamespace(aid=n, name=f"Budget Tracker {n}") for n in (1, 2, 3)]
        lines = gumroad_bundles.description_text("Budget", members, {1: "u1", 2: "u2", 3: "u3"}).split("\n")
        self.assertIn("3 budget packs in one download", lines[0])
        self.assertTrue(lines[1].startswith("For anyone who needs all 3 packs"))
        self.assertTrue(lines[2].startswith("Unzip it"))
        self.assertEqual(lines[3], "")


class TwentyFivePages(fixture.TwentyFiveTrue):
    """The same 25 pages with the lead's exact sentences put back in; only the guarded repair may fix them."""
    test_queue_finishes_25_of_25_store_page_first = None
    test_bundle_keeps_its_list_and_links = None
    test_taken_title_does_not_stop_the_queue = None
    test_store_ignores_a_write_then_the_queue_stops_that_day = None

    def setUp(self):
        super().setUp()
        for aid, line in LIVE:
            self.remote[f"p{aid}"]["description"] += f"<p>{line}</p>"
        for row in p2_live25.ROWS:
            self.remote[f"p{row[0]}"]["custom_summary"] = \
                RESUME_SUMMARY if row[0] in SAMPLES_ARE_RESUMES else SPREADSHEET_SUMMARY

    def clean(self):
        out = []
        for pid, p in self.remote.items():
            facts = facts_of(self.packs[int(pid[1:])])
            facts["delivered"] = file_facts.delivered(p)
            peers = [o for o in self.remote.values() if o["id"] != pid]
            if not listing_truth.check(p["name"], p["description"], facts, peers, facts["delivered"]) \
                    and not repairs.summary_gap(p) and (pid in BUNDLES or all(
                        line in listing_truth._plain(p["description"]) for line in file_facts.intro(facts)[1:])):
                out.append(pid)
        return out

    def test_false_promises_first_then_every_page_clean(self):
        before = copy.deepcopy(self.remote)
        self.assertEqual(self.clean(), [])
        first = repairs.run(self.db, self.root, self.day(0), self.client)
        self.assertEqual(set(first), WORST)
        for n in range(1, 14):
            self.assertLessEqual(len(repairs.run(self.db, self.root, self.day(n), self.client)), 3)
        clean = self.clean()
        self.assertEqual(sorted(set(self.remote) - set(clean)), [])        # 25 of 25
        self.assertEqual(repairs.run(self.db, self.root, self.day(14), self.client), [])      # and then quiet
        for pid, p in self.remote.items():
            self.assertEqual(repairs.invariant(p), repairs.invariant(before[pid]))
        summaries = [p["custom_summary"] for p in self.remote.values()]
        self.assertFalse(any(listing_truth.shared_line(s) for s in summaries))

    def test_our_own_older_text_is_rewritten_when_the_rules_got_stricter(self):
        self.remote["p57"]["description"] = "<p>" + SHEET_LINE + "</p>"
        repairs.save_fix(self.remote["p57"], {}, ["x"], self.db, self.day(-1))
        for n in range(9):
            repairs.run(self.db, self.root, self.day(n), self.client)
        self.assertIn("p57", self.clean())

    def test_a_page_the_files_cannot_make_true_is_one_owner_question(self):
        self.remote["p57"]["description"] = "<p>You get lifetime access.</p>"
        repairs.save_fix(self.remote["p57"], {}, ["x"], self.db, self.day(-1))     # exactly what the robot wrote last
        real = repairs.remaining
        with fixture.mock.patch.object(repairs, "remaining", side_effect=lambda p, *a: (
                ["claim: format not in files: png"] if p["id"] == "p57" else real(p, *a))):
            for n in range(9):
                repairs.run(self.db, self.root, self.day(n), self.client)
        items = [i for i in auto.get(repairs.STORE_TODO_KEY, [], self.db) if i["what"] == "offshop"]
        self.assertEqual([i["aid"] for i in items], [57])
        rows = [r for r in owner_todo._store(self.db) if "57" in r["what"]]
        self.assertEqual(len(rows), 1)
        self.assertIn("shop nunchi teeseyyala?", rows[0]["what"])
        self.client.disable.assert_not_called()                                    # the robot never takes it off itself


if __name__ == "__main__":
    unittest.main()
