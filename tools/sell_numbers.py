#!/usr/bin/env python3
"""Y6-E-1: random months of a shop, and every page must say the same numbers.

    python3 tools/sell_numbers.py --months 1000 --jobs 4 [--seed 1]

Sales come through the robot's own reader (gumroad_sales.watch) from a stand-in list: paid, free, test, gift, samples, bundle parts, products the
owner made by hand, refunds (also weeks later), disputes, sales at midnight. Views are the shop's running totals with gaps; our own reads are taken
away. The truth is worked out here from the list itself. Every difference is printed as a fault.
"""
import argparse
import collections
import datetime as dt
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
START = dt.datetime(2027, 3, 1, tzinfo=IST)
SAMPLE, OTHER = 5, 0
WAITS = ('by channel', 'price advice', 'Sunday visits')      # right after docs/Y6-HANDOFF-one-number.patch (marketing/ belongs to another chat)


class List:
    """The shop's list of sales."""
    def __init__(self):
        self.rows = []

    def list_sales(self, after=None, page_key=None):
        return {'sales': [dict(r) for r in self.rows if not after or r['created_at'][:10] >= after], 'next_page_key': None}


def month(seed, days=31):
    """Faults of one random month."""
    import gumroad_autolist as auto
    import gumroad_sales
    import tg_listed
    luck, faults = random.Random(seed), []
    with tempfile.TemporaryDirectory(prefix='sell-numbers-') as tmp:
        db, shop, truth = str(Path(tmp) / 'r.db'), List(), []
        for aid in range(1, 7):
            auto.guardrails.request_approval('public_draft', f'Calm Planner {aid}', 'x', db_path=db)
        with auto.connect(db) as conn:
            conn.execute("UPDATE approvals SET status='approved'")
            for aid in range(1, 7):
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2027-02-01','listed',?,?,'x',?)", (aid, f'p{aid}', f'https://s.gumroad.com/l/{aid}', f'Calm {aid}'))
            conn.execute('CREATE TABLE IF NOT EXISTS gumroad_samples (niche TEXT PRIMARY KEY, aid INTEGER UNIQUE NOT NULL, parent INTEGER NOT NULL)')
            conn.execute('INSERT INTO gumroad_samples VALUES(?,?,1)', ('x', SAMPLE))
        for aid in (1, 2, 3, 4, 6):
            tg_listed.set_listed(aid, f'https://s.gumroad.com/l/{aid}', db, START)
        total = {aid: luck.randrange(50) for aid in (1, 2, 3, 4, 6)}
        seen, own = collections.defaultdict(dict), {}
        busy = luck.choice((0, .3, 1, 2))
        typed = 0
        looks = sorted(set(luck.sample(range(1, days), 2)) | {days - 1})
        for day in range(days):
            now = START + dt.timedelta(days=day, hours=21)
            for _ in range(sum(luck.random() < busy / 3 for _x in range(3))):
                kind = luck.choices(('paid', 'free', 'test', 'sample', 'part', 'hand', 'gift'), (8, 2, 1, 2, 1, 1, 1))[0]
                when = START + dt.timedelta(days=day, minutes=luck.choice((1, 200, 700, 1200)))
                aid = SAMPLE if kind == 'sample' else luck.choice((1, 2, 3, 4, 6))
                row = dict(id=f's{len(truth)}', product_id='old' if kind == 'hand' else f'p{aid}', product_name='Calm', created_at=when.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                           price=0 if kind in ('free', 'sample') else int('13' + '37'), currency='usd', referrer=luck.choice(('direct', 'https://t.me/x', 'https://pinterest.com')),
                           email=f'b{luck.randrange(5)}@x.invalid', order_id=len(truth), gumroad_fee=100)
                row.update({'test': {'test': True}, 'part': {'is_bundle_product_purchase': True}, 'gift': {'is_gift_receiver_purchase': True}}.get(kind, {}))
                shop.rows.append(row)
                truth.append(dict(day=when.date().isoformat(), aid=OTHER if kind == 'hand' else aid, paid=kind in ('paid', 'hand'), back=99, row=row))
                if kind == 'paid' and luck.random() < .25:
                    truth[-1]['back'] = day + luck.randrange(0, 12)
                    truth[-1]['how'] = luck.choice(({'refunded': True}, {'disputed': True}, {'chargedback': True}))
                if kind == 'paid' and luck.random() < .1:
                    row['partially_refunded'] = True
            for t in truth:
                if t['back'] == day:
                    t['row'].update(t['how'])
            for aid in total:
                total[aid] += luck.randrange(8)
            stamp = (START + dt.timedelta(days=day)).date().isoformat()
            with auto.connect(db) as conn:
                from marketing import pack_numbers
                pack_numbers.schema(conn)
                for aid in total:
                    known = total[aid] if luck.random() < .8 else None
                    sold = sum(t['paid'] and t['day'] == stamp and t['aid'] == aid for t in truth)       # saved in the evening; money may go back later
                    conn.execute('INSERT INTO pack_numbers VALUES(?,?,?,?)', (aid, stamp, known, sold))
                    if known is not None:
                        seen[aid][day] = known
            own[day] = luck.randrange(4)
            import robot_visits
            for _ in range(own[day]):
                robot_visits.note('https://s.gumroad.com/l/1', 'x', db, now)
            if day in looks:
                gumroad_sales.watch(db, now, shop, lambda _t: True)
                if luck.random() < .4:                          # the owner types a sale the robot has as well
                    import sales_ledger
                    sales_ledger.record_sale(1, 'Gumroad', 1, db_path=db)
                    typed += 1
                faults += [f'month {seed} day {day}: {f}' for f in compare(db, now, day, truth, seen, own)]
        return faults


