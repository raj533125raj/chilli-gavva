"""Lead ADD-ON (9 Dec): condition words (ADHD etc.) are never used as a promise in titles, descriptions or buyer
file names (neutral wording only; honest negations stay); near-copy products are caught, not only equal titles."""
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("CHILLI_TEST", "1")

import title_safety  # noqa: E402


class NeutralWording(unittest.TestCase):
    def test_rewrites(self):
        cases = {
            "ADHD Planner Printable": "Focus Planner Printable",
            "ADHD Focus Planner Printable": "Focus Planner Printable",
            "Energy-Based Daily Planner for ADHD and Neurodivergent Adults": "Energy-Based Daily Planner for Adults",
            "This planner is designed specifically for ADHD learners.": "This planner is designed specifically for learners.",
            "An ADHD-friendly planner with brain dump pages.": "A simple planner with brain dump pages.",
            "Many people with ADHD lose track of time.": "Many people lose track of time.",
            "undated adhd planner": "undated focus planner",
        }
        for before, after in cases.items():
            self.assertEqual(title_safety.neutral_condition(before), after, before)
            self.assertEqual(title_safety.condition_words(after), [], after)

    def test_honest_negation_stays(self):
        text = "This is not a treatment for ADHD."
        self.assertEqual(title_safety.neutral_condition(text), text)
        self.assertEqual(title_safety.condition_words(text), [])

    def test_titles_and_listing_text(self):
        self.assertIn("condition word as a promise (neutral wording only)", title_safety.title_issues("ADHD Planner"))
        self.assertEqual(title_safety.rewrite_title("ADHD Daily Planner Printable"), "Focus Daily Planner Printable")
        clean = title_safety.sanitize_claim_text("A printable planner designed specifically for ADHD learners.")
        self.assertEqual(title_safety.condition_words(clean), [])
        import listing_lint
        listing = ("Title: ADHD Planner Printable for Busy Adults With Brain Dump Pages\n\nDescription:\nA planner.\n\n"
                   "Tags: planner, printable, focus")
        failed = {name for name, level, _ in listing_lint.quality_checks(listing) if level == "FAIL"}
        self.assertIn("condition words", failed)

    def test_file_names(self):
        import product_builder
        self.assertEqual(product_builder._slug("ADHD Student Planner"), "student-planner")
        self.assertNotIn("adhd", product_builder._slug("Energy-Based Daily Planner for ADHD Adults"))
        self.assertEqual(title_safety.condition_words("Files: adhd-student-planner.pdf"), [])   # text: not a promise
        self.assertEqual(title_safety.condition_words("adhd student planner.pdf", files=True), ["adhd"])


class GateAndFacts(unittest.TestCase):
    def pack(self, root, files):
        pack = Path(root) / "22-student-planner"
        pack.mkdir()
        with zipfile.ZipFile(pack / "product.zip", "w") as z:
            z.writestr("README.md", "# Student Planner\n\nOpen the PDF.\n")
            for name in files:
                z.writestr(name, "%PDF-1.4\n1 0 obj << /Type /Page >> endobj\n%%EOF")
        return pack

    def test_new_listing_held_for_condition_file_name(self):
        import file_facts
        import listing_truth
        with tempfile.TemporaryDirectory() as tmp:
            pack = self.pack(tmp, ["adhd-student-planner-A4.pdf"])
            facts = file_facts.read(pack)
            self.assertNotIn("adhd", facts["topic"])
            reasons = listing_truth.gate("Student Planner Printable PDF for Students",
                                         "A student planner printable.", pack)
        self.assertTrue(any("file name uses a condition word" in r for r in reasons), reasons)

    def test_condition_promise_in_live_text_is_a_reason(self):
        import file_facts
        import listing_truth
        with tempfile.TemporaryDirectory() as tmp:
            facts = file_facts.read(self.pack(tmp, ["student-planner-A4.pdf"]))
        reasons = listing_truth.check("Student Planner Printable", "Designed specifically for ADHD learners.", facts)
        self.assertIn("condition word as a promise: ADHD", reasons)

    def test_near_copy_products(self):
        import listing_truth
        shared = " ".join(f"template{i}" for i in range(60))          # section headings, FAQ, license lines
        def text(topic):
            return shared + " " + " ".join(f"{topic}{i}" for i in range(12))
        others = [dict(id=f"p{n}", name=f"Pack {n}", description=text(f"topic{n}")) for n in range(5)]
        facts = {"buyer_files": [], "formats": []}
        self.assertEqual([r for r in listing_truth.check("Title A", text("pack30"), facts, others)
                          if "near-copy" in r], [])                    # same template, different product: fine
        twin = others + [dict(id="p56", name="Different", description=text("pack30"))]
        self.assertIn("near-copy of another listing", listing_truth.check("Title A", text("pack30"), facts, twin))
        self.assertFalse(listing_truth.near_copy("short text", "short text"))   # tiny texts: titles rule covers

if __name__ == "__main__":
    unittest.main()
