"""Two free samples never carry one name in the shop."""
import gumroad_autolist as auto
import gumroad_samples as samples
import listing_truth
from tests.test_cxhc_samples import FreeSamples as _Shop

COUPLES = 'Family Monthly Budget Spreadsheet Template for Couples'
PARENTS = 'Family Monthly Budget Spreadsheet Template for Single Parents'


class SampleNames(_Shop):
    def _taken(self, aid, title, state='listed'):
        with auto.connect(self.db) as conn:
            conn.execute('INSERT OR REPLACE INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                         (aid, 1, '2026-01-01', state, 'p%d' % aid, None, 'sheets', title))

    def test_a_free_name_stays_and_its_own_name_is_not_a_double(self):
        import free_sample
        name = free_sample.sample_title(COUPLES)
        self.assertEqual(samples.own_title(name, COUPLES, 900, self.db), name)
        self._taken(900, name)
        self.assertEqual(samples.own_title(name, COUPLES, 900, self.db), name)
        self._taken(901, name, 'disabled')
        self.assertEqual(samples.own_title(name, COUPLES, 900, self.db), name)

    def test_two_long_names_cut_to_one_get_two_names(self):
        import free_sample
        first, second = free_sample.sample_title(COUPLES), free_sample.sample_title(PARENTS)
        self.assertEqual(first, second)
        self._taken(900, first)
        other = samples.own_title(second, PARENTS, 902, self.db)
        self.assertNotEqual(other, first)
        self.assertIn('Single Parents', other)
        self.assertTrue(other.startswith('Free sample: ') and other.endswith(' - Preview PDF'))
        self.assertLessEqual(len(other), listing_truth.TITLE_MAX)

    def test_the_same_paid_name_twice_holds_the_second_sample(self):
        found = samples.choices(self.db, self.products, self.ctx['now'])
        self.assertEqual(len(found), 1)
        self._taken(999, found[0].name)
        self.assertEqual(samples.choices(self.db, self.products, self.ctx['now']), [])


for _name in [n for n in dir(_Shop) if n.startswith('test_')]:
    setattr(SampleNames, _name, None)   # the shop's own questions are asked in its own file
del _Shop
