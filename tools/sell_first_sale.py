#!/usr/bin/env python3
"""The first sale, forty times (Y6-A, gate G1): from the click of a buyer to every number the owner sees.

  python tools/sell_first_sale.py [--cases 1-40] [--table docs/Y6-FIRST-SALE.md] [--json]

The robot's own code runs: shop client, sale watcher, message rules, cards, drafts, sell test. Only two things are stand-ins: a shop that answers
like Gumroad's public code (field names read on 29 December 2026 in antiwork/gumroad: sales_controller.rb and purchase.rb, as_json) and a phone.
After every robot run the shop's own list of sales is the truth, and every place that shows a number must say the same.
Nothing leaves this computer; no real key, buyer or amount is used.
"""
import argparse
from contextlib import ExitStack
import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from unittest import mock
from urllib import error
from urllib.parse import parse_qs, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
START = dt.datetime(2026, 12, 7, tzinfo=IST)                     # a Monday
PRICE = int('13' + '37')
RUNS = ((10, 0), (14, 0), (20, 30))                              # owner's clock; the evening card goes out in the last one
PACKS = {1: ('sheets', 'Monthly Budget Sheet', ('budget.xlsx', 'README.txt')), 2: ('resume', 'Resume Kit', ('resume-A4.pdf', 'resume-US-Letter.pdf', 'resume.docx')),
         3: ('bundle', 'Budget and Resume Bundle', ('budget.xlsx', 'resume.docx')), 4: ('free_sample', 'Free sample: Monthly Budget Sheet', ('sample.pdf',)),
         5: ('sheets', 'Debt Payoff Tracker', ('debt.xlsx',)), 6: ('sheets', 'Savings Challenge Sheet', ('savings.xlsx',))}
SAMPLE, BUNDLE = 4, 3


def at(day, hour=9, minute=0):
    return START + dt.timedelta(days=day, hours=hour, minutes=minute)


class Shop:
    """Answers /v2 like the shop's public code: newest first, small pages, refunds and disputes as flags on the same sale."""
    def __init__(self):
        self.now, self.rows, self.down, self.page, self.codes = at(0), [], (), 2, []
        self.views, self.calls = {}, 0

    def buy(self, aid, when, price=PRICE, seen=None, **more):
        row = dict(id=f'S{len(self.rows) + 1:03d}==', aid=aid, when=when, seen=seen or when, price=price, events=[], more=more)
        self.rows.append(row)
        return row

    def json(self, row):
        done = {name for name, when in row['events'] if when <= self.now}
        out = dict(id=row['id'], email='buyer@example.com', product_id=f"p{row['aid']}", product_name=PACKS.get(row['aid'], ('', 'Old Hand Made File'))[1],
                   created_at=row['when'].astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), price=row['price'], paid=row['price'] != 0,
                   currency='usd', quantity=1, order_id=int(re.sub(r'\D', '', row['id'])) + 7000, referrer='direct', refunded='refund' in done,
                   partially_refunded='part' in done, disputed='dispute' in done, dispute_won='won' in done,
                   chargedback='dispute' in done and 'won' not in done, is_bundle_purchase=False, is_bundle_product_purchase=False,
                   is_gift_sender_purchase=False, is_gift_receiver_purchase=False)
        out.update(row['more'])
        return {key: value for key, value in out.items() if value is not None and not key.startswith('_')}

    def real(self, row):
        """What a person would call a sale that stands: paid, not a part of a bundle that is listed again, money not returned."""
        shown = self.json(row)
        return bool(row['price'] > 0 and not row['more'].get('is_bundle_product_purchase') and not shown['refunded']
                    and not (shown['disputed'] and not shown['dispute_won']))

    def open(self, request, timeout=30):
        self.calls += 1
        parts = urlsplit(request.full_url)
        asked = {k: v[0] for k, v in parse_qs(parts.query).items()}
        if any(a <= self.now < b for a, b in self.down):
            raise error.HTTPError(request.full_url, 503, 'x', {}, io.BytesIO(b''))
        if request.get_method() != 'GET':
            raise AssertionError('this rehearsal never writes to the shop')
        path, answer = parts.path, {'success': True}
        if path == '/v2/sales':
            rows = sorted((r for r in self.rows if r['seen'] <= self.now and r['when'] <= self.now and not r['more'].get('_hidden')),
                          key=lambda r: (r['when'], r['id']), reverse=True)
            if asked.get('after'):
                rows = [r for r in rows if r['when'].astimezone(dt.timezone.utc).date().isoformat() >= asked['after']]
            first = int(asked.get('page_key') or 0)
            answer['sales'] = [self.json(r) for r in rows[first:first + self.page]]
            if first + self.page < len(rows):
                answer['next_page_key'] = str(first + self.page)
        elif path == '/v2/products':
            answer['products'] = [self.product(aid) for aid in PACKS]
        elif re.fullmatch(r'/v2/products/p\d+', path):
            answer['product'] = self.product(int(path.rsplit('p', 1)[1]))
        else:
            raise AssertionError('unexpected shop address ' + path)
        reply = io.BytesIO(json.dumps(answer).encode())
        reply.headers = {}
        return reply

    def product(self, aid):
        name = PACKS[aid][1]
        return dict(id=f'p{aid}', name=name, published=True, files=[{'name': name + '.zip', 'size': 10}], short_url=f'https://shop.gumroad.com/l/p{aid}',
                    **({'views_count': self.views[aid]} if aid in self.views else {}))


