"""CUD-1: Cowork buyer FAQ answers go into the listing FAQ only when the pack's file facts back them;
unbacked answers are dropped and logged."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import buyer_faq  # noqa: E402
import cowork_gate  # noqa: E402
import file_facts  # noqa: E402

RESUME = {"formats": ["docx", "xlsx"], "buyer_files": ["resume.docx", "cover-letter.docx", "job-tracker.xlsx"],
          "sheets": {"job-tracker.xlsx": ["Job Applications"]}, "pdf_sizes": []}
PLANNER_A4 = {"formats": ["pdf"], "buyer_files": ["student-planner-A4.pdf"], "pdf_sizes": ["A4"]}
PLANNER_BOTH = dict(PLANNER_A4, buyer_files=["student-planner-A4.pdf", "student-planner-Letter.pdf"],
                    pdf_sizes=["A4", "Letter"])
SUBS = {"formats": ["xlsx"], "buyer_files": ["subscription-cost-monitor.xlsx"],
        "sheets": {"subscription-cost-monitor.xlsx": ["Subscriptions", "Summary"]}, "sheet_count": 2}


class Pick(unittest.TestCase):
    def test_niche_from_files(self):
        self.assertEqual(buyer_faq.niche(RESUME), "resume")
        self.assertEqual(buyer_faq.niche(SUBS), "subscription")
        self.assertEqual(buyer_faq.niche(PLANNER_A4), "planner")
        self.assertEqual(buyer_faq.niche({"buyer_files": ["habit.zip"], "formats": []}), "")

    def test_size_answer_only_when_both_sizes_are_in_the_files(self):
        chosen, dropped = buyer_faq.pick(PLANNER_A4)
        self.assertNotIn("Which size do I print?", [q for q, _ in chosen])
        self.assertIn(("Which size do I print?", "files do not show A4 and Letter PDF pages"), dropped)
        chosen, _ = buyer_faq.pick(PLANNER_BOTH)
        self.assertIn("Which size do I print?", [q for q, _ in chosen])

    def test_condition_answer_never_used_and_logged(self):
        with self.assertLogs("buyer_faq", "INFO") as logs:
            chosen, dropped = buyer_faq.pick(PLANNER_BOTH)
        self.assertFalse(any("ADHD" in q + a for q, a in chosen))
        self.assertTrue(any("ADHD" in line for line in logs.output))

    def test_pdf_answer_only_without_a_pdf(self):
        self.assertIn("What file type is the resume?", [q for q, _ in buyer_faq.pick(RESUME, limit=5)[0]])
        with_pdf = dict(RESUME, formats=["docx", "xlsx", "pdf"])
        self.assertNotIn("What file type is the resume?", [q for q, _ in buyer_faq.pick(with_pdf, limit=5)[0]])

    def test_every_used_answer_passes_the_gate_and_cap(self):
        for facts in (RESUME, PLANNER_BOTH, SUBS):
            chosen, _ = buyer_faq.pick(facts)
            self.assertLessEqual(len(chosen), buyer_faq.MAX_EXTRA)
            for _q, answer in chosen:
                self.assertEqual(cowork_gate.clean(answer, facts), (answer, []))

    def test_answers_reach_the_listing_description(self):
        text = file_facts.description(dict(SUBS, has_license=True, license_personal=True))
        faq = text.split("FAQ\n", 1)[1]
        self.assertIn("Q: Will it remind me before a renewal?", faq)
        self.assertIn("Q: What exactly do I get?", faq)          # the facts-only FAQ stays first



class OnePerListing(unittest.TestCase):
    def test_one_rotated_answer_so_sibling_packs_differ(self):
        seen = set()
        for name in ("Resume Kit Blue", "Resume Kit Green", "Resume Kit Grey", "Resume Kit Teal", "Resume Kit Red"):
            extra = buyer_faq.for_listing(dict(RESUME, product_name=name))
            self.assertEqual(len(extra), 1)
            self.assertEqual(extra, buyer_faq.for_listing(dict(RESUME, product_name=name)))   # stable
            seen.add(extra[0][0])
        self.assertGreaterEqual(len(seen), 2)
        self.assertEqual(buyer_faq.for_listing({"buyer_files": ["habit.zip"], "formats": []}), [])

if __name__ == "__main__":
    unittest.main()
