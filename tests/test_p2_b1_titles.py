"""P2-B-1: cowork short titles that sell (path-f) -> gated candidates -> tournament winner / live repair title."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("CHILLI_TEST", "1")

import file_facts  # noqa: E402
import p2_live25  # noqa: E402
import title_options  # noqa: E402
import title_tournament  # noqa: E402


class ShortTitles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.packs = p2_live25.make_all(cls.tmp.name)
        cls.facts = {aid: file_facts.read(p) for aid, p in cls.packs.items()}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_options_file_no_hold_no_check_no_money(self):
        import json
        raw = title_options.OPTIONS_FILE.read_text()
        titles = " | ".join(t for v in json.loads(raw)["options"].values() for t in v)
        self.assertNotIn("HOLD", titles)
        self.assertNotIn("CHECK", titles)
        self.assertNotRegex(raw, r"\$|USD|\d+\.\d\d")
        self.assertEqual(title_options.options(57), [])            # HOLD product: no titles
        self.assertEqual(len(title_options.options(36)), 5)
        self.assertEqual(title_options.options(36)[0], "SaaS Revenue Tracker Spreadsheet for Managers")   # best first

    def test_gate_rules(self):
        f = self.facts[31]
        bad = {
            "Pet Care Cost Tracker Spreadsheet for Dog or Cat Owners": "word not in the files: Dog",
            "Pet Expense Tracker Spreadsheet (Sheets)": "format not in files: Sheets",
            "Daily Pet Expense Tracker Spreadsheet": "padding word: Daily",
            "Pet Expense Tracker Spreadsheet Printable PDF": "format not in files: pdf",
            "Best Pet Expense Tracker Spreadsheet": "hype",
            "Pet Expense Tracker Spreadsheet with Every Supplies Tracker Tab Listed": "longer than 60",
            "Families Pet Expense Tracker Spreadsheet": "buyer word not in the pack: Families",
        }
        for title, why in bad.items():
            self.assertTrue(any(why in r for r in title_options.reasons(title, f)), (title, title_options.reasons(title, f)))
        self.assertEqual(title_options.reasons("Pet Expense Tracker Template for Excel", f), [])
        self.assertIn("too close to another live title",
                      title_options.reasons("Pet Expense Tracker Template for Excel", f,
                                            ["Pet Expense Tracker Template for Excel Users"]))
        self.assertEqual(title_options.reasons("Freelancer Income Log Spreadsheet for Small Online Shops",
                                               self.facts[110]), ["hype/guaranteed claim"])   # 'Small Online Shops' ok

    def test_winners_are_short_and_true(self):
        wins = {aid: title_options.best(aid, self.facts[aid]) for aid in self.facts if title_options.options(aid)}
        self.assertEqual(wins[13], "Freelancer Invoice Log Spreadsheet with Overdue List")
        self.assertEqual(wins[36], "SaaS Revenue Tracker Spreadsheet for Managers")
        self.assertEqual(wins[110], "")       # every option needs 'Income' (never written by the robot): owner /todo
        self.assertEqual(wins[12], "")        # 'Loans and Cards' etc. are not in the files: robot's own true title
        for aid, title in wins.items():
            self.assertLessEqual(len(title), 60, aid)
            self.assertNotRegex(title, r"(?i)\b(daily|adhd|seven|free|hold)\b")
        self.assertGreaterEqual(sum(1 for t in wins.values() if t), 14)

    def test_tournament_takes_the_gated_option(self):
        tmpdb = os.path.join(self.tmp.name, "t.db")
        result = title_tournament.run(self.packs[36], "sheets", 36, "Saas Revenue Tracker Spreadsheet for Managers",
                                      tmpdb)
        self.assertEqual(result["A"], "SaaS Revenue Tracker Spreadsheet for Managers")
        self.assertIn("cowork short title, truth-gated", result["scores"][0]["reasons"])
        taken = title_tournament.run(self.packs[36], "sheets", 36, "", tmpdb,
                                     excluded_titles=["SaaS Revenue Tracker Spreadsheet for Managers"])
        self.assertNotEqual(taken["A"], "SaaS Revenue Tracker Spreadsheet for Managers")   # never a live title twice
        self.assertEqual(title_tournament.cowork_picks(self.packs[36], 999), [])            # no options: old rules


if __name__ == "__main__":
    unittest.main()
