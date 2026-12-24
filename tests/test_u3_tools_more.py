"""U3-I: the eight new tools give the same numbers as the same sum in Python."""
import calendar
import datetime as dt
import math
import unittest

import free_tools
import free_tools_more
import pin_words
from tests.test_t4_c_tools import NODE, js

SLUGS = [t['slug'] for t in free_tools_more.more(free_tools.F, free_tools.ROWS, '')]


@unittest.skipUnless(NODE, 'Node is needed to run the page scripts')
class Sums(unittest.TestCase):
    def test_eight_tools_with_pins(self):
        self.assertEqual(len(SLUGS), 8)
        for slug in SLUGS:
            self.assertIn(slug, pin_words.TOOL)

    def test_savings_steps_always_reach_the_goal(self):
        cases = [dict(goal=g, steps=n, every=e, order=o) for g, n, e in ((1000, 26, '2'), (1378, 52, '1'), (0.07, 9, '4'), (99.99, 7, '1'), (5, 1, '1')) for o in ('up', 'down', 'same')]
        for case, got in zip(cases, js('savings-challenge-maker', cases)):
            amounts = [round(r['amount'] * 100) for r in got['rows']]
            self.assertEqual((len(amounts), sum(amounts)), (case['steps'], round(case['goal'] * 100)), case)
            self.assertAlmostEqual(got['rows'][-1]['total'], case['goal'], places=2)
            if case['order'] == 'same':
                self.assertLessEqual(max(amounts) - min(amounts), 1)
            else:
                self.assertEqual(amounts, sorted(amounts, reverse=case['order'] == 'down'))
        self.assertEqual([r['amount'] for r in js('savings-challenge-maker', [cases[3]])[0]['rows']], list(range(1, 53)))      # 52 weeks: 1, 2, 3 ...

    def test_bills_go_to_the_payday_before(self):
        bills = [dict(name='Rent', day=3, amount=900), dict(name='Phone', day=8, amount=30), dict(name='Power', day=18, amount=80), dict(name='Late', day=31, amount=5), dict(name='', day=4, amount=9)]
        got = js('bill-calendar-maker', [dict(bills=bills, month='2', first='0', pay1=5, pay2=20, early=2), dict(bills=bills, month='1', first='1', pay1=1, pay2=0, early=0)])
        self.assertEqual(got[0]['paydays'], [5, 20])
        self.assertEqual(got[0]['sums'], [110, 905])      # Rent is written on day 1: paid from the payday of the 20th before
        self.assertEqual([(x['name'], x['due'], x['write']) for x in got[0]['list']], [('Rent', 3, 1), ('Phone', 8, 6), ('Power', 18, 16), ('Late', 28, 26)])
        self.assertEqual((got[1]['paydays'], got[1]['sums']), ([1], [1015]))

    def test_month_pages_are_the_real_2027(self):
        for first in (0, 1):
            real = calendar.Calendar(firstweekday=6 if first == 0 else 0)
            got = js('no-spend-month-tracker', [dict(month=str(m), first=str(first), yes='a, b', no='', plan='') for m in range(1, 13)])
            for m, page in enumerate(got, 1):
                self.assertEqual([[int(x or 0) for x in w] for w in page['weeks']], real.monthdayscalendar(2027, m))
        self.assertEqual(got[0]['yes'], ['a', 'b'])

    def test_shopping_list(self):
        got = js('meal-plan-maker', [dict(meals=[dict(day='Mon', dinner='Soup', buy='Carrots, potatoes, Milk'), dict(day='Tue', dinner='Rice', buy='carrots , rice, ice cream, tin foil')], extra='glue, coffee')])[0]
        groups = dict(got['groups'])
        self.assertEqual(groups['Fruit and vegetables'], ['Carrots x2', 'potatoes'])
        self.assertEqual(groups['Other'], ['glue'])
        self.assertEqual(sum(len(v) for v in groups.values()), got['items'])

    def test_chores_are_fair(self):
        jobs = [dict(name=n, day='') for n in 'ABCDE']
        for people in (['X'], ['X', 'Y'], ['X', 'Y', 'Z'], list('PQRST')):
            got = js('chore-chart-maker', [dict(jobs=jobs, people=', '.join(people), weeks=len(people))])[0]
            for row in got['rows']:
                self.assertEqual(sorted(row[2:]), sorted(people))      # everybody does each job once
            self.assertEqual(sum(n for _p, n in got['count']), 5 * len(people))
        got = js('chore-chart-maker', [dict(jobs=jobs, people='Ana, Ben, Ana, Mia', weeks=4), dict(jobs=jobs, people='', weeks=2)])
        self.assertEqual(dict(got[0]['count']), {'Ana': 10, 'Ben': 5, 'Mia': 5})
        self.assertEqual(got[1]['rows'], [])

    def test_invoice_numbers(self):
        got = js('invoice-number-helper', [dict(prefix='2027-', next=8, digits=3, count=4, date='2027-02-20', gap=7, days=30), dict(prefix='A', next=99, digits=2, count=2, date='x', gap=0, days=0)])
        self.assertEqual([r['number'] for r in got[0]['rows']], ['2027-008', '2027-009', '2027-010', '2027-011'])
        for n, r in enumerate(got[0]['rows']):
            sent = dt.date(2027, 2, 20) + dt.timedelta(7 * n)
            self.assertEqual((r['sent'], r['due']), (sent.isoformat(), (sent + dt.timedelta(30)).isoformat()))
        self.assertFalse(got[1]['ok'])

    def test_exam_plan(self):
        case = dict(start='2027-01-04', exam='2027-01-29', topics='A, B, C, D, E', blocks=2, practice=3, days=['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Saturday'])
        got = js('exam-countdown-plan', [case, dict(case, topics=', '.join(map(str, range(50))), blocks=1), dict(case, exam='2027-01-04'), dict(case, days=[])])
        days = [dt.date(2027, 1, 4) + dt.timedelta(n) for n in range(25)]
        want = [d.isoformat() for d in days if d.weekday() in (0, 1, 2, 3, 5)]
        self.assertEqual([r['day'] for r in got[0]['rows']], want)
        self.assertTrue(all(r['work'] == ['Old papers with a clock'] for r in got[0]['rows'][-3:]))
        work = [w for r in got[0]['rows'][:-3] for w in r['work']]
        self.assertEqual(work[:6], ['Learn: A', 'Learn: B', 'Learn: C', 'Learn: D', 'Learn: E', 'Questions: A'])
        self.assertGreaterEqual(min(sum(w.endswith(': ' + t) for w in work) for t in 'ABCDE'), math.floor(got[0]['rounds']))
        self.assertEqual(got[1]['left'], 40 - (len(want) - 3))      # 40 topics at most
        self.assertEqual([got[2]['ok'], got[3]['ok']], [False, False])

    def test_week_schedule(self):
        def item(name, days, a, b):
            return {'name': name, 'days': days, 'from': a, 'to': b}
        got = js('weekly-schedule-maker', [dict(items=[item('Work', 'Mon-Fri', '9:00', '17:00'), item('Gym', 'tue, Thursday', '4.30 pm', '6 PM'), item('Bad', 'Mon', '10', '9')]),
                                           dict(items=[item('Night', 'Sat to Mon', '22:00', '24:00'), item('Early', 'every day', '12 am', '1:00 am')]), dict(items=[])])
        self.assertEqual((got[0]['hours'], got[0]['clash'], got[0]['bad']), (43, 2, ['Bad']))
        self.assertEqual(next(r for r in got[0]['rows'] if r['hour'] == 16)['cells'], [['Work'], ['Work', 'Gym'], ['Work'], ['Work', 'Gym'], ['Work'], [], []])
        self.assertEqual((got[1]['hours'], got[1]['clash'], len(got[1]['rows'])), (13, 0, 24))
        self.assertEqual([bool(c) for c in got[1]['rows'][-1]['cells']], [True, False, False, False, False, True, True])
        self.assertEqual(got[2]['rows'], [])


if __name__ == '__main__':
    unittest.main()
