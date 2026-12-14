import datetime as dt
from pathlib import Path
import tempfile
import unittest

import builder_family_budget as family
import money_sheets
import sheet_check


@unittest.skipUnless(money_sheets.HAS_PILLOW, 'Pillow required')
class FamilyBudgetTests(unittest.TestCase):
    def test_family_budget_real_tabs_year_totals_goals_and_overspending(self):
        import product_qa_deep
        with tempfile.TemporaryDirectory() as tmp:
            family.build({}, tmp)
            book = sheet_check.Book(Path(tmp) / 'family_budget.xlsx')
            self.assertTrue({'Income', 'Fixed Bills', 'Variable Spending', 'Sinking Funds', 'Savings Goals',
                             'Annual Overview', 'Dashboard', 'Example'} <= book.sheets.keys())
            day = (dt.date(2027, 1, 8) - sheet_check.EPOCH).days
            book.reset({('Settings', 'B3'): 2027, ('Income', 'A2'): day, ('Income', 'C2'): 43,
                        ('Fixed Bills', 'A2'): day, ('Fixed Bills', 'D2'): 7, ('Fixed Bills', 'E2'): 19,
                        ('Variable Spending', 'A2'): day, ('Variable Spending', 'D2'): 7, ('Variable Spending', 'E2'): 11,
                        ('Savings Goals', 'A2'): 'Sample goal', ('Savings Goals', 'B2'): 43,
                        ('Savings Log', 'A2'): day, ('Savings Log', 'B2'): 'Savings goal',
                        ('Savings Log', 'C2'): 'Sample goal', ('Savings Log', 'D2'): 7})
            self.assertEqual(book.cell('Fixed Bills', 'F2'), 12)
            self.assertEqual(book.cell('Savings Goals', 'D2'), 7)
            self.assertEqual(book.cell('Savings Goals', 'E2'), 36)
            self.assertEqual(book.cell('Annual Overview', 'B4'), 43)
            self.assertEqual(book.cell('Annual Overview', 'H4'), 6)
            self.assertEqual(book.cell('Annual Overview', 'H16'), 6)
            self.assertEqual(book.cell('Summary', 'B8'), 6)
            self.assertEqual(book.calculate()[1], [])
            result = product_qa_deep.check_folder(tmp)
            self.assertEqual(result['verdict'], 'ready', result)

    def test_existing_seed_routes_to_real_builder_without_adding_a_seed(self):
        import niche_scores
        import product_builder
        import format_registry
        candidate = next(c for c in niche_scores.CANDIDATES if c['key'] == 'family_budget')
        self.assertEqual(sum(c['key'] == 'family_budget' for c in niche_scores.CANDIDATES), 1)
        payload = 'FORMAT: sheets\nTITLE: ' + candidate['idea'] + '\n' + candidate['topic']
        title = '[Budget Sheets Agent] ' + candidate['idea']
        self.assertEqual(product_builder.draft_format(title, payload), 'family_budget')
        niche = product_builder.niche_for_draft(title, payload)
        spec, reason = product_builder.fallback_spec(niche, payload)
        self.assertIsNone(reason)
        self.assertEqual(spec['kind'], 'family_budget')
        self.assertIsNotNone(format_registry.get_builder('family_budget'))
        self.assertEqual(product_builder.niche_of(title), 'Budget Sheets Agent')


if __name__ == '__main__':
    unittest.main()