class World:
    """One robot with its own database, products and phone."""
    def __init__(self, folder):
        self.folder, self.db = Path(folder), str(Path(folder) / 'agent_data.db')
        self.products, self.shop, self.phone = Path(folder) / 'products', Shop(), []
        self.off, self.phone_state, self.asks_first, self.problems, self.cards = (), {}, False, [], {}
        self.expect, self.small = {}, False

    # -- set up ------------------------------------------------------------------------------------------
    def prepare(self):
        import gumroad_autolist as auto
        import gumroad_bundles
        import gumroad_samples
        import selltest
        for aid, (_kind, name, files) in PACKS.items():
            folder = self.products / 'upload' / f'{aid}-{re.sub("[^a-z]+", "-", name.lower())}'
            folder.mkdir(parents=True)
            with zipfile.ZipFile(folder / 'product.zip', 'w') as archive:
                for file in files:
                    archive.writestr(file, 'x')
        with auto.connect(self.db) as conn:
            gumroad_samples.schema(conn)
            conn.execute("INSERT INTO gumroad_samples VALUES('sheets',?,1)", (SAMPLE,))
            conn.execute('CREATE TABLE IF NOT EXISTS gumroad_bundles (buyer TEXT PRIMARY KEY, aid INTEGER UNIQUE NOT NULL, members TEXT, '
                         'parts_cents INTEGER, advice_cents INTEGER, url TEXT, ts TEXT)')
            conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members) VALUES('budget',?,'[1, 2]')", (BUNDLE,))
            for aid, (kind, name, _files) in PACKS.items():
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,'{}','approved')", (aid, START.isoformat(), '[Budget Sheets Agent] ' + name))
                conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-01','listed',?,?,?,?)", (aid, f'p{aid}', f'https://shop.gumroad.com/l/p{aid}', kind, name))
        assert gumroad_bundles.rows(self.db)
        auto.put('enabled', True, self.db)
        auto.put('probe', {'ok': True}, self.db)
        with selltest._connect(self.db) as conn:
            conn.execute("INSERT INTO sell_test VALUES(1,'2026-12-07')")
            for slot, aid in enumerate((1, 2, 5), 1):
                conn.execute("INSERT INTO sell_test_packs VALUES(?,?,?,?,'sheets',90)", (slot, aid, PACKS[aid][1], str(aid)))

    # -- one robot run -----------------------------------------------------------------------------------
    def post(self, _token, _chat, text):
        import telegram_diagnostics
        state = self.phone_state.get(self.shop.now.astimezone(IST).date(), 'ok')
        if state == 'down':
            telegram_diagnostics.record('sendMessage', kind='network')
            return False
        self.phone.append((self.shop.now, str(text)))
        if state == 'lost':
            telegram_diagnostics.record('sendMessage', kind='timeout')
            return False
        return True

    def run(self, now):
        import gumroad_api
        import gumroad_sales
        import message_diet
        import notify
        import selltest
        self.shop.now = now
        client = gumroad_api.Client('stand-in', opener=self.shop.open, sleep=lambda _s: None)
        utc = now.astimezone(dt.timezone.utc)
        send = lambda text: notify.send(text, self.db, utc)
        if self.asks_first:                                      # the owner opened /selltest before the shop step of this run
            selltest.refresh_auto_stats(self.db, utc, client)
        gumroad_sales.watch(self.db, utc, client, send)
        selltest.refresh_auto_stats(self.db, utc, client)
        if now.hour >= 20:
            message_diet.scheduled(send, self.db, utc)
            card = [text for when, text in self.phone if when == now and 'Sales ' in text and 'em ayyindi' in text]
            if card:
                self.check_card(now, card[-1])

    def play(self, days):
        for day in range(days):
            if day in self.off or self.small and not self.matters(day, days):
                continue
            for hour, minute in RUNS:
                self.run(at(day, hour, minute))
            self.day_is_over(day)

    def matters(self, day, days):
        """The small version leaves out the days on which nothing can change."""
        moments = [when for r in self.shop.rows for when in (r['when'], r['seen'], *(w for _n, w in r['events']))]
        near = {(m - START).days + more for m in moments for more in (0, 1)} | {(r['when'] - START).days + 8 for r in self.shop.rows}
        return day in near or day == days - 1 or any((day - (b - START).days) in (0, 1) for _a, b in self.shop.down)

    def day_is_over(self, day):
        """Every sale the shop showed before this day began has been told by now."""
        if self.phone_state.get(at(day).date()) == 'down' or any(a <= at(day, 23) and at(day) < b for a, b in self.shop.down):
            return
        old = [r for r in self.shop.rows if r['price'] > 0 and max(r['seen'], r['when']) < at(day, 0) and r['more'].get('_told', True)
               and not r['more'].get('_hidden') and not r['more'].get('is_bundle_product_purchase')]
        if self.named() < len(old):
            self.fault(f'{len(old) - self.named()} sales not told a day later')

    def named(self):
        return sum(int((re.match(r'Sale vachindi 🎉 (\d+) kotha sales', t) or [0, 1])[1]) for t in self.told())

    # -- what must be true ------------------------------------------------------------------------------
    def fault(self, words):
        if words not in self.problems:
            self.problems.append(words)

    def visible(self):
        return [r for r in self.shop.rows if r['when'] <= self.shop.now and r['seen'] <= self.shop.now and not r['more'].get('_hidden')]

    def check_card(self, now, text):
        day = now.date()
        want = sum(self.shop.real(r) and r['aid'] != SAMPLE for r in self.visible() if r['when'].astimezone(IST).date() == day)
        said = int(re.search(r'Sales (\d+)', text)[1])
        if said != want and not any(a <= now < b for a, b in self.shop.down):
            self.fault(f'evening card says {said} sales, the shop {want}')

    def drafts(self, kind):
        import aftersale_drafts
        import guardrails
        with guardrails.connect(self.db) as conn:
            rows = conn.execute("SELECT id,payload,status,ts FROM approvals WHERE kind=? ORDER BY id", (aftersale_drafts.KIND,)).fetchall()
        found = [dict(json.loads(payload), draft=n, status=status) for n, payload, status, _ts in rows]
        return [d for d in found if d.get('type') == kind]

    def moved(self):
        """Parts of the evening cards that did not fit and wait in /more."""
        import message_diet
        with message_diet._overflow_connect(self.db) as conn:
            return [t for (t,) in conn.execute("SELECT text FROM card_overflow WHERE kind='evening'")]

    def told(self):
        """Every phone message about a sale."""
        return [text for _when, text in self.phone if text.startswith('Sale vachindi')]

    def check(self):
        import discover_goal
        import gumroad_sales
        import keep_or_stop
        import money_card
        import sale_sources
        import sales_question
        import selltest
        import weekly_score
        now = self.shop.now.astimezone(dt.timezone.utc)
        today = self.shop.now.astimezone(IST).date()
        rows, more = self.visible(), self.expect
        stands = [r for r in rows if self.shop.real(r)]
        paid = [r for r in rows if r['price'] > 0 and not r['more'].get('is_bundle_product_purchase')]
        # counted once, on the right day, for the right product
        want = {}
        for r in stands:
            key = (r['aid'] if r['aid'] in PACKS else 0, r['when'].astimezone(IST).date().isoformat())
            want[key] = want.get(key, 0) + 1
        got = {(r['id'], r['day']): int(r['sales']) for r in gumroad_sales.counts(self.db) if r['sales']}
        if got != want:
            self.fault(f'counted {sum(got.values())} sales, the shop has {len(stands)}')
        span = [r for r in stands if (today - r['when'].astimezone(IST).date()).days < 30]
        month = ((today - dt.timedelta(days=29)).isoformat(), today.isoformat())
        numbers = {'/money 30 days': (money_card.sales(*month, self.db)['count'], len(span)),
                   'sales so far': (sales_question.real_sales(self.db), len(stands)),
                   'weekly score': (weekly_score.sales(*month, self.db), len(span)),
                   'sources': (sum(money_card.sources(*month, self.db).values()), len(span)),
                   'products with a sale': (discover_goal.numbers(self.db)[1], len({r['aid'] for r in stands} & set(PACKS) - {SAMPLE} - set(more.get('off', ()))))}
        tested = [r for r in stands if r['aid'] in (1, 2, 5)]
        numbers['sell test'] = (sum(r['sales'] for r in selltest.stats(self.db, now, refresh=False) if r['id'] in (1, 2, 5)), len(tested))
        for aid in PACKS:
            numbers[f'keep or stop #{aid}'] = (keep_or_stop.sold(aid, '2026-12-01', today.isoformat(), self.db), sum(r['aid'] == aid for r in stands))
        for name, (said, true) in numbers.items():
            if (said or 0) != true:
                self.fault(f'{name}: {said}, the shop {true}')
        # told once, in simple words
        told, known = self.told(), [r for r in paid if r['more'].get('_told', True)]
        named = self.named()
        if named != len(known) + more.get('again', 0):
            self.fault(f'{len(known)} sales, told {named} times')
        for text in told:
            lines = text.split('\n')
            if len(lines) > 5 or not lines[-1].startswith('Next: ') or text.count('Next:') != 1:
                self.fault('a sale message is too long or has no single next step')
        first = [t for t in told if 'Modati real sale' in t]
        if len(first) != (1 if known else 0) + more.get('first_again', 0):
            self.fault(f'the first sale was celebrated {len(first)} times')
        for r in known:
            if r['aid'] in PACKS and not any(PACKS[r['aid']][1] in t for t in told):
                self.fault(f"the message does not name #{r['aid']}")
        if first and more.get('like') and not all(f'#{n}' in first[0] for n in more['like']):
            self.fault('the first message names no fitting next products')
        # where the buyer came from
        sources = {}
        for r in span:
            name = r['more'].get('_source', 'direct')
            sources[name] = sources.get(name, 0) + 1
        if money_card.sources(*month, self.db) != sources:
            self.fault(f'sources {money_card.sources(*month, self.db)}, true {sources}')
        if sale_sources.counts(self.db, now, 60) != {k: sum(r['more'].get('_source', 'direct') == k for r in stands) for k in {r['more'].get('_source', 'direct') for r in stands}}:
            self.fault('the weekly source line is not the same')
        # the thank-you words and the review question
        ours = [r for r in paid if r['aid'] in PACKS and r['aid'] != SAMPLE]
        thanks, asks = self.drafts('thank_you'), self.drafts('review_request')
        for r in ours:
            mine, open_ = [d for d in thanks if d['sale_id'] == r['id']], self.shop.real(r)
            if len(mine) != 1 and (open_ or mine):
                self.fault(f'{len(mine)} thank-you drafts for one sale')
            elif mine and open_:
                body = mine[0]['body']
                files = ' '.join(PACKS[r['aid']][2])
                if f"Thank you for buying {PACKS[r['aid']][1]}!" not in body or ('A4 or US Letter' in body) != ('A4' in files) or ('Save a copy' in body) != bool(re.search('xlsx|docx', files)):
                    self.fault('the thank-you words do not fit the files')
            if mine and not open_ and mine[0]['status'] == 'pending':
                self.fault('the thank-you draft still waits after the money went back')
            age = (now - r['when']).total_seconds() / 86400
            review = [d for d in asks if d['sale_id'] == r['id'] and d['status'] == 'pending']
            if len(review) != int(open_ and age >= 7):
                self.fault(f"{len(review)} review questions {age:.0f} days after a sale that {'stands' if open_ else 'went back'}")
        # money that went back is said once
        said = re.findall(r'Dabbu venakki (?:vellindi|vachindi): ((?:#\d+(?:, )?)+)', ' '.join(t for _w, t in self.phone) + ' '.join(self.moved()))
        said = re.findall(r'#\d+', ' '.join(said))
        back = [r for r in known if not self.shop.real(r)] + 2 * [r for r in known if any(n == 'won' for n, _w in r['events'])]
        if more.get('back', len(back)) != len(said):
            self.fault(f'{len(back)} sales went back, told {len(said)}')
        asked = sum(int(n) for n in re.findall(r'Review (?:adagataniki )?matalu ready: (\d+)', ' '.join(t for _w, t in self.phone) + ' '.join(self.moved())))
        if not any(r['events'] for r in ours) and asked != len(asks):
            self.fault(f'{len(asks)} review questions, told {asked}')
        # nothing private in words that can leave this computer
        import export_status
        public = json.dumps(export_status.build_status(self.db)) + ' '.join(t for _w, t in self.phone) + ' '.join(d['body'] for d in thanks + asks)
        for secret in ('buyer@example.com', str(PRICE), '13.37', chr(36)):
            found = re.search(r'(?<![\w.])' + re.escape(secret) + r'(?!\w)', public) if secret[0].isdigit() else re.search(re.escape(secret), public)
            if found:                                                  # not the same digits inside a longer number or a hash
                self.fault('a private fact stands in a message or in the public file: ' + public[max(0, found.start() - 40):found.end() + 20])


