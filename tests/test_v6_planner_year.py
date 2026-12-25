"""V6-D-2: the New Year planner of a later year is made for that year (it was always checked against 2027)."""
import json
import unittest
from unittest.mock import patch

import newyear_planner
import product_builder as builder
import product_year


class PlannerYear(unittest.TestCase):
    def made(self, draft_year, edition):
        draft = newyear_planner.draft(draft_year)
        with patch.object(product_year, 'edition_year', return_value=edition):
            return builder.fallback_spec(builder.niche_for_draft(newyear_planner.spec(draft_year)['title'], draft), draft)

    def test_every_december_the_next_year_can_be_made(self):
        for draft_year, edition in ((2027, 2027), (2028, 2028), (2027, 2028), (2032, 2032)):
            spec, why = self.made(draft_year, edition)
            self.assertIsNone(why)
            self.assertEqual((spec['year'], spec['dated_pages']['start'], spec['dated_pages']['end']),
                             (edition, f'{edition}-01-01', f'{edition}-12-31'))

    def test_a_year_nobody_can_use_becomes_the_start_year(self):
        niche = '2027 Planners Agent'
        for year, dated, wanted in ((2026, {}, 2027), ('2028', {}, 2027), (True, {}, 2027), (9999, {}, 2027), (None, {}, 2027),
                                    ('none', {'start': '2028-01-01', 'end': '2028-12-31'}, 2028)):
            data = {'name': 'Focus Planner', 'listing': {'title': 'Focus Planner', 'description': 'Dated pages.'}, 'year': year,
                    'pages': [{'title': 'Goals', 'sections': [{'heading': 'My goals', 'type': 'lines', 'count': 5}]}], 'dated_pages': dated}
            if year == 'none':
                del data['year']
            spec, why = builder.parse_spec(json.dumps(data), niche)
            self.assertIsNone(why)
            self.assertEqual(spec['year'], wanted)


if __name__ == '__main__':
    unittest.main()
