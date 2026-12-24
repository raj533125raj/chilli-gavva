"""T5-I/J/K/L: one New Year code, the next samples, real visits, honest answers."""
import copy
import datetime as dt
import json
import re
import unittest
from unittest.mock import patch

import gumroad_autolist as auto
import gumroad_offers
import newyear_offer
import robot_visits
import sample_plan
import sell_ready
import tg_growth
from gumroad_api import APIError
from marketing import community, pack_numbers, traffic_report
from tests.test_t5_buyer import CHAT, Base

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 23, 7, tzinfo=UTC)
JAN = dt.datetime(2027, 1, 5, 7, tzinfo=UTC)


class Codes:
    def __init__(self):
        self.codes, self.sent, self.lose, self.drop_dates = [], [], False, False

    def list_offer_codes(self, pid):
        return copy.deepcopy(self.codes)

    def _request(self, method, endpoint, data, retry=True):
        self.sent.append((method, endpoint, data, retry))
        if self.lose:
            raise APIError('API timeout leda network ledu')
        self.codes.append(dict(id='c1', name=data['name'], percent_off=data['amount_off'], universal=True, valid_at=data['valid_at'],
                               expires_at=None if self.drop_dates else data['expires_at']))
        return {'offer_code': self.codes[-1]}

    def delete_offer_code(self, pid, cid):
        self.codes = [c for c in self.codes if c['id'] != cid]


class Growth(Base):
    def say(self, text, now=NOW):
        reply = tg_growth.handle(text, {'chat_id': CHAT, 'db_path': self.db, 'now': now})['text']
        self.assertLessEqual(len(reply.splitlines()), 5, reply)
        self.assertEqual(reply.count('Next:'), 1, reply)
        return reply


class NewYear(Growth):
    def test_nothing_without_a_yes(self):
        store = Codes()
        self.say('/newyear')
        self.assertEqual(newyear_offer.run(self.db, NOW, store), '')
        self.assertEqual(store.sent, [])
        self.assertIn('10, 15, 20, 25', self.say('/newyear yes 90'))

    def test_one_shop_code_starts_and_ends_by_itself(self):
        store = Codes()
        self.say('/newyear yes 15')
        self.assertEqual(newyear_offer.run(self.db, NOW, store), 'ready')
        self.assertEqual(newyear_offer.run(self.db, NOW, store), '')
        self.assertEqual(len(store.sent), 1)
        data = store.sent[0][2]
        self.assertEqual((data['name'], data['universal'], data['amount_off'], store.sent[0][3]), ('NEWYEAR2027', 'true', 15, False))
        self.assertEqual((data['valid_at'][:10], data['expires_at'][:10]), ('2026-12-26', '2027-01-11'))
        for when, shown in ((NOW, False), (dt.datetime(2026, 12, 26, tzinfo=UTC), True), (JAN, True),
                            (dt.datetime(2027, 1, 10, 23, 59, tzinfo=UTC), True), (dt.datetime(2027, 1, 11, tzinfo=UTC), False),
                            (dt.datetime(2027, 12, 27, tzinfo=UTC), False)):
            text = gumroad_offers.mention(1, self.db, when)
            self.assertEqual('NEWYEAR2027' in text, shown, when)
            self.assertFalse(re.search(r'15|%|\bwas\b|last chance|hurry', text), text)
            self.assertFalse(sell_ready.check_money_text(text))
        self.assertIn('Okate code', self.say('/newyear yes 20'))
        self.assertIn('NEWYEAR2027', newyear_offer.evening_line(self.db, JAN))
        newyear_offer.mark_reported(self.db)
        self.assertEqual(newyear_offer.evening_line(self.db, JAN), '')
        self.say('/newyear stop', JAN)
        self.assertEqual(newyear_offer.run(self.db, JAN, store), 'off')
        self.assertEqual((store.codes, gumroad_offers.mention(1, self.db, JAN)), ([], ''))

    def test_lost_answer_is_never_sent_twice(self):
        store = Codes()
        store.lose = True
        self.say('/newyear yes 10')
        self.assertEqual(newyear_offer.run(self.db, NOW, store), 'sending')
        store.lose = False
        self.assertEqual(newyear_offer.run(self.db, NOW, store), 'unclear')
        self.assertEqual(len(store.sent), 1)
        self.assertEqual(newyear_offer.mention(self.db, JAN), '')

    def test_code_without_an_end_is_taken_back(self):
        store = Codes()
        store.drop_dates = True
        self.say('/newyear yes 10')
        self.assertEqual(newyear_offer.run(self.db, NOW, store), 'unclear')
        self.assertEqual(store.codes, [])

    def test_last_years_yes_does_not_start_again(self):
        self.say('/newyear yes 10')
        self.assertEqual(newyear_offer.run(self.db, dt.datetime(2027, 12, 26, tzinfo=UTC), Codes()), 'off')


