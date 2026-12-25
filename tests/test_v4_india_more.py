"""V4 endless list: each new workbook has all its words, fits its headings, and its Dashboard is counted a second time here
from the invented rows (tabs cut to 200 rows, so it stays quick). No clock, no network."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

DAY = dt.date(2026, 12, 24)


def month(rows, date, amount=None, first=None):
    """Sum (or number) of the rows of December 2026; first: only up to that many rows."""
    found = [r for r in rows if r.get(date) and (r[date].year, r[date].month) == (DAY.year, DAY.month)]
    return len(found) if amount is None else sum((amount(r) if callable(amount) else r.get(amount) or 0) for r in found)


def total(rows, amount):
    return sum((amount(r) if callable(amount) else r.get(amount) or 0) for r in rows)


def medical(t):
    left = [(r['Use Before'] - DAY).days for r in t('Purchases') if r.get('Sold Out') != 'Yes']
    bought = total(t('Purchases'), lambda r: r['Quantity'] * r['Rate'])
    return {'Sales this month': month(t('Day Book'), 'Date', lambda r: r['Cash Sales'] + r['UPI Sales'] + (r['Card Sales'] or 0)),
            'Batches that end in 90 days': sum(0 < d <= 90 for d in left), 'Last day is over: take off the shelf': sum(d <= 0 for d in left), 'Items to buy now': to_buy(t('Stock'), 'Item', t('Purchases'), t('Returns')),
            'Still to pay to suppliers': total(t('Suppliers'), 'Old Balance') + bought - total(t('Payments'), 'Amount') - total(t('Returns'), 'Taken Off'),
            'Money to come for returns': total(t('Returns'), 'Money Expected') - total(t('Returns'), 'Taken Off')}


def to_buy(items, name, bought, used):
    """Items at or under their mark: counted, plus what came, minus what went after that day."""
    found = 0
    for item in items:
        after = lambda rows: sum(r['Quantity'] for r in rows if r[name] == item[name] and r['Date'] > item['Counted On'])  # noqa: E731
        found += item['Counted'] + after(bought) - after(used) <= item['Buy Again At']
    return found


def mobile(t):
    open_ = [r for r in t('Repairs') if r['Status'] not in ('Ready', 'Given back', 'Not repaired')]
    return {'Phones to repair': len(open_), 'Promised day is over': sum(r['Promised On'] < DAY for r in open_), 'Ready, not fetched yet': sum(r['Status'] == 'Ready' for r in t('Repairs')),
            'Received this month': month(t('Repairs'), 'Date', 'Advance') + month(t('Payments'), 'Date', 'Amount'),
            'Still to come': total(t('Repairs'), 'Price') - total(t('Repairs'), 'Advance') - total(t('Payments'), 'Amount'), 'Parts to buy now': to_buy(t('Parts'), 'Part', t('Purchases'), t('Parts Used'))}


def photocopy(t):
    price = lambda r: 0 if r['Status'] == 'Cancelled' else r['Quantity'] * r['Rate']  # noqa: E731
    return {'Counter sales this month': month(t('Day Book'), 'Date', lambda r: r['Cash Sales'] + r['UPI Sales']),
            'Money from orders this month': month(t('Orders'), 'Order Date', 'Advance') + month(t('Payments'), 'Date', 'Amount'),
            'Open orders': sum(r['Status'] not in ('Delivered', 'Cancelled') for r in t('Orders')), 'Copies this month': month(t('Meter'), 'Date', lambda r: r['New Reading'] - r['Old Reading']),
            'Still to come': total(t('Orders'), price) - total(t('Orders'), 'Advance') - total(t('Payments'), 'Amount'), 'Items to buy now': to_buy(t('Paper Stock'), 'Item', t('Purchases'), [])}


def months_due(joined, first):
    """Months that have begun from the joining date (not before the first month of the book) to today."""
    begin = max(joined, first)
    return max(0, (DAY.year - begin.year) * 12 + DAY.month - begin.month + 1)


def who_owes(people_, name, first, fees, fee='Monthly Fee', extras=()):
    """{name: balance} of a tab with monthly fees."""
    return {p[name]: (p.get('Old Balance') or 0) + months_due(p['Joined On'], first) * p[fee] - sum(f['Amount'] for f in fees if f[name] == p[name])
            + sum(e['Amount'] - (e['Paid'] or 0) for e in extras if e[name] == p[name]) for p in people_}


def dance(t):
    owes = who_owes(t('Students'), 'Student', dt.date(2026, 6, 1), t('Fees'), extras=t('Extras'))
    share = 0
    for batch in t('Batches'):
        inside = {s['Student'] for s in t('Students') if s['Batch'] == batch['Batch']}
        share += round(month([f for f in t('Fees') if f['Student'] in inside], 'Date', 'Amount') * batch['Share Percent'] / 100)
    return {'Fees this month': month(t('Fees'), 'Date', 'Amount'), 'Fees still to come': sum(max(0, b) for b in owes.values()), 'Students who owe fees': sum(b > 0 for b in owes.values()), 'Students': len(owes),
            'Free seats': sum(max(0, b['Seats'] - sum(s['Batch'] == b['Batch'] for s in t('Students'))) for b in t('Batches')), 'Share of the teachers this month': share}


def daycare(t):
    late = [{**r, 'Amount': (r['Minutes Late'] + 29) // 30 * 50, 'Paid': 0} for r in t('Late Fetching')]
    owes = who_owes(t('Children'), 'Child', dt.date(2026, 4, 1), t('Fees'), extras=late)
    return {'Children': len(owes), 'Children noted today': sum(r['Date'] == DAY for r in t('Day Notes')), 'Things still to bring': sum(r.get('Brought') != 'Yes' for r in t('Things To Bring')),
            'Fees this month': month(t('Fees'), 'Date', 'Amount'), 'Fees still to come': sum(max(0, b) for b in owes.values()), 'Late fetching this month': month(t('Late Fetching'), 'Date')}


def library(t):
    late = lambda r: max(0, ((r.get('Back On') or DAY) - r['Lent On']).days - 14)  # noqa: E731
    fines = [{'Member': r['Member'], 'Amount': max(0, 2 * late(r) - (r.get('Fine Paid') or 0)), 'Paid': 0} for r in t('Lending')]
    owes = who_owes(t('Members'), 'Member', dt.date(2026, 4, 1), t('Fees'), extras=fines)
    out = [r for r in t('Lending') if not r.get('Back On')]
    return {'Books lent out now': len(out), 'Books that are late': sum(late(r) > 0 for r in out), 'Members': len(owes), 'Fees this month': month(t('Fees'), 'Date', 'Amount'),
            'Fees still to come': sum(max(0, b) for b in owes.values()), 'Fines still to come': total(fines, 'Amount')}


def sports(t):
    owes = who_owes(t('Members'), 'Member', dt.date(2026, 4, 1), t('Fees'))
    real = [r for r in t('Bookings') if r.get('Cancelled') != 'Yes']
    clash = lambda a, b: a is not b and (a['Date'], a['Court']) == (b['Date'], b['Court']) and a['From Hour'] < b['From Hour'] + b['Hours'] and b['From Hour'] < a['From Hour'] + a['Hours']  # noqa: E731
    return {'Fees this month': month(t('Fees'), 'Date', 'Amount'), 'Fees still to come': sum(max(0, b) for b in owes.values()), 'Members': len(owes), 'Bookings from today on': sum(r['Date'] >= DAY for r in real),
            'Bookings at the same time': sum(any(clash(a, b) for b in real) for a in real), 'Things still out': sum(r['Quantity'] for r in t('Things Lent') if not r.get('Back On'))}


def cable(t):
    owes = who_owes(t('Homes'), 'Customer', dt.date(2026, 4, 1), t('Collection'), fee='Monthly Amount')
    return {'Collected this month': month(t('Collection'), 'Date', 'Amount'), 'Still to come': sum(max(0, b) for b in owes.values()), 'Homes that have to pay': sum(b > 0 for b in owes.values()), 'Homes': len(owes),
            'Open complaints': sum(not r.get('Closed On') for r in t('Complaints')), 'Expenses this month': month(t('Expenses'), 'Date', 'Amount')}


def vegetable(t):
    amount = lambda r: r['Quantity'] * r['Rate']  # noqa: E731
    paid = lambda r: r['Cash Sales'] + r['UPI Sales']  # noqa: E731
    rate = {i['Item']: total([r for r in t('Buying') if r['Item'] == i['Item']], amount) / max(1, total([r for r in t('Buying') if r['Item'] == i['Item']], 'Quantity')) for i in t('Vegetables')}
    return {'Sales today': total([r for r in t('Day Book') if r['Date'] == DAY], paid), 'Bought today': total([r for r in t('Buying') if r['Date'] == DAY], amount),
            'Udhaar still to come': total(t('Customers'), 'Old Balance') + total(t('Udhaar'), 'Udhaar Given') - total(t('Udhaar'), 'Paid Back'), 'Sales this month': month(t('Day Book'), 'Date', paid),
            'Bought this month': month(t('Buying'), 'Date', amount), 'Thrown away this month': month(t('Thrown Away'), 'Date', lambda r: int(r['Quantity'] * rate[r['Item']] + .5))}


def bakery(t):
    days = [(r['Needed On'] - DAY).days for r in t('Cake Orders') if r['Status'] not in ('Delivered', 'Cancelled')]
    return {'Cakes for today': sum(d == 0 for d in days), 'Cakes in the next 3 days': sum(0 < d <= 3 for d in days), 'Items to buy now': to_buy(t('Ingredients'), 'Item', t('Purchases'), []),
            'Counter sales this month': month(t('Day Book'), 'Date', lambda r: r['Cash Sales'] + r['UPI Sales']), 'Money from orders this month': month(t('Cake Orders'), 'Ordered On', 'Advance') + month(t('Payments'), 'Date', 'Amount'),
            'Still to come': total(t('Cake Orders'), 'Price') - total(t('Cake Orders'), 'Advance') - total(t('Payments'), 'Amount')}


def pickle(t):
    price = {p['Item']: p['Price'] for p in t('Products')}
    worth = lambda r: r['Jars'] * price[r['Item']] + r['Courier Charge']  # noqa: E731
    here = [(p['Old Stock'] + sum(b['Jars'] for b in t('Batches') if b['Item'] == p['Item']) - sum(o['Jars'] for o in t('Orders') if o['Item'] == p['Item'])) <= p['Make Again At'] for p in t('Products')]
    return {'Orders to send': sum(not r.get('Sent On') for r in t('Orders')), 'Money still to come': total(t('Orders'), worth) - total(t('Orders'), 'Paid'), 'Products to make again': sum(here), 'Sales this month': month(t('Orders'), 'Date', worth),
            'Batches that end in 30 days': sum(0 < (b['Use Before'] - DAY).days <= 30 for b in t('Batches') if b.get('Finished') != 'Yes'), 'Expenses this month': month(t('Expenses'), 'Date', 'Amount')}


def bookshop(t):
    price = {b['Item']: b['Selling Rate'] for b in t('Books')}
    here = [b['Old Stock'] + sum(p['Quantity'] for p in t('Purchases') if p['Item'] == b['Item']) - sum(p['Quantity'] for p in t('Sales') + t('Returns') if p['Item'] == b['Item']) <= b['Buy Again At'] for b in t('Books')]
    return {'Counter sales this month': month(t('Sales'), 'Date', lambda r: r['Quantity'] * (r.get('Special Rate') or price[r['Item']])), 'Titles to buy now': sum(here), 'Open orders': sum(r['Status'] not in ('Given', 'Cancelled') for r in t('Orders')),
            'Customers still pay': total(t('Orders'), lambda r: r['Price'] - r['Advance'] - (r.get('Paid Later') or 0)), 'You still pay suppliers': total(t('Purchases'), lambda r: r['Quantity'] * r['Rate'] - r['Paid Now']), 'Expenses this month': month(t('Expenses'), 'Date', 'Amount')}


def gym(t):
    length = {p['Plan']: p['Months'] for p in t('Plans')}
    last = {}
    for r in t('Memberships'):
        last[r['Member']] = max(last.get(r['Member'], r), r, key=lambda x: x['Start On'])
    ends = []
    for r in last.values():
        months_ = r['Start On'].month - 1 + length[r['Plan']]
        ends.append((dt.date(r['Start On'].year + months_ // 12, months_ % 12 + 1, r['Start On'].day) - DAY).days - 1)
    return {'Members with a running plan': sum(d >= 0 for d in ends), 'Plans that end in 7 days': sum(0 <= d <= 7 for d in ends), 'Ended and not renewed': sum(d < 0 for d in ends),
            'Fees this month': month(t('Memberships'), 'Date', 'Paid'), 'Fees still to come': total(t('Memberships'), 'Price') - total(t('Memberships'), 'Paid'), 'Expenses this month': month(t('Expenses'), 'Date', 'Amount')}


def driving(t):
    ahead = [(s['Test Day'] - DAY).days for s in t('Students') if not s.get('Test Result')]
    papers = [(c[name] - DAY).days for c in t('Cars') for name in ('Insurance Until', 'Smoke Paper Until')]
    return {'Lessons today': sum(r['Date'] == DAY for r in t('Lessons')), 'Tests in the next 14 days': sum(0 <= d <= 14 for d in ahead), 'Car papers that end in 30 days': sum(d <= 30 for d in papers),
            'Fees this month': month(t('Payments'), 'Date', 'Amount'), 'Fees still to come': total(t('Students'), 'Fee') - total(t('Payments'), 'Amount'), 'Expenses this month': month(t('Expenses'), 'Date', 'Amount')}


def flower(t):
    days = [(r['Needed On'] - DAY).days for r in t('Orders') if r['Status'] not in ('Delivered', 'Cancelled')]
    owes = []
    for h in t('Daily Homes'):
        off = sum(max(0, (min(r['Until'], DAY) - r['Date']).days + 1) for r in t('Days Off') if r['Customer'] == h['Customer'])
        owes.append(((DAY - h['Start On']).days + 1 - off) * h['Rate For A Day'] - sum(r['Amount'] for r in t('Payments') if r['Customer'] == h['Customer']))
    return {'Orders for today': sum(d == 0 for d in days), 'Orders in the next 3 days': sum(0 < d <= 3 for d in days), 'Orders: still to come': total(t('Orders'), lambda r: r['Price'] - r['Advance'] - (r.get('Paid Later') or 0)),
            'Daily homes: still to come': sum(max(0, o) for o in owes), 'Counter sales this month': month(t('Day Book'), 'Date', lambda r: r['Cash Sales'] + r['UPI Sales']), 'Bought this month': month(t('Buying'), 'Date', lambda r: r['Quantity'] * r['Rate'])}


def travel(t):
    live = [r for r in t('Bookings') if r['Status'] != 'Cancelled']
    return {'Travel in the next 3 days': sum(0 <= (r['Travel On'] - DAY).days <= 3 and r['Status'] != 'Travelled' for r in live), 'Customers still pay': total(live, lambda r: r['Cost'] + r['Service Charge'] - (r.get('Paid') or 0)),
            'You still pay suppliers': total([r for r in live if r['Status'] != 'Asked'], 'Cost') - total(t('Paid To Suppliers'), 'Amount'), 'Service charge this month': month(live, 'Date', 'Service Charge'),
            'Refunds still to give': total(t('Refunds'), lambda r: r['Refund Expected'] - (r.get('Given To Customer') or 0)), 'Bookings this month': sum((r['Date'].year, r['Date'].month) == (DAY.year, DAY.month) for r in t('Bookings'))}


def ngo(t):
    heads = lambda r: r['Women'] + r['Men'] + r['Children']  # noqa: E731
    return {'People reached this month': month(t('Activities'), 'Date', heads), 'Activity days this month': sum((r['Date'].year, r['Date'].month) == (DAY.year, DAY.month) for r in t('Activities')), 'People reached in all': total(t('Activities'), heads),
            'Donations this month': month(t('Donations'), 'Date', 'Amount'), 'Spent this month': month(t('Expenses'), 'Date', 'Amount'), 'Money left in all': total(t('Donations'), 'Amount') - total(t('Expenses'), 'Amount')}


def village(t):
    todo = [r for r in t('Decisions') if r['Status'] not in ('Done', 'Dropped')]
    asked = t('Requests')
    return {'Decisions still open': len(todo), 'Decisions that are late': sum(r['Do It Before'] < DAY for r in todo), 'Requests still open': sum(r['Status'] not in ('Done', 'Dropped') for r in asked),
            'Meetings this year': sum(r['Date'] >= dt.date(2026, 4, 1) for r in t('Meetings')), 'Money in the box': sum((r.get('Money In') or 0) - (r.get('Money Out') or 0) for r in t('Money')),
            'Requests this month': sum((r['Date'].year, r['Date'].month) == (DAY.year, DAY.month) for r in asked)}


COUNT_AGAIN = {'medical': medical, 'mobile': mobile, 'photocopy': photocopy, 'dance': dance, 'daycare': daycare, 'library': library, 'sports': sports, 'cable': cable, 'vegetable': vegetable, 'bakery': bakery, 'pickle': pickle, 'bookshop': bookshop, 'gym': gym, 'driving': driving, 'flower': flower, 'travel': travel, 'ngo': ngo, 'village': village}


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class IndiaMore(unittest.TestCase):
    def test_a_typed_menu_word_counts_in_every_language(self):
        """Old rows keep their word after the buyer changes the language: IS(..) knows all languages, W(..) only the chosen one."""
        import re

        import india_books
        import india_kit
        for spec in india_books.all_books():
            book = india_kit.Book(spec, DAY)
            menus = {(tab.name, c.name) for tab in book.tabs for c in tab.columns if c.kind == 'list'}
            texts = [('', card[2]) for card in spec['dashboard']['cards']]
            for tab in book.tabs:
                texts += [(tab.name, c.formula) for c in tab.columns if c.formula] + [(tab.name, c[1]) for c in tab.more.get('colours') or []] + [(tab.name, c[2]) for c in tab.more.get('cols') or []]
            for where, text in texts:
                for area in re.findall(r'\[([^\]]+)\],[^,\[]*\bW\(', text):
                    self.assertNotIn(tuple(area.split('.', 1)), menus, (spec['key'], text))
                for name in re.findall(r'\{([^}#]+)#?\}(?:=|<>)W\(', text):
                    self.assertNotIn((where, name), menus, (spec['key'], text))

    def test_dashboard_counted_a_second_time(self):
        import india_books
        import india_kit
        import india_more
        import sheet_check
        self.assertEqual(sorted(COUNT_AGAIN), sorted(india_more.KEYS))
        with tempfile.TemporaryDirectory() as temp:
            for key in india_more.KEYS:
                book = india_books.book(key, DAY)
                for tab in book.tabs:
                    tab.rows = min(tab.rows, 200)                 # the same formulas over fewer empty rows
                india_kit.build(book, temp, key, guide=False, csv_copies=False)
                if key == india_more.KEYS[-1]:                   # slow: the older ones were checked before their commit
                    self.assertEqual(sheet_check.check_workbook(Path(temp) / f'{key}.xlsx')['score'], 100, key)
                opened = india_kit.open_filled(Path(temp) / f'{key}.xlsx', book)
                shown = {opened.value('Dashboard', f'{c}{r}'): opened.value('Dashboard', f'{c}{r + 1}') for r in (5, 8) for c in 'ACE'}
                want = COUNT_AGAIN[key](lambda name: india_kit.samples(book, book.tab(name)))
                self.assertEqual(sorted(shown), sorted(want), key)
                for label, number in want.items():
                    self.assertAlmostEqual(float(shown[label] or 0), number, 2, f'{key}: {label}')
                self.assertEqual([round(opened.value('Dashboard', c) or 0) for c in ('E10', 'E11')], [0, 0], key)

    def test_words_menus_and_headings(self):
        import india_kit
        import india_more
        for spec in india_more.BOOKS:
            book = india_kit.Book(spec, DAY, free=True)
            india_kit.workbook(book)
            for code in ('hi', 'te'):
                self.assertEqual([w for w in book.order if not india_kit.translate(w, code)], [], (book.key, code))
            for code, _name in india_kit.LANGUAGES:
                for name, options in book.lists.items():
                    self.assertLessEqual(len(options), india_kit.SLOTS - 3, (book.key, name))
                    self.assertEqual(len({india_kit.translate(w, code) for w in options}), len(options), (book.key, name, code))
                for tab in book.tabs:
                    for column in tab.columns if tab.kind in ('log', 'list') else ():
                        width = india_kit._column_width(book, tab, column)
                        self.assertLessEqual(india_kit.lines_needed(india_kit.translate(column.name, code), width), 2, (book.key, column.name, code))


class MoreLanguages(unittest.TestCase):
    """Tamil, Kannada, Marathi, Bengali: complete lists, switched off. No native reader has checked them."""

    def test_lists_are_complete_marked_and_keep_menu_words_apart(self):
        import re

        import india_books
        import india_kit
        letters = {'ta': '\u0b80-\u0bff', 'kn': '\u0c80-\u0cff', 'mr': '\u0900-\u097f', 'bn': '\u0980-\u09ff'}
        self.assertEqual(set(letters), set(india_kit.MORE_LANGUAGES))
        wanted, menus = india_kit.words('te'), {tuple(options) for spec in india_books.all_books() for options in spec['lists'].values()}
        for code, letter in letters.items():
            words = india_kit.words(code)
            self.assertEqual(set(words), set(wanted), code)
            self.assertIn('Not checked by a native reader', (india_kit.WORD_FOLDER / f'{code}.txt').read_text(encoding='utf-8').splitlines()[0])
            for english, other in words.items():
                self.assertTrue(other, (code, english))
                if code != 'mr':
                    self.assertNotRegex(re.sub(f'[{letter}\u0964]', '', other), '[\u0900-\u0d7f]', (code, english))
                if english not in ('Inter 1', 'Inter 2'):
                    self.assertEqual(sorted(re.findall(r'\d+', english)), sorted(re.findall(r'\d+', other)), (code, english))
            for options in menus:
                self.assertEqual(len({words.get(w, w) for w in options}), len(options), (code, options))

    def test_the_switch_is_off_and_a_trial_file_counts_the_same(self):
        import json
        import os
        import subprocess
        import sys
        trial = """