# ---- the forty cases -------------------------------------------------------------------------------------
def opened(w):
    w.shop.views[1] = 12
    return 3


def left(w):
    w.shop.views[1] = 12
    w.shop.buy(1, at(1), _hidden=True)            # never paid: the shop's list does not show it
    return 3


def bought(w):
    w.shop.buy(1, at(1, 12))
    w.expect['like'] = (6, 5)
    return 10


def twice(w):
    w.shop.buy(1, at(1, 12))
    w.shop.buy(1, at(1, 12, 5))
    return 10


def two_products(w):
    w.shop.buy(1, at(1, 12), order_id=9001)
    w.shop.buy(2, at(1, 12), order_id=9001)
    return 10


def bundle(w):
    w.shop.buy(3, at(1, 12), is_bundle_purchase=True)
    for aid in (1, 2):
        w.shop.buy(aid, at(1, 12), price=0, is_bundle_product_purchase=True)
    return 10


def bundle_shares(w):
    w.shop.buy(3, at(1, 12), is_bundle_purchase=True)
    for aid in (1, 2):
        w.shop.buy(aid, at(1, 12), price=PRICE // 2, is_bundle_product_purchase=True, _told=False)
    return 10


def sample_then_sale(w):
    w.shop.buy(SAMPLE, at(1, 12), price=0)
    w.shop.buy(1, at(3, 12), url_params={'utm_source': 'sample'}, _source='sample')
    return 12


def code_used(w):
    w.shop.buy(1, at(1, 12), price=PRICE // 2, offer_code={'code': 'NEWYEAR27', 'name': 'NEWYEAR27', 'displayed_amount_off': '50%'})
    return 10


def code_whole(w):
    w.shop.buy(1, at(1, 12), price=0, offer_code={'code': 'REVIEW', 'name': 'REVIEW', 'displayed_amount_off': '100%'})
    return 3


def code_ended(w):
    import gumroad_autolist as auto
    import second_pack
    auto.put(second_pack.KEY, dict(name='THANKSABCDEF', percent=15, state='ready', start=at(-59).isoformat(), end=at(2).isoformat()), w.db)
    w.shop.buy(1, at(3, 12))
    if 'THANKSABCDEF' not in second_pack.receipt_line(w.db, at(0)) or second_pack.receipt_line(w.db, at(3)):
        w.fault('the thank-you code is shown on the wrong days')
    return 11


def other_currency(w):
    w.shop.buy(1, at(1, 12), price=int('99' + '900'), currency='inr')
    return 10


def tax_added(w):
    w.shop.buy(1, at(1, 12), formatted_total_price='with tax', gumroad_fee=100)
    return 10


def refund_same_day(w):
    w.shop.buy(1, at(1, 12))['events'].append(('refund', at(1, 17)))
    return 10


def refund_before_read(w):
    w.shop.buy(1, at(1, 11), _told=False)['events'].append(('refund', at(1, 12)))
    w.expect['back'] = 0
    return 10


def refund_20(w):
    w.shop.buy(1, at(1, 12))['events'].append(('refund', at(21, 12)))
    w.shop.buy(2, at(15, 12))
    return 24


def refund_70(w):
    w.shop.buy(1, at(1, 12))['events'].append(('refund', at(71, 12)))
    w.shop.buy(2, at(69, 12))
    w.off = tuple(range(12, 66))
    return 80


def part_refund(w):
    w.shop.buy(1, at(1, 12))['events'].append(('part', at(4, 12)))
    return 10


def dispute_won(w):
    w.shop.buy(1, at(1, 12))['events'] += [('dispute', at(4, 12)), ('won', at(12, 12))]
    return 22


def dispute_lost(w):
    w.shop.buy(1, at(1, 12))['events'].append(('dispute', at(4, 12)))
    return 12


def gift(w):
    w.shop.buy(1, at(1, 12), is_gift_sender_purchase=True, giftee_email='friend@example.com')
    w.shop.buy(1, at(1, 12), price=0, is_gift_receiver_purchase=True, _hidden=True)
    return 10


def no_name(w):
    w.shop.buy(1, at(1, 12), email=None, referrer=None, _source='unknown')
    return 10


def robot_off(w):
    w.shop.buy(1, at(2, 12))
    w.off = (2,)
    return 11


def told_late(w):
    w.shop.buy(1, at(1, 12), seen=at(3, 12))
    w.shop.buy(2, at(2, 12))
    return 12


def numbers_late(w):
    w.shop.views[1] = 0
    w.shop.buy(1, at(1, 12))
    return 10


def at_night(w):
    w.shop.buy(1, at(1, 23, 30))
    extra_run(w, at(2, 2))
    return 11


def asked_first(w):
    w.asks_first = True
    w.shop.buy(1, at(1, 12))
    return 10


def phone_lost(w):
    w.phone_state[at(1).date()] = 'lost'
    w.shop.buy(1, at(1, 12))
    w.expect['again'] = 1
    return 10


def phone_down(w):
    w.phone_state[at(1).date()] = 'down'
    w.shop.buy(1, at(1, 12))
    return 10


def shop_down(w):
    w.shop.down = ((at(1, 9), at(2, 12)),)
    w.shop.buy(1, at(1, 12))
    return 11


def seven_in_a_day(w):
    for n in range(7):
        w.shop.buy((1, 2, 5)[n % 3], at(1, 10 + n, 30), email=f'b{n}@example.com')
    return 10


def six_at_once(w):
    for n in range(6):
        w.shop.buy(1, at(1, 12, n), email=f'b{n}@example.com')
    return 10


def school(w):
    w.shop.buy(1, at(1, 12), price=PRICE * 20, quantity=20)
    return 10


def hand_made(w):
    w.shop.buy(77, at(1, 12))
    return 10


def pins(w):
    w.shop.buy(1, at(1, 12), referrer='https://www.pinterest.com/pin/1/', _source='pins')
    return 10


def site(w):
    w.shop.buy(1, at(1, 12), referrer='https://example.com', url_params={'utm_source': 'site', 'utm_medium': 'guide', 'utm_campaign': 'budget'}, _source='site')
    return 10


def comes_back(w):
    w.shop.buy(1, at(1, 12), purchaser_id='77', order_id=8001)
    w.shop.buy(2, at(5, 12), purchaser_id='77', order_id=8002)
    w.expect['back_buyers'] = 1
    return 14


def midnight(w):
    w.shop.buy(1, at(1, 23, 59))
    w.shop.buy(1, at(2, 0, 1))
    return 11


def month_end(w):
    w.shop.buy(1, at(24, 23, 50))
    w.shop.buy(2, at(25, 0, 10))
    return 34


def taken_off(w):
    import gumroad_autolist as auto
    w.shop.buy(1, at(1, 12))
    with auto.connect(w.db) as conn:
        conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=1")
    w.expect['off'] = (1,)
    return 10


def refund_then_new(w):
    w.shop.buy(1, at(1, 12))['events'].append(('refund', at(2, 12)))
    w.shop.buy(2, at(3, 12))
    return 12


def sample_only(w):
    for n in range(3):
        w.shop.buy(SAMPLE, at(1, 12, n), price=0, email=f'b{n}@example.com')
    return 9


CASES = (
    ('opened the page, nothing more', opened), ('left at the checkout', left), ('bought', bought), ('bought twice', twice), ('two products in one order', two_products),
    ('a bundle, its parts listed without a price', bundle), ('a bundle, its parts listed with a share', bundle_shares), ('a free sample, two days later a sale', sample_then_sale),
    ('a code used', code_used), ('a code for the whole price', code_whole), ('a sale after the code ended', code_ended), ('another currency', other_currency),
    ('tax added by the shop', tax_added), ('refund on the same day', refund_same_day), ('refund before the robot saw the sale', refund_before_read), ('refund after 20 days', refund_20),
    ('refund after 70 days', refund_70), ('a part of the money back', part_refund), ('dispute, then won', dispute_won), ('dispute, lost', dispute_lost), ('a gift', gift),
    ('a buyer without a name or source', no_name), ('a sale while the robot is off for a day', robot_off), ('a sale the shop shows two days late', told_late),
    ("the shop's visitor number is later than the sale", numbers_late), ('a sale in the night', at_night), ('the owner looks at the sell test first', asked_first),
    ("the phone's answer got lost", phone_lost), ('no phone for a day', phone_down), ('the shop is down for a day', shop_down), ('seven sales in one day', seven_in_a_day),
    ('six sales of one product at once', six_at_once), ('a school buys 20 copies', school), ('a product the owner made by hand', hand_made), ('a buyer from a pin', pins),
    ('a buyer from the website', site), ('the same buyer comes back', comes_back), ('two sales around midnight', midnight), ('two sales around the end of the year', month_end),
    ('money back, then another sale', refund_then_new))
EXTRA = (('a sale of a product that was taken off', taken_off), ('three free samples, no sale', sample_only))


def told_as(days, *sales, **world):
    """One of the forty further cases (Y6, endless list): sales as (product, day, hour, minute, {more}), money that goes back as 'events'."""
    def play(w):
        for aid, day, hour, minute, more in sales:
            more = dict(more)
            events = more.pop('events', ())
            seen = more.pop('seen', None)
            w.shop.buy(aid, at(day, hour, minute), seen=at(*seen) if seen else None, **more)['events'].extend((name, at(*when)) for name, when in events)
        for key, value in world.items():
            if key == 'down':
                w.shop.down = tuple((at(*x), at(*y)) for x, y in value)
            elif key == 'phone':
                w.phone_state.update({at(day).date(): state for day, state in value.items()})
            elif key == 'night':
                extra_run(w, at(*value))
            elif key in ('off', 'asks_first'):
                setattr(w, key, value)
            else:
                w.expect[key] = value
        return days
    return play


def _many(count, aid=lambda n: 1, day=lambda n: 1, hour=lambda n: 12, minute=lambda n: n, **more):
    return tuple((aid(n), day(n), hour(n), minute(n), dict({k: v(n) if callable(v) else v for k, v in more.items()}, email=f'b{n}@example.com')) for n in range(count))


def _code(name, off, price):
    return dict(price=price, offer_code={'code': name, 'name': name, 'displayed_amount_off': off})


RUPEES = dict(price=int('99' + '900'), currency='inr')
BACK, WHOLE = (lambda *when: {'events': [('refund', when)]}), PRICE * 20
MORE = (
    ('the New Year code, last minute of the year', told_as(33, (1, 24, 23, 59, _code('NEWYEAR27', '20%', PRICE * 4 // 5)))),
    ('the New Year code, first minute of the year', told_as(34, (1, 25, 0, 0, _code('NEWYEAR27', '20%', PRICE * 4 // 5)))),
    ('a code from last year, typed again', told_as(34, (1, 26, 12, 0, _code('NEWYEAR26', '20%', PRICE)))),
    ('two buyers with the same code', told_as(10, *_many(2, offer_code={'code': 'NEWYEAR27', 'name': 'NEWYEAR27'}, price=PRICE * 4 // 5))),
    ('a code, then the money back', told_as(12, (1, 1, 12, 0, dict(_code('NEWYEAR27', '20%', PRICE * 4 // 5), **BACK(3, 12))))),
    ('a whole-price code, then a real sale', told_as(12, (1, 1, 12, 0, _code('REVIEW', '100%', 0)), (1, 3, 12, 0, {}))),
    ('a code without a name', told_as(10, (1, 1, 12, 0, dict(price=PRICE // 2, offer_code=None)))),
    ('a code on a bundle', told_as(10, (3, 1, 12, 0, dict(_code('THANKSABCDEF', '15%', PRICE), is_bundle_purchase=True)))),
    ('a buyer from India pays in rupees', told_as(10, (1, 1, 12, 0, RUPEES))),
    ('India and dollars on one day', told_as(10, (1, 1, 12, 0, RUPEES), (2, 1, 13, 0, {}))),
    ('India, then the money back', told_as(12, (1, 1, 12, 0, dict(RUPEES, **BACK(4, 12))))),
    ('three buyers from India', told_as(10, *_many(3, **RUPEES))),
    ('a buyer from India just after midnight', told_as(11, (1, 2, 0, 5, RUPEES))),
    ('a buyer from India just before midnight', told_as(11, (1, 1, 23, 55, RUPEES))),
    ('India with tax and a card fee', told_as(10, (1, 1, 12, 0, dict(RUPEES, formatted_total_price='with tax', gumroad_fee=100, gst=18)))),
    ('a currency without small coins', told_as(10, (1, 1, 12, 0, dict(price=1500, currency='jpy')))),
    ('a currency nobody knows', told_as(10, (1, 1, 12, 0, dict(currency='zzz')))),
    ('the shop forgets the currency', told_as(10, (1, 1, 12, 0, dict(currency=None)))),
    ('a school buys 20 and gives all back', told_as(12, (1, 1, 12, 0, dict(price=WHOLE, quantity=20, **BACK(4, 12))))),
    ('a school buys 20, a part of the money back', told_as(12, (1, 1, 12, 0, dict(price=WHOLE, quantity=20, events=[('part', (4, 12))])))),
    ('a school buys 20 of two products', told_as(10, (1, 1, 12, 0, dict(price=WHOLE, quantity=20)), (2, 1, 12, 1, dict(price=WHOLE, quantity=20)))),
    ('a school buys, a teacher buys one more', told_as(12, (1, 1, 12, 0, dict(price=WHOLE, quantity=20)), (1, 3, 12, 0, {}))),
    ('twenty teachers buy one each', told_as(10, *_many(20, hour=lambda n: 11))),
    ('a school buys a bundle', told_as(10, (3, 1, 12, 0, dict(price=WHOLE, quantity=20, is_bundle_purchase=True)))),
    ('a buyer pays more than asked', told_as(10, (1, 1, 12, 0, dict(price=PRICE * 3, tip_cents=PRICE * 2)))),
    ('the smallest price', told_as(10, (1, 1, 12, 0, dict(price=1)))),
    ('two refunds on one day', told_as(12, (1, 1, 12, 0, BACK(4, 12)), (2, 2, 12, 0, BACK(4, 13)))),
    ('all of three sales go back', told_as(14, *((aid, 1, 12, aid, BACK(3 + aid % 3, 12)) for aid in (1, 2, 5)))),
    ('money back while the robot is off', told_as(14, (1, 1, 12, 0, BACK(4, 12)), off=(4, 5))),
    ('money back while the shop is down', told_as(14, (1, 1, 12, 0, BACK(4, 12)), down=(((4, 9), (5, 9)),))),
    ('money back on the day of the review question', told_as(14, (1, 1, 12, 0, BACK(8, 9)))),
    ('sale and refund on both sides of midnight', told_as(12, (1, 1, 23, 50, dict(BACK(2, 0, 10), _told=False)), night=(2, 0, 15), back=0)),
    ('a dispute on the last day of the year', told_as(34, (1, 20, 12, 0, {'events': [('dispute', (24, 23, 0))]}))),
    ('a sale in a run in which the shop is slow by six hours', told_as(11, (1, 1, 12, 0, dict(seen=(1, 18, 0))))),
    ('three days without the robot, three sales', told_as(14, *_many(3, day=lambda n: 2 + n), off=(2, 3, 4))),
    ('no phone for three days, two sales', told_as(14, (1, 1, 12, 0, {}), (2, 2, 12, 0, {}), phone={1: 'down', 2: 'down', 3: 'down'})),
    ('the same product four days in a row', told_as(14, *_many(4, day=lambda n: 1 + n))),
    ('a sale every hour of a day', told_as(11, *_many(13, hour=lambda n: 8 + n, minute=lambda n: 30, aid=lambda n: (1, 2, 5, 6)[n % 4]))),
    ('a sample every day, a sale in between', told_as(14, *_many(5, aid=lambda n: SAMPLE, day=lambda n: 1 + n, price=0), (1, 4, 15, 0, {}))),
    ('a pin and the website on one day', told_as(10, (1, 1, 12, 0, dict(referrer='https://www.pinterest.com/pin/1/', _source='pins')),
                                                 (2, 1, 13, 0, dict(referrer='https://example.com', url_params={'utm_source': 'site'}, _source='site')))),
)


def extra_run(w, when):
    """One robot run in the night, before the runs of that day."""
    def with_night(days):
        for day in range(days):
            if at(day).date() == when.date():
                w.run(when)
            if day not in w.off:
                for hour, minute in RUNS:
                    w.run(at(day, hour, minute))
                w.day_is_over(day)
    w.play = with_night


def rehearse(number, cases=CASES, small=False):
    """(name, [faults]) of one case, played alone in a folder of its own."""
    name, setting = (globals()[cases] if isinstance(cases, str) else cases)[number - 1]
    import daily_receipts
    import guardrails
    import notify
    import product_builder
    with tempfile.TemporaryDirectory(prefix='first-sale-') as folder, ExitStack() as stack:
        w = World(folder)
        for target, key, value in ((guardrails, 'DB_PATH', w.db), (guardrails, 'KILL_FILE', str(w.folder / 'KILL')), (product_builder, 'PRODUCTS_DIR', str(w.products)),
                                   (notify, '_telegram_configured', lambda cfg=None: (True, 'stand-in', '1')), (notify, '_post', w.post)):
            stack.enter_context(mock.patch.object(target, key, value))
        claim = daily_receipts.message_claim
        stack.enter_context(mock.patch.object(daily_receipts, 'message_claim', lambda day, digest, kind, db, env=None: claim(day, digest, kind, db, env={})))
        stack.enter_context(mock.patch.dict(os.environ, {'GUMROAD_ACCESS_TOKEN': ''}))
        stack.enter_context(mock.patch('urllib.request.urlopen', side_effect=AssertionError('nothing leaves this computer')))
        w.prepare()
        w.small = small
        try:
            days = setting(w)
            w.play(days)
            w.check()
            if w.expect.get('back_buyers'):
                import money_card
                if money_card.second_sales('2026-12-01', '2026-12-31', w.db) != w.expect['back_buyers']:
                    w.fault('the buyer who came back is not counted')
        except Exception as exc:
            where = exc.__traceback__
            while where.tb_next:
                where = where.tb_next
            w.fault(f'stopped with {type(exc).__name__}: {str(exc)[:80]} ({Path(where.tb_frame.f_code.co_filename).name}:{where.tb_lineno})')
        if os.environ.get('SHOW_PHONE'):
            for when, text in w.phone:
                print(when.strftime('%d %b %H:%M'), '|', text.replace('\n', ' / '))
        return name, w.problems


def picture(target):
    """The week after the first sale as the owner sees it on the phone: every message about it, the rest of a card left out."""
    from tools import phone_pictures
    kept = []

    def week(w):
        w.shop.buy(1, at(1, 12), url_params={'utm_source': 'pins'}, _source='pins')
        w.check = lambda: kept.extend(w.phone)
        return 10
    rehearse(1, (('week', week),))
    talk, said = [], False
    for when, text in kept:
        lines = text.split('\n')
        about = [part for line in lines for part in line.split('; ') if re.search(r'Sales [1-9]|Discover: [1-9]|Review adag', part)]
        if text.startswith('Sale') or about:
            words = text if text.startswith('Sale') else lines[0] + '\n' + '\n'.join(about)
            talk.append(('robot', f"{when.strftime('%A %H:%M')} (day {(when - at(1, 0)).days + 1})\n{words}"))
    target = Path(target)
    with mock.patch.object(phone_pictures, 'OUT', target.parent):
        return phone_pictures.screen(target.name, 'The week after the first sale (rehearsal)', talk)


def numbers(text, top):
    first, _, last = text.partition('-')
    return range(max(1, int(first)), min(top, int(last or first)) + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--cases', default=f'1-{len(CASES)}')
    parser.add_argument('--more', action='store_true', help='the extra cases')
    parser.add_argument('--forty', action='store_true', help='the forty further cases: codes, India, schools, money back, bad days')
    parser.add_argument('--table')
    parser.add_argument('--picture', help='draw the week after the first sale to this file')
    parser.add_argument('--small', action='store_true', help='only the days on which something can change (the weekly check of the robot)')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--seconds', type=float, help='start no new case after this time (one at a time)')
    parser.add_argument('--order', help='case numbers in the order to play them, like 7,8,1')
    parser.add_argument('--jobs', type=int, default=4, help='cases played at the same time')
    args = parser.parse_args(argv)
    cases = 'MORE' if args.forty else 'EXTRA' if args.more else 'CASES'
    if args.picture:
        print(picture(args.picture))
        return 0
    todo = [int(n) for n in args.order.split(',')] if args.order else list(numbers(args.cases, len(globals()[cases])))
    if args.seconds:
        start, results = time.monotonic(), []
        for n in todo:
            if results and time.monotonic() - start > args.seconds:
                break
            results.append((n, *rehearse(n, cases, args.small)))
    elif args.jobs > 1 and len(todo) > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(min(args.jobs, len(todo))) as pool:
            results = [(n, *row) for n, row in zip(todo, pool.map(rehearse, todo, [cases] * len(todo), [args.small] * len(todo)))]
    else:
        results = [(n, *rehearse(n, cases, args.small)) for n in todo]
    good = sum(not faults for _n, _name, faults in results)
    if args.json:
        print(json.dumps({str(n): faults for n, _name, faults in results}))
        return 0
    for n, name, faults in results:
        print(f"{n:2} {'ok ' if not faults else 'BAD'} {name}" + ''.join('\n      - ' + f for f in faults))
    print(f'FIRST SALE: {good} of {len(results)} cases right')
    if args.table:
        Path(args.table).write_text('\n'.join(['# The first sale, forty times', '', f'Played with `tools/sell_first_sale.py`: {good} of {len(results)} cases right.', '',
                                               '| | Case | Result |', '|---|---|---|'] + [f"| {n} | {name} | {'right' if not faults else '; '.join(faults)} |" for n, name, faults in results]) + '\n')
    return 0 if good == len(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
