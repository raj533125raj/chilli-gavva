"""Found by the lead on 25 December by sending every recipe through the real shop door: undated planners had their word twice and became a thin
planner, Indian workbooks were stopped at their guide and had no name the shop accepts."""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import draft_writer
import india_packs
import listing_truth
import planner_2027_shop
import upload_pack


def name_of(spec, angle):
    return draft_writer.compose(spec, angle).splitlines()[0].split(': ', 1)[1]


class Names(unittest.TestCase):
    def test_every_year_planner_recipe_leads_back_to_its_own_edition(self):
        rows = planner_2027_shop.specs(draft_writer)
        self.assertEqual(len(rows), len(planner_2027_shop.ALL))
        self.assertEqual(len({(row['kind'], row['job']) for row in rows}), len(rows))        # the key of a recipe stays its own
        for edition, spec in zip(planner_2027_shop.ALL, rows):
            name = name_of(spec, spec['angles'][0])
            self.assertEqual(planner_2027_shop.edition_for(name), edition, name)
            words = [w for w in name.lower().split() if w not in ('and',)]
            self.assertEqual(len(words), len(set(words)), name)

    def test_every_indian_pack_has_a_name_that_says_what_it_is(self):
        for spec in india_packs.specs(draft_writer):
            for angle in spec['angles']:
                name = name_of(spec, angle)
                self.assertFalse([r for r in listing_truth.title_shape(name) if 'does not say what' in r], name)
        for thin in ('Kirana Shop Spreadsheet', 'Families Spreadsheet', 'Stock', 'Spreadsheet for Order Lovers'):
            self.assertIn('title does not say what the product is (tracker, planner, budget ...)', listing_truth.title_shape(thin), thin)


class Promises(unittest.TestCase):
    def test_a_tab_called_refunds_is_no_promise(self):
        import claim_check
        facts = {'files': ['a.xlsx'], 'buyer_files': ['a.xlsx'], 'formats': ['xlsx'], 'sheets': {'a.xlsx': ['Bookings', 'Refunds', 'Group Tours']}, 'sheet_count': 3}
        for line in ('a.xlsx: Excel workbook; tabs: Bookings, Refunds, Group Tours', 'It has Bookings, Group Tours and Refunds.'):
            self.assertEqual([why for _s, why in claim_check.check(line, facts)[1] if 'store policy' in why], [], line)
        for line in ('Refunds within 30 days.', 'You get refunds, no questions asked.', 'Bookings, and refunds for unhappy buyers.', 'Tabs: Bookings, refunds are possible.'):
            self.assertTrue(claim_check.check(line, facts)[1], line)


class Guides(unittest.TestCase):
    def test_only_an_exact_copy_of_our_own_guide_passes(self):
        kept = sorted(upload_pack.GUIDES.glob('*.pdf'))
        self.assertGreaterEqual(len(kept), 60)
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / 'kirana-guide-A4.pdf'
            shutil.copyfile(kept[0], copy)
            upload_pack._scan(copy)
            data = bytearray(copy.read_bytes())
            data[-20] ^= 1
            copy.write_bytes(data)
            with self.assertRaises(ValueError):
                upload_pack._scan(copy)

    @unittest.skipUnless(shutil.which('pdftotext'), 'pdftotext required')
    def test_no_guide_names_a_price(self):
        for path in sorted(upload_pack.GUIDES.glob('*.pdf')):
            text = subprocess.run(['pdftotext', '-q', str(path), '-'], capture_output=True, timeout=30).stdout.decode('utf-8', 'replace')
            self.assertGreater(len(re.sub(r'\s', '', text)), 800, path.name)
            for line in text.splitlines():          # one cell of a drawn table is one line
                upload_pack._check_money(line, path.name)


if __name__ == '__main__':
    unittest.main()
