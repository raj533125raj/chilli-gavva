"""P2-I-1: Cowork product-FAQ answers reach the listing FAQ only when the pack's real files back them, pass the
truth gate, and never carry refund / promise / condition words. Uses the P2 25-listing fixture."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import listing_faq  # noqa: E402
import listing_truth  # noqa: E402
import p2_live25  # noqa: E402

BANNED = re.compile(r"refund|guarantee|interview|debt-free|adhd|anxiety|therapy|treat|cure|\b7-day\b", re.I)


class ListingFAQ(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = p2_live25.make_all(Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def faq(self, aid):
        return dict(file_facts.sections(file_facts.read(self.packs[aid]))["faq"])

    def test_topic_answers_only_where_files_show_the_topic(self):
        seen = {}
        for aid, folder in self.packs.items():
            facts = file_facts.read(folder)
            for q, a in listing_faq.pick(facts):
                seen[aid] = q
                self.assertNotRegex(q + " " + a, BANNED)
                self.assertIn(q, self.faq(aid))
        self.assertEqual(seen.get(31), "Does it give vet advice?")
        self.assertEqual(seen.get(17), "Does it tell me what to repair?")
        self.assertEqual(seen.get(16), "Does it tell me which books to buy?")
        self.assertEqual(seen.get(35), "Does it send invoices to vendors?")
        self.assertEqual(seen.get(15), "Is it accounting or tax software?")
        for aid in (30, 56, 58, 89, 90):        # resume kits: buyer_faq covers them; no extra topic answer
            self.assertNotIn(aid, seen)

    def test_no_answer_without_the_file_type(self):
        facts = dict(file_facts.read(self.packs[31]))
        facts["formats"] = ["pdf"]
        self.assertEqual(listing_faq.pick(facts), [])

    def test_gate_removal_drops_the_answer(self):
        facts = file_facts.read(self.packs[31])
        old = listing_faq.TOPICS[0]
        listing_faq.TOPICS[0] = old[:2] + ("No. It is debt-free in minutes.",) + old[3:]
        try:
            self.assertEqual(listing_faq.pick(facts), [])
        finally:
            listing_faq.TOPICS[0] = old

    def test_full_listing_text_still_passes_the_truth_gate(self):
        for aid in (31, 17, 16):
            facts = file_facts.read(self.packs[aid])
            text = file_facts.description(facts)
            title = listing_truth.true_title(facts)
            self.assertTrue(title, aid)
            result = listing_truth.check(title, text, facts)
            self.assertEqual(result, [], aid)


if __name__ == "__main__":
    unittest.main()
