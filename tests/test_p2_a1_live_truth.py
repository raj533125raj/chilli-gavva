"""P2-A-1: the truth gate on the 25 live listings' public text of 16 Dec (cowork-out4/5 notes as fixtures).
Every wrong phrase the notes quote must be caught; the 4 clean stand-ins pass; store-page products come first."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import listing_live_check as live_check  # noqa: E402
import listing_truth  # noqa: E402
import p2_live25  # noqa: E402


class LiveTruthGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = p2_live25.make_all(cls.tmp.name)
        cls.live = p2_live25.live_products()
        cls.rows = live_check.failures(cls.live, lambda p: cls.packs[int(p["id"][1:])], p2_live25.visible_ids())
        cls.by_id = {r["id"]: r["reasons"] for r in cls.rows}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def has(self, pid, part):
        self.assertTrue(any(part in r for r in self.by_id.get(pid, [])), (pid, part, self.by_id.get(pid)))

    def test_25_live_21_fail_4_pass(self):
        self.assertEqual(len(self.live), 25)
        self.assertEqual(live_check.summary(self.live, self.rows), "Truth gate: 4/25 pass; 21 fail (9 on store page)")
        self.assertEqual({r["id"] for r in self.rows} & {"p201", "p202", "p203", "p204"}, set())

    def test_store_page_products_first(self):
        flags = [r["visible"] for r in self.rows]
        self.assertEqual(flags, sorted(flags, reverse=True))

    def test_every_noted_phrase_is_caught(self):
        self.has("p12", "promise: debt-free")
        self.has("p12", "promise: pre-tested")
        self.has("p12", "'a' before a vowel: a account")
        self.has("p13", "'a' before a vowel: a easy")    # passed the old gate
        self.has("p17", "promise: any language setting")
        self.has("p22", "condition word as a promise: ADHD")
        self.has("p22", "file name not in the ZIP: adhd-student-planner-A4.pdf")
        self.has("p36", "title writes SaaS as Saas")     # passed the old gate
        self.has("p56", "file name not in the ZIP")
        self.has("p57", "promise: Lifetime access")
        self.has("p58", "promise: in minutes")
        self.has("p31", "tab not in files: Grooming")
        self.has("p90", "count not in files: seven")
        self.has("p89", "format not in files: slides")
        self.has("p39", "title says the buyer twice")
        self.has("p110", "title says the buyer twice")
        self.has("p165", "bundle item is not a live title")
        self.has("p167", "bundle item is not a live title")
        for pid in ("p15", "p16", "p17", "p30", "p56", "p58", "p57", "p89", "p90"):
            self.has(pid, "same title as another listing")

    def test_honest_text_is_not_flagged(self):
        facts = file_facts.read(self.packs[201])
        for text in ("This planner does not promise a debt-free life.", "Plan A and plan B.",
                     "An easy log. A one-page sheet. A European size.", "Open habit-tracker-A4.pdf to print."):
            self.assertEqual(listing_truth.live_text_problems("Habit Tracker Printable PDF", text, facts), [], text)

    def test_kinds_count(self):
        kinds = live_check.kinds(self.rows)
        self.assertGreaterEqual(kinds["same title as another listing"], 9)
        self.assertIn("promise", kinds)

    def test_unreadable_pack_is_not_judged(self):
        rows = live_check.failures(self.live[:1], lambda p: None)
        self.assertEqual(rows[0]["reasons"], ["pack files not on this robot (not judged)"])


if __name__ == "__main__":
    unittest.main()
