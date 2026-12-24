"""B12-U1: false truth-gate blocks removed, real lies fixed at the source — one test per reason held."""
import test_cache  # a pack another test already built is only copied
import os
import sys
import tempfile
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


class ListingTextAtTheSource(unittest.TestCase):
    def test_excel_promise_dropped_without_a_workbook(self):
        import product_builder
        text = ("**Why you'll love it:**\n- Works in Excel, Google Sheets and Notion\n- Print as often as you like\n\n"
                "A calm planner. Open it in Excel any time. Personal use only.")
        out = product_builder._drop_unbacked_app_lines(text)
        self.assertNotIn("Excel", out)
        self.assertNotIn("Google Sheets", out)
        self.assertIn("- Print as often as you like", out)
        self.assertIn("A calm planner.", out)
        self.assertIn("Personal use only.", out)

    def test_excel_kept_when_the_files_have_a_workbook(self):
        import product_builder
        facts = {"files": ["budget.xlsx"], "pdf_sizes": [], "kind": "sheets", "pages": 0, "sheets": ["Budget"],
                 "md": {}, "csv": {}, "titles": [], "headings": [], "formulas": 2, "validations": 0, "charts": 0}
        out = product_builder._delivery_text("Works in Excel.", {"kind": "sheets"}, facts)
        self.assertIn("Excel", out)

    def test_opening_never_repeats_spreadsheet(self):
        import file_facts
        facts = {"buyer_files": ["monthly-bills-budget-spreadsheet.xlsx"], "sheets": {"x.xlsx": ["Instructions", "Budget"]},
                 "sheet_count": 2, "formats": ["xlsx"], "pages": {}}
        with mock.patch.object(file_facts, "thing_name", return_value="monthly bills budget spreadsheet"):
            line = file_facts.opening(facts)
        self.assertNotIn("spreadsheet spreadsheet", line.lower())
        self.assertIn("with 2 tabs", line)
        with mock.patch.object(file_facts, "thing_name", return_value="monthly bills"):
            self.assertIn("monthly bills spreadsheet with 2 tabs", file_facts.opening(facts))

    def test_first_tag_is_the_title_topic(self):
        import listing_lint
        import upload_pack
        title = "Energy-Based Daily Planner for Busy Adults"
        tags = upload_pack._clean_tags(["printable daily planner", "digital download", "printable"], title)
        self.assertEqual(tags[0], "daily planner")
        rules = dict((name, level) for name, level, _ in listing_lint.quality_checks(
            f"Title: {title}\nTags: {', '.join(tags)}\n"))
        self.assertEqual(rules["keyword"], "PASS")
        # A tag that already matches the title stays first; brand words never become the keyword.
        self.assertEqual(upload_pack._clean_tags(["budget planner", "x tag", "y tag"], "Budget Planner Pack")[0],
                         "budget planner")
        self.assertEqual(upload_pack._title_keyword("Notion Template for Students"), "template")


class NotionThinContent(unittest.TestCase):
    def test_short_page_gets_the_real_guide_and_placeholder_goes(self):
        import product_builder
        text = product_builder._notion_page_text(
            {"title": "Start Here", "markdown": "# Start Here\n\nHow to use this template..."}, "Client Projects")
        self.assertGreaterEqual(len(text), product_builder.NOTION_MIN_PAGE_CHARS)
        self.assertNotIn("...", text)
        self.assertIn("## How to use it", text)
        trailing = product_builder._notion_page_text({"title": "Notes", "markdown": "Write ideas here..."}, "P")
        self.assertNotIn("...", trailing)

    def test_thin_table_gets_marked_example_rows(self):
        import product_builder
        rows = product_builder._notion_rows({"columns": ["Name", "Status"], "rows": [["Sample", "Lead"]]})
        self.assertEqual(len(rows), product_builder.NOTION_MIN_ROWS)
        self.assertEqual(rows[0], ["Sample", "Lead"])
        self.assertEqual(rows[1], ["Example 2", ""])


