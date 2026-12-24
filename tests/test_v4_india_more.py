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


COUNT_AGAIN = {'medical': medical, 'mobile': mobile, 'photocopy': photocopy}


@unittest.skipUnless(HAS_PILLOW, 'pictures need Pillow')
class IndiaMore(unittest.TestCase):
    def test_dashboard_counted_a_second_time(self):
        import india_books
        import india_kit
        import india_more
        self.assertEqual(sorted(COUNT_AGAIN), sorted(india_more.KEYS))
        with tempfile.TemporaryDirectory() as temp:
            for key in india_more.KEYS:
                book = india_books.book(key, DAY)
                for tab in book.tabs:
                    tab.rows = min(tab.rows, 200)                 # the same formulas over fewer empty rows
                india_kit.build(book, temp, key, guide=False, csv_copies=False)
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


if __name__ == '__main__':
    unittest.main()
