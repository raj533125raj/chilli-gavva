"""COD-1: title tournament on 6 real-like packs: 5 candidates, scored, A listed, B for day 7, private log."""
import json
import re
import sqlite3
import unittest
from unittest import mock
from pathlib import Path

import listing_builder
import title_tournament as tt
from tests.test_cxcd_listing import ReadyPacksFixture

KINDS = ((71, 'sheets'), (72, 'resume'), (73, 'debt_payoff'), (74, 'digital_planner'), (75, 'adhd_planner'),
         (76, 'biz_sheets'))
BAD = re.compile(r"(?i)\b(?:notion|canva|goodnotes|excel|etsy|gumroad|cure|treat|therapy|best|ultimate|guarantee\w*|income)\b")


class SixPacks(ReadyPacksFixture):
    PACKS = KINDS

    def packs(self):
        return {int(p.name.split('-')[0]): p for p in (self.products / 'upload').iterdir() if p.is_dir()}

    def test_five_candidates_scored_a_and_b_logged_privately(self):
        for aid, kind in KINDS:
            with self.subTest(kind=kind):
                pack = self.packs()[aid]
                result = tt.run(pack, kind, aid, db_path=self.db)
                self.assertEqual(len(result['scores']), tt.N_CANDIDATES)
                self.assertTrue(result['A'] and result['B'])
                self.assertNotEqual(result['A'], result['B'])
                top = sorted((r for r in result['scores'] if r['points']), key=lambda r: -r['points'])
                self.assertEqual(top[0]['points'], next(r['points'] for r in result['scores'] if r['title'] == result['A']))
                for title in (result['A'], result['B']):
                    self.assertIsNone(BAD.search(title), title)
                    own = next(r['reasons'][0] for r in result['scores'] if r['title'] == title).startswith('own ')
                    self.assertLessEqual(len([w for w in title.split() if w != 'for']), 10 if own else 6, title)      # the pack's own whole name may be longer
                    self.assertLessEqual(len(title), 70)
                logged = tt.get(aid, self.db)
                self.assertEqual((logged['A'], logged['B']), (result['A'], result['B']))
                self.assertEqual(len(logged['scores']), 5)
                self.assertFalse((pack / 'title_tournament.json').exists())   # log lives in the private DB only

    def test_unsafe_candidates_are_out(self):
        pack = self.packs()[71]
        terms = tt.bank_terms(pack, 'sheets')
        for title in ('Best Families Budget Spreadsheet', 'Families Excel Budget Spreadsheet',
                      'Families Budget Spreadsheet That Treats Anxiety', 'Budget Thing'):
            self.assertEqual(tt.score(title, pack, 'sheets', 'Families', terms)[0], 0, title)
        self.assertGreater(tt.score('Budget Spreadsheet for Families', pack, 'sheets', 'Families', terms)[0], 0)

    def test_ai_ideas_join_but_are_scored_by_the_rules(self):
        pack = self.packs()[73]
        llm = lambda prompt, size=None: ("1. Borrowers Debt Snowball Tracker Spreadsheet\n"
                                         "2. The Ultimate Debt Destroyer\n3. Borrowers Debt Tracker Excel")
        result = tt.run(pack, 'debt_payoff', 73, db_path=self.db, llm=llm)
        titles = [r['title'] for r in result['scores']]
        self.assertIn('Borrowers Debt Snowball Tracker Spreadsheet', titles)
        out = {r['title']: r['points'] for r in result['scores']}
        self.assertEqual(out['The Ultimate Debt Destroyer'], 0)
        self.assertEqual(out['Borrowers Debt Tracker Excel'], 0)
        self.assertNotIn(result['A'], ('The Ultimate Debt Destroyer', 'Borrowers Debt Tracker Excel'))

    def test_listing_uses_title_a_and_day7_swap_uses_title_b(self):
        pack = self.packs()[71]
        (pack / listing_builder.PROFILE).write_text(json.dumps({'price_cents': int('5' + '00')}))
        listing = listing_builder.build(pack, self.db, self.products)
        logged = tt.get(71, self.db)
        self.assertEqual(listing.name, logged['A'])
        import selltest_listings
        copy = selltest_listings.make(pack, 'sheets', db_path=self.db)
        self.assertTrue(copy['A'].startswith(logged['A'] + ' - '), copy['A'])
        self.assertTrue(copy['B'].startswith(logged['B'] + ' - '), copy['B'])
        old = selltest_listings.make(pack, 'sheets')          # old callers do not see the logged titles
        self.assertNotEqual(old['B'], copy['B'])
        self.assertEqual(copy['description'], old['description'])
        # Y2: one logged title with a word the files do not back, A or B, and it is not used.
        import listing_truth
        real = listing_truth.wrong_words
        for bad in (logged['A'], logged['B']):
            with mock.patch.object(listing_truth, 'wrong_words', side_effect=lambda title, facts: ['x'] if title == bad else real(title, facts)):
                safe = selltest_listings.make(pack, 'sheets', db_path=self.db)
            self.assertFalse(safe['A'].startswith(bad + ' - '), bad)      # the pack's own name may come back, the wrong title never
            self.assertFalse(safe['B'].startswith(bad + ' - '), bad)

    def test_get_is_read_only(self):
        missing = Path(self.db).with_name('none.db')
        self.assertIsNone(tt.get(1, missing))
        self.assertFalse(missing.exists())
        with sqlite3.connect(self.db) as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE name='title_tournament'").fetchone())
        self.assertIsNone(tt.get(1, self.db))


if __name__ == '__main__':
    unittest.main()