import datetime, json, tempfile, india_books, india_kit as k
book = k.Book(india_books.spec_of('gym'), datetime.date(2026, 12, 24))
with tempfile.TemporaryDirectory() as t:
    k.build(book, t, 'x', guide=False, csv_copies=False)
    out = {}
    for code, _name in k.LANGUAGES:
        o = k.open_filled(t + '/x.xlsx', book, code)
        out[code] = [str(o.value('Dashboard', c + r)) for r in ('6', '9') for c in 'ACE'] + [o.value('Memberships', 'C1')]
print(json.dumps(out))"""
        def run(more):
            env = {**os.environ, 'INDIA_MORE_LANGUAGES': more}
            return json.loads(subprocess.run([sys.executable, '-c', trial], env=env, capture_output=True, text=True, check=True, timeout=120).stdout)
        self.assertEqual(set(run('')), {'en', 'hi', 'te'})
        rows = run('ta,kn,mr,bn')
        self.assertEqual(len(rows), 7)
        self.assertEqual(len({tuple(r[:6]) for r in rows.values()}), 1, rows)
        self.assertTrue(any(v not in ('', 'None') for v in rows['en'][:6]), rows)
        self.assertEqual(len({r[6] for r in rows.values()}), 7, rows)

if __name__ == '__main__':
    unittest.main()
