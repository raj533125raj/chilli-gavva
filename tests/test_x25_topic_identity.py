import unittest

import niche_scout
import niche_topics
import topic_identity as identity


class BuyerTopicTests(unittest.TestCase):
    def test_four_live_wording_regressions(self):
        cases = (
            ('Families Gear Budget Spreadsheet for musicians and guitar gear', 'Musicians Gear Budget Spreadsheet'),
            ('Students Daily College Student Spreadsheet', 'College Students Study Records Spreadsheet'),
            ('Managers Daily Revenue Tracker Spreadsheet for SaaS MRR', 'SaaS Founders Monthly Revenue Tracker Spreadsheet'),
            ('Freelancers Small Online Spreadsheet for Freelancers income and expense records', 'Freelancers Income And Expense Tracker Spreadsheet'),
        )
        for old, expected in cases:
            with self.subTest(old=old):
                result = identity.idea(old)
                self.assertTrue(result.startswith(expected), result)
                title = result.split(';')[0]
                self.assertNotIn('Daily', title)
                self.assertNotIn('Small Online', title)
                self.assertNotIn('for Freelancers', title)
                proposal = niche_scout.clean(dict(buyer='generic families', job=old,
                    format='sheets', why='Reusable records from topic evidence', first_product_idea=old))
                self.assertIsNotNone(proposal)
                self.assertEqual(proposal['first_product_idea'], expected)

    def test_unknown_topic_is_preserved_and_scout_prompt_carries_matching_rule(self):
        self.assertEqual(identity.idea('Illustrator milestone tracker'), 'Illustrator milestone tracker')
        prompt = niche_topics.suggest_prompt('Budget Sheets Agent', 'records', [])
        self.assertIn('musician gear: musicians', prompt)
        self.assertIn('SaaS MRR: SaaS founders', prompt)
