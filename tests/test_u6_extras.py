"""U6-J: the facts table and the New Year code that is taken off by itself."""
import datetime as dt
import unittest

import keep_or_stop
import newyear_offer
import shop_extras
import tg_extras
from tests.u6_store import DAY, NOW, Shop


class Extras(Shop):
    def setUp(self):
        super().setUp()
        for aid in range(1, 5):
            self.add(aid, f'Monthly Budget Sheet {aid}', tabs=3 + aid)
        for item in self.store.items.values():
            item['additional_details'] = []
        self.store.items['p1']['additional_details'] = [{'name': 'Made by', 'value': 'hand'}]

    def go(self, day=0):
        self.assertEqual(keep_or_stop.run(self.db, NOW + day * DAY, self.store, self.products), [])

    def details(self, aid):
        return {r['name']: r['value'] for r in self.store.items[f'p{aid}']['additional_details']}

    def test_off_at_first(self):
        self.go()
        self.assertEqual(self.store.writes, [])
        self.assertIn('OFF', self.words(tg_extras, '/extras'))
        self.assertIsNone(tg_extras.handle('/extras facts on', dict(self.ctx, chat_id='9')))

    def test_facts_three_a_day_owner_rows_stay_and_undo(self):
        self.words(tg_extras, '/extras facts on')
        self.go()
        self.assertEqual(len(self.store.writes), 3)
        self.assertEqual(self.details(1), {'Made by': 'hand', 'Format': 'Excel (.xlsx)', 'Tabs': '4'})
        self.assertIn('3 ki facts', shop_extras.evening_line(self.db))
        self.go(1)
        self.go(2)
        self.assertEqual(len(self.store.writes), 4)
        self.words(tg_extras, '/extras facts off')
        for day in (3, 4, 5):
            self.go(day)
        self.assertEqual([self.details(n) for n in range(1, 5)], [{'Made by': 'hand'}, {}, {}, {}])

    def test_field_not_shown_by_the_store_means_no_write(self):
        for item in self.store.items.values():
            del item['additional_details']
        self.words(tg_extras, '/extras facts on')
        self.go()
        self.assertEqual(self.store.writes, [])
        self.assertIn('chupinchaledu', self.words(tg_extras, '/extras'))

    def test_new_year_code_comes_off_by_itself_only_after_both_yes(self):
        self.words(tg_extras, '/extras auto on')
        self.go()
        self.assertEqual(self.store.writes, [])
        newyear_offer.say_yes(20, self.db, NOW)
        newyear_offer.run(self.db, NOW, self.store)
        self.go()
        self.go()
        self.assertEqual((self.store.codes[0]['auto_apply'], self.store.codes[0]['sale_label']), ('true', 'New Year'))
        self.assertEqual(len(self.store.writes), 2)
        self.words(tg_extras, '/extras auto off')
        self.go(1)
        self.assertEqual(self.store.codes[0]['auto_apply'], 'false')

    def test_the_owners_own_sale_is_never_replaced(self):
        newyear_offer.say_yes(20, self.db, NOW)
        newyear_offer.run(self.db, NOW, self.store)
        self.store.codes.append({'id': 'own', 'name': 'MINE', 'auto_apply': True})
        self.words(tg_extras, '/extras auto on')
        self.go()
        self.assertEqual(len(self.store.writes), 1)
        self.assertIn('inko sale', self.words(tg_extras, '/extras'))


if __name__ == '__main__':
    unittest.main()