def compare(db, now, day, truth, seen, own):
    """Every page against the truth of this moment."""
    import aftersale_drafts
    import gumroad_samples
    import keep_or_stop
    import message_diet
    import money_card
    import money_count
    import money_loop
    import sales_ledger
    import sales_question
    import selltest
    import weekly_score
    from marketing import analytics, pack_numbers
    today = now.date()
    first = lambda n: (today - dt.timedelta(days=n - 1)).isoformat()
    good = [t for t in truth if t['paid'] and t['back'] > day]
    real = lambda n, aid=None: sum(t['day'] >= first(n) and (aid is None or t['aid'] == aid) for t in good)

    def visits(n, ours=True):
        known = [max(0, v[max(v)] - v[min(v)]) for r in seen.values() if len(v := {d: x for d, x in r.items() if d >= day - n}) > 1]
        return max(0, sum(known) - sum(c for d, c in own.items() if d > day - n and ours)) if known else None
    asked = {}
    for n in (1, 7, 30):
        asked[f'/money {n}'] = (money_card.sales(first(n), today.isoformat(), db)['count'], real(n))
        asked[f'/money visits {n}'] = (money_card.visitors(first(n), today.isoformat(), db)[0], visits(n))
    asked['one place'] = (money_count.sales(None, None, db), len(good))
    asked['how many sold?'] = (sales_question.real_sales(db), len(good))
    utc = now.astimezone(dt.timezone.utc)
    for period, n in (('today', 1), ('week', 7), ('month', 30)):
        asked[f'/sales {period}'] = (sum(r['count'] for r in sales_ledger.get_sales(period, utc, db)), real(n))
    asked['score line'] = (weekly_score.sales(first(7), today.isoformat(), db), real(7))
    asked['daily list'] = (money_loop.snapshot(db, None, now)['sales_today'], real(1))
    card = message_diet.card('evening', db, now)
    card = card if isinstance(card, str) else str(card)
    asked['evening card'] = (int(card.split('Sales ')[1].split()[0].strip(';,.')), real(1))
    asked['/aftersale'] = (int(aftersale_drafts.weekly_summary(db, now).split(':')[1].split(',')[0]), real(7))
    for aid in (1, 2):
        asked[f'/keep #{aid}'] = (keep_or_stop.sold(aid, first(90), today.isoformat(), db), real(90, aid))
        asked[f'sell test #{aid}'] = (sum(r['sales'] for r in selltest.stats(db) if r['id'] == aid), real(90, aid))
        asked[f'price advice #{aid}'] = (pack_numbers.totals(aid, db, now)['sales'], real(14, aid))
    ours = sum(t['aid'] != OTHER and t['day'] >= first(7) for t in good)
    asked['health page'] = (sum(v['paid_sales'] for v in gumroad_samples.metrics(db, (utc - dt.timedelta(days=7)).isoformat()).values()), ours)
    from marketing import traffic_report
    asked['Sunday visits'] = (traffic_report.store_views(db, now), visits(7, False))
    asked['by channel'] = (sum(v['sales'] for v in analytics.table(db, first(7), today.isoformat()).values()), real(7))
    return [f'{name} says {said}, truth {true}' for name, (said, true) in asked.items() if said != true]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--months', type=int, default=40)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--one', action='store_true')
    args = parser.parse_args(argv)
    os.environ.setdefault('CHILLI_TEST', '1')
    if args.jobs > 1:
        size = -(-args.months // args.jobs)
        jobs = [subprocess.Popen([sys.executable, __file__, '--one', '--months', str(size), '--seed', str(args.seed + n * size)], stdout=subprocess.PIPE, text=True) for n in range(args.jobs)]
        answers = [job.communicate()[0] for job in jobs]
        if any(job.returncode for job in jobs):
            print('a part stopped with an error')
            return 2
        faults = [f for text in answers for f in json.loads(text.strip().splitlines()[-1])]
    else:
        with mock.patch.dict(os.environ, {'CHILLI_TEST': '1'}):
            faults = [f for n in range(args.months) for f in month(args.seed + n)]
        if args.one:
            print(json.dumps(faults))
            return 0
    late = [f for f in faults if any(f': {name}' in f for name in WAITS)] if not args.all else []
    faults = [f for f in faults if f not in late]
    pages = collections.Counter(f.split(': ', 1)[1].split(' says ')[0].split(' #')[0] for f in faults)
    print(f"{args.months} months, {len({f.split(' day')[0] for f in faults})} with a difference; {len(faults)} differences: {dict(pages.most_common())}")
    if late:
        print(f'   {len(late)} more on pages that wait for docs/Y6-HANDOFF-one-number.patch (--all counts them)')
    for fault in faults[:12]:
        print('  ', fault)
    return 1 if faults else 0


if __name__ == '__main__':
    raise SystemExit(main())
