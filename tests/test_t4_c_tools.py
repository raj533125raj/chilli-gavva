"""T4-C: every calculation of the free tools is checked against the same sum written in Python; the pages work with a
keyboard and a screen reader, load nothing and print."""
import calendar
import datetime as dt
import json
import math
from pathlib import Path
import random
import re
import shutil
import subprocess
import unittest

import free_tools
from tests.test_t4_a_extras import BASE, Site

TOOL = {t['slug']: t for t in free_tools.TOOLS}
NODE = shutil.which('node')


def js(slug, cases):
    """calc(v) of the real page script for a list of inputs."""
    code = TOOL[slug]['js'] + ';console.log(JSON.stringify(' + json.dumps(cases) + '.map(calc)));'
    done = subprocess.run([NODE, '-e', code], capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise AssertionError(done.stderr[-800:])
    return json.loads(done.stdout)


def cents(x):
    return math.floor(x * 100 + 0.5) / 100


def payoff(debts, extra, method):
    rows = [dict(i=i, name=d['name'], bal=cents(d['bal']), rate=d['rate'], min=d['min'], done=0) for i, d in enumerate(debts) if d['bal'] > 0]
    pay = extra + sum(r['min'] for r in rows)
    rows.sort(key=lambda r: (-r['rate'], r['bal'], r['i']) if method == 'rate' else (r['bal'], -r['rate'], r['i']))
    month = 0
    interest = 0.0
    while any(r['bal'] > 0 for r in rows) and month < 600:
        month += 1
        left = pay
        for r in rows:
            if r['bal'] > 0:
                add = cents(r['bal'] * r['rate'] / 1200)
                interest = cents(interest + add)
                r['bal'] = cents(r['bal'] + add)
        for first in (True, False):
            for r in rows:
                if r['bal'] > 0:
                    part = min(r['min'], r['bal'], left) if first else min(r['bal'], left)
                    r['bal'], left = cents(r['bal'] - part), cents(left - part)
        for r in rows:
            if r['bal'] <= 0 and not r['done']:
                r['done'] = month
    ok = all(r['bal'] <= 0 for r in rows)
    return ok, month if ok else 0, interest if ok else 0, [(r['name'], r['done']) for r in rows]


@unittest.skipUnless(NODE, 'Node is needed to run the page scripts')
class Sums(unittest.TestCase):
    def test_debt_payoff(self):
        rng = random.Random(4)
        cases = [dict(debts=[dict(name=f'D{i}', bal=rng.randrange(0, 9000), rate=rng.choice([0, 3.5, 7, 19.99, 28]), min=rng.randrange(20, 200))
                             for i in range(rng.randrange(1, 5))], extra=rng.randrange(0, 300), method=rng.choice(['rate', 'small'])) for _ in range(60)]
        cases.append(dict(debts=[dict(name='Never', bal=10000, rate=30, min=10)], extra=0, method='small'))
        for case, got in zip(cases, js('debt-payoff-calculator', cases)):
            for key, method in (('chosen', case['method']), ('other', 'small' if case['method'] == 'rate' else 'rate')):
                ok, months, interest, order = payoff(case['debts'], case['extra'], method)
                self.assertEqual((got[key]['ok'], got[key]['months']), (ok, months))
                self.assertAlmostEqual(got[key]['interest'], interest, places=2)
                self.assertEqual([(o['name'], o['done']) for o in got[key]['order']], order)
        self.assertFalse(got['chosen']['ok'])

    def test_sinking_fund(self):
        case = dict(funds=[dict(name='Car', need=600, have=100, months=5), dict(name='Gifts', need=300, have=0, months=11),
                           dict(name='', need=100, have=150, months=3), dict(name='x', need=0, have=0, months=0), dict(name='Now', need=90, have=0, months=0)])
        got = js('sinking-fund-calculator', [case])[0]
        want = [math.ceil(round(max(0, n - h) / max(1, m) * 100, 6)) / 100 for n, h, m in ((600, 100, 5), (300, 0, 11), (100, 150, 3), (90, 0, 0))]
        self.assertEqual([r['per'] for r in got['rows']], want)
        self.assertAlmostEqual(got['total'], sum(want), places=2)

    def test_rent_split_always_adds_up(self):
        rng = random.Random(7)
        cases = [dict(bills=[dict(name='Rent', amount=rng.randrange(1, 300000) / 100)], method=rng.choice(['equal', 'income']),
                      people=[dict(name=f'P{i}', income=rng.randrange(0, 5000)) for i in range(rng.randrange(1, 5))]) for _ in range(80)]
        for case, got in zip(cases, js('rent-and-bills-split', cases)):
            total, people = case['bills'][0]['amount'], case['people']
            self.assertAlmostEqual(sum(r['part'] for r in got['rows']), total, places=2)
            income = sum(p['income'] for p in people)
            for row, person in zip(got['rows'], people):
                fair = total * person['income'] / income if case['method'] == 'income' and income else total / len(people)
                self.assertAlmostEqual(row['part'], fair, delta=0.03)

    def test_savings_date(self):
        cases = [dict(goal=2400, have=300, add=150, start='2027-01'), dict(goal=100, have=100, add=5, start='2027-01'),
                 dict(goal=100, have=0, add=0, start='2027-01'), dict(goal=1000, have=0, add=333.33, start='2027-11'), dict(goal=0.3, have=0, add=0.1, start='2027-12')]
        for case, got in zip(cases, js('savings-goal-date', cases)):
            left = max(0, case['goal'] - case['have'])
            if not left:
                self.assertEqual(got['plan'], {'months': 0})
            elif not case['add']:
                self.assertEqual(got['plan'], {'months': -1})
            else:
                n = math.ceil(round(left * 100) / round(case['add'] * 100))
                year, month = map(int, case['start'].split('-'))
                index = year * 12 + month - 1 + n - 1
                self.assertEqual(got['plan'], {'months': n, 'year': index // 12, 'month': index % 12 + 1})

    def test_invoice_due_date(self):
        cases = [dict(date=(dt.date(2026, 12, 1) + dt.timedelta(days=17 * n)).isoformat(), days=days, weekend=w)
                 for n in range(40) for days in (0, 14, 30, 45) for w in (True, False)]
        for case, got in zip(cases, js('invoice-due-date', cases)):
            due = dt.date.fromisoformat(case['date']) + dt.timedelta(days=case['days'])
            if case['weekend'] and due.weekday() >= 5:
                due += dt.timedelta(days=7 - due.weekday())
            self.assertEqual(got, {'ok': True, 'due': due.isoformat(), 'before': (due - dt.timedelta(days=3)).isoformat(),
                                   'after': (due + dt.timedelta(days=7)).isoformat()})
        self.assertEqual(js('invoice-due-date', [dict(date='', days=3, weekend=True)]), [{'ok': False}])

    def test_small_sums(self):
        for (amount, rate, days) in ((1200, 12, 15), (1000, 10, 365), (500, 0, 30)):
            got = js('invoice-late-fee', [dict(amount=amount, rate=rate, days=days)])[0]
            self.assertAlmostEqual(got['fee'], amount * rate / 100 * days / 365, delta=0.006)
            self.assertAlmostEqual(got['total'], amount + got['fee'], places=2)
        for income, costs, hours, off, buffer in ((3000, 500, 25, 4, 20), (5000, 0, 40, 2, 10), (2000, 200, 20, 0, 0), (1, 1, 0, 60, 100)):
            got = js('freelance-hourly-rate', [dict(income=income, expenses=costs, hours=hours, weeksOff=off, buffer=buffer)])[0]
            weeks = max(1, 52 - min(52, off))
            self.assertAlmostEqual(got['rate'], (income + costs) * 12 / (1 - min(95, buffer) / 100) / (max(1, hours) * weeks), places=6)
        for income, needs, wants in ((2500, 50, 30), (999.99, 60, 25), (0, 50, 30), (100, 90, 40)):
            got = js('budget-50-30-20', [dict(income=income, needs=needs, wants=wants)])[0]
            self.assertAlmostEqual(got['needs'] + got['wants'] + got['savings'], income, places=2)
            self.assertAlmostEqual(got['needs'], income * needs / 100, delta=0.006)
            self.assertEqual(sum(got['pct']), 100)
        for total, done, days, week, want in ((40, 10, 20, 5, 2.1), (10, 0, 10, 7, 1.0), (30, 30, 5, 5, 0.0)):
            self.assertAlmostEqual(js('study-hours-planner', [dict(total=total, done=done, days=days, daysPerWeek=week)])[0]['perDay'], want, places=1)

    def test_resume_words(self):
        got = js('resume-keyword-match', [dict(job='Plans schedules. Scheduling, vendors and Excel reports, node.js.', resume='I planned a schedule and wrote a report in Node.js'),
                                          dict(job='', resume='x')])
        self.assertEqual(got[0]['found'], ['schedules', 'plans', 'reports', 'node.js'])
        self.assertEqual(got[0]['missing'], ['vendors', 'excel'])
        self.assertEqual(got[1], {'total': 0, 'found': [], 'missing': []})

    def test_timetable_is_balanced(self):
        got = js('study-timetable-maker', [dict(subjects='Maths, History , Art', start=16, blocks=3, days=['Monday', 'Tuesday', 'Friday']),
                                           dict(subjects='A', start=23, blocks=5, days=['Monday']), dict(subjects='', start=8, blocks=2, days=[])])
        self.assertEqual({n for _s, n in got[0]['count']}, {3})
        self.assertEqual([r['hour'] for r in got[0]['rows']], [16, 17, 18])
        self.assertEqual(len(got[1]['rows']), 1)
        self.assertEqual(got[2]['count'], [])

    def test_calendar_is_the_real_2027(self):
        for first in (0, 1):
            got = js('calendar-2027-maker', [dict(month='0', first=str(first))])[0]['months']
            real = calendar.Calendar(firstweekday=6 if first == 0 else 0)
            self.assertEqual([m['weeks'] for m in got], [real.monthdayscalendar(2027, m) for m in range(1, 13)])

    def test_every_start_value_gives_a_result(self):
        from tools.make_site_assets import real_result
        for tool in free_tools.TOOLS:
            shown = real_result(tool)
            self.assertNotRegex(json.dumps(shown), r'NaN|undefined|Infinity|null', tool['slug'])
            self.assertTrue(shown['big'] or shown.get('tables'), tool['slug'])


class Pages(Site):
    def test_pages_are_plain_accessible_and_lead_to_one_product(self):
        self.build()
        for tool in free_tools.TOOLS:
            text = (self.site / 'tools' / tool['slug'] / 'index.html').read_text()
            self.assertNotRegex(text, r'<script[^>]+src=|<link[^>]+stylesheet|@import|fetch\(|XMLHttp|localStorage|document\.cookie')
            for field in re.findall(r'<(?:input|select|textarea)\b[^>]*>', text):   # a name for the screen reader
                start = text.index(field)
                self.assertTrue('aria-label=' in field or text.rfind('<label', 0, start) > text.rfind('</label>', 0, start), field)
            self.assertIn('aria-live="polite"', text)
            self.assertIn('@media print', text)
            self.assertIn('<noscript>', text)
            self.assertNotRegex(re.sub(r'<script.*?</script>', '', text, flags=re.S), r'[$€£₹]')
            links = set(re.findall(r'href="(https://example\.gumroad\.com/l/[^"]+)"', text[text.index('one-pack'):text.index('about-tool"><h2>')]))
            self.assertEqual(len(links), 1, tool['slug'])
            self.assertIn('utm_medium=tool&amp;utm_campaign=' + tool['slug'], links.pop())
            words = len(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>|<form.*?</form>', ' ', text, flags=re.S)).split())
            self.assertGreater(words, 200, tool['slug'])

    def test_right_product(self):
        self.build()
        for slug, number in (('debt-payoff-calculator', 2), ('invoice-due-date', 3), ('resume-keyword-match', 4), ('study-hours-planner', 5),
                             ('calendar-2027-maker', 6), ('budget-50-30-20', 1)):
            self.assertIn(f'href="{BASE}/listed-{number}/"', (self.site / 'tools' / slug / 'index.html').read_text(), slug)


if __name__ == '__main__':
    unittest.main()