class PrintRulesOnlyWhereTheyApply(unittest.TestCase):
    def test_contents_list_detection(self):
        import pdf_print_check
        art = [{"items": [("F2", 30, 50, 400, "BREATHE IN PEACE"), ("F1", 9, 50, 30, "Page 1 of 3")]}]
        planner = [{"items": [("F2", 12, 50, 400, "Inside this pack"), ("F1", 9, 50, 30, "Page 1 of 5")]}]
        labels = [{"items": [("F1", 10, 50, 400, "Pages 3-4")]}]
        self.assertFalse(pdf_print_check._has_contents_list(art))
        self.assertTrue(pdf_print_check._has_contents_list(planner))
        self.assertTrue(pdf_print_check._has_contents_list(labels))

    @unittest.skipUnless(HAVE_PIL, "Pillow needed for the builders")
    def test_wall_art_and_tablet_planner_pass_deep_qa(self):
        import product_builder
        import product_qa_deep
        import sell_proof
        with tempfile.TemporaryDirectory() as out:
            for kind in ("wall_art", "digital_planner"):
                folder = test_cache.build_product(sell_proof.spec_for(kind), 7, out_dir=out)
                kinds = {p["kind"] for p in product_qa_deep.check_folder(os.path.join(out, folder))["problems"]}
                self.assertNotIn("missing_pdf_size", kinds, kind)
                self.assertNotIn("print_navigation", kinds, kind)

    def test_paper_pdf_still_needs_both_sizes(self):
        import product_qa_deep
        with tempfile.TemporaryDirectory() as out:
            pdf = (b"%PDF-1.4\n1 0 obj\n<< /Type /Page /MediaBox [0 0 595.28 841.89] >>\nendobj\n%%EOF")
            Path(out, "planner-A4.pdf").write_bytes(pdf)
            self.assertFalse(product_qa_deep._tablet_only_pdf(os.path.join(out, "planner-A4.pdf")))
            kinds = {p["kind"] for p in product_qa_deep.check_folder(out)["problems"]}
            self.assertIn("missing_pdf_size", kinds)


class HeldReasonIsNamed(unittest.TestCase):
    def test_truth_problem_becomes_the_reason(self):
        import launch_pack
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "a.db")
            import truth_gate_audit
            db = truth_gate_audit._db(tmp)
            import guardrails
            conn = guardrails.connect(db)
            niche, title, body, what = truth_gate_audit.REAL_LIKE[0]
            truth_gate_audit._row(conn, 1, niche, title, truth_gate_audit._draft(title, what))
            conn.commit()
            conn.close()
            reply = truth_gate_audit.ai_reply(niche, title, body, what)
            held = {"verdict": "needs fix", "score": 92, "problems": ["Text cut off in the listing images"]}
            with mock.patch.object(launch_pack, "is_eligible", return_value=True), \
                    mock.patch.object(launch_pack, "truth_check_folder", return_value=held), \
                    mock.patch.object(launch_pack, "evaluate_pack_quality",
                                      return_value=(100, ["Complete upload-ready launch pack passing all quality standards"])), \
                    mock.patch("product_builder.build_product", return_value=None), \
                    mock.patch("product_builder._delivery_facts", return_value={}), \
                    mock.patch("product_builder._buyer_listing", return_value=None), \
                    mock.patch.object(launch_pack, "_format_launch_listing", return_value="# T\n"):
                os.makedirs(os.path.join(tmp, "p", f"1-{__import__('product_builder')._slug(title)}"), exist_ok=True)
                result = launch_pack.build_launch_pack(1, db_path=db, out_dir=os.path.join(tmp, "p"),
                                                       llm=lambda *a, **k: reply, max_fix_rounds=1)
        self.assertEqual(result["status"], "needs_fix")
        self.assertIn("Truth check issue: Text cut off in the listing images", result["reasons"])
        self.assertFalse(any(r.startswith("Complete upload-ready") for r in result["reasons"]))


@unittest.skipUnless(HAVE_PIL, "Pillow needed for the builders")
class RealLikePacksPassTruthAndKit(unittest.TestCase):
    def test_marketing_style_notion_and_planner_reach_truth_and_kit_ok(self):
        import truth_gate_audit
        picks = [truth_gate_audit.REAL_LIKE[i] for i in (5, 7)]     # planner (plain) + notion (marketing copy)
        with mock.patch.object(truth_gate_audit, "REAL_LIKE", picks), \
                mock.patch("sell_proof.FORMAT_ORDER", ["sheets"]):
            rows = truth_gate_audit.audit()
        for row in rows:
            self.assertEqual((row["verdict"], row["kit"]), ("truth OK", "kit OK"), row)


if __name__ == "__main__":
    unittest.main()