class Samples(Growth):
    TITLES = ('Garden Notes', 'Debt Payoff Tracker', 'Monthly Budget Sheet', 'Resume Kit', 'Yearly Budget Sheet')

    def setUp(self):
        super().setUp()
        with auto.connect(self.db) as conn:
            for n, title in enumerate(self.TITLES, 1):
                conn.execute('UPDATE gumroad_attempts SET title=? WHERE aid=?', (title, n))

    def test_season_first_and_five_different_things(self):
        rows = [t for _a, t in sample_plan.missing(self.db, NOW)]
        self.assertEqual(set(rows), set(self.TITLES))
        self.assertEqual(rows[-1], 'Yearly Budget Sheet')                 # a second budget sheet waits
        self.assertLess(rows.index('Debt Payoff Tracker'), rows.index('Garden Notes'))
        self.assertEqual(sample_plan.next_parents(self.db, NOW), [])
        self.assertIn('0/5', self.say('/samples'))
        self.say('/samples on')
        self.assertEqual(len(sample_plan.next_parents(self.db, NOW)), 5)

    def test_weekly_line_counts_only_known_numbers(self):
        import gumroad_samples
        import gumroad_sales
        self.assertEqual(sample_plan.weekly_line(self.db, NOW), '')
        with auto.connect(self.db) as conn:
            gumroad_samples.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',5,1)")
            pack_numbers.schema(conn)
            for day, views in (('2026-12-18', 10), ('2026-12-23', 25)):
                conn.execute('INSERT INTO pack_numbers(aid,day,views,sales) VALUES(1,?,?,0)', (day, views))
        with auto.connect(self.db) as conn:
            gumroad_sales.schema(conn)
            conn.execute("INSERT INTO gumroad_sales VALUES('d1',5,'2026-12-22T00:00:00+00:00','2026-12-22',1,1,1)")
        self.assertEqual(sample_plan.weekly_line(self.db, NOW), 'Samples 7 rojulu: views ?, downloads 1; paid product views 15')
        sunday = dt.datetime(2026, 12, 27, 14, tzinfo=UTC)
        self.assertTrue(sample_plan.evening_line(self.db, sunday))
        sample_plan.mark_reported(self.db, sunday)
        self.assertEqual(sample_plan.evening_line(self.db, sunday), '')
        self.assertEqual(sample_plan.evening_line(self.db, NOW), '')


class Visits(Growth):
    def test_only_product_addresses_count(self):
        self.assertEqual(robot_visits.json_url('https://shop.gumroad.com/l/abc?utm_source=site'), 'https://shop.gumroad.com/l/abc.json')
        self.assertEqual(robot_visits.json_url('https://shop.gumroad.com/l/abc.json'), 'https://shop.gumroad.com/l/abc.json')
        for url in ('https://shop.gumroad.com/', 'http://shop.gumroad.com/l/a', 'https://gumroad.com.evil.test/l/a', '', None):
            self.assertEqual(robot_visits.json_url(url), '')

    def test_line_says_how_it_was_counted(self):
        with auto.connect(self.db) as conn:
            pack_numbers.schema(conn)
            for day, views in (('2026-12-18', 10), ('2026-12-23', 70)):
                conn.execute('INSERT INTO pack_numbers(aid,day,views,sales) VALUES(1,?,?,0)', (day, views))
        self.assertNotIn('real visits', traffic_report.sunday_line(self.db, NOW))      # nothing counted: nothing claimed
        for n in range(20):
            robot_visits.note(f'https://shop.gumroad.com/l/p{n}', 'store_check', self.db, NOW)
            robot_visits.note(f'https://shop.gumroad.com/l/p{n}.json', 'store_check', self.db, NOW)
        line = traffic_report.sunday_line(self.db, NOW)
        self.assertIn('store views 60, ~40-60 real visits (robot 20 sarlu chusindi)', line)
        self.assertEqual(robot_visits.counts('2026-12-23', '2026-12-23', self.db), {'page': 20, 'json': 20})


class Answers(Growth):
    ROWS = json.loads(community.ANSWERS.read_text(encoding='utf-8'))

    def test_every_answer_is_complete_different_and_clean(self):
        self.assertEqual(len(self.ROWS), 30)          # U5-J-1: 18 -> 30
        self.assertEqual(len({r['question'] for r in self.ROWS}), 30)
        firsts = set()
        for row in self.ROWS:
            text = row['answer']
            self.assertGreaterEqual(len(text.split()), 75, row['question'])
            self.assertIn('Example:', text)
            self.assertFalse(re.search(r'https?:|worked for me|\bI (made|use|did)\b|guarantee|\bbest\b', text, re.I), text)
            community._safe(text)
            firsts.add(text.splitlines()[0])
        self.assertEqual(len(firsts), 30)

    def test_three_a_week_never_the_same_question_twice(self):
        goods = [dict(id=1, title='Monthly Budget Sheet'), dict(id=2, title='Resume Kit'), dict(id=3, title='Weekly Planner')]
        seen = []
        for week in range(10):
            for slot in (1, 2, 3):
                row = community.make_community(slot, goods, self.db, NOW + dt.timedelta(days=7 * week))
                seen += [row['question']] if row else []
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(len(seen), 23)                      # money, resume, planner and general answers once, then silence
        again = community.make_community(1, goods, self.db, NOW)
        self.assertEqual(again['question'], seen[0])         # the same place and week stays the same draft


if __name__ == '__main__':
    unittest.main()
