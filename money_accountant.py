"""Y6-E-3: a private list for the owner's accountant: sales, shop fees and money sent back, month by month. Only what the shop's own list says.

No tax words, no advice, no buyer. A number the shop did not give is 'not known', never 0. The two files go to the owner's chat only (/salesfile)
and are deleted from the disk at once.
"""
import csv
import os
import re

import gumroad_autolist as auto

UNKNOWN = 'not known'
NO_CENTS = {'JPY', 'KRW'}


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS sale_money (sale_id TEXT PRIMARY KEY, day TEXT, product TEXT, currency TEXT, price INTEGER, fee INTEGER, '
                 'back TEXT, back_day TEXT)')


def note(conn, sale_id, sale, day, today, active):
    """Called for every sale the shop shows. back: '' | 'all' | 'part'; its day is the day the robot saw it first."""
    schema(conn)
    number = lambda name: sale[name] if type(sale.get(name)) is int and sale[name] >= 0 else None
    currency = str(sale.get('currency') or '').upper()
    back = 'part' if active and sale.get('partially_refunded') else '' if active else 'all'
    old = conn.execute('SELECT back,back_day FROM sale_money WHERE sale_id=?', (sale_id,)).fetchone()
    back_day = '' if not back else old[1] if old and old[0] == back and old[1] else today
    name = ' '.join(str(sale.get('product_name') or '').split())[:120]
    conn.execute('INSERT OR REPLACE INTO sale_money VALUES(?,?,?,?,?,?,?,?)',
                 (sale_id, day, name, currency if re.fullmatch('[A-Z]{3}', currency) else '', number('price'), number('gumroad_fee'), back, back_day))


def _rows(db_path=None):
    """Paid sales only, the same ones as on every other page, plus those whose money went back."""
    with auto.connect(db_path) as conn:
        schema(conn)
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sale_sources'").fetchone():
            return []
        samples = conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_samples'").fetchone()
        return conn.execute('SELECT m.day,m.product,m.currency,m.price,m.fee,m.back,m.back_day,g.aid FROM sale_money m JOIN sale_sources a ON a.sale_id=m.sale_id '
                            'JOIN gumroad_sales g ON g.sale_id=m.sale_id WHERE a.real=1 AND COALESCE(m.price,1)>0 '
                            + ('AND g.aid NOT IN (SELECT aid FROM gumroad_samples) ' if samples else '') + 'ORDER BY m.day,m.sale_id').fetchall()


def _money(amount, currency):
    return UNKNOWN if amount is None else str(amount) if currency in NO_CENTS else f'{amount / 100:.2f}'


def months(db_path=None):
    """[{month, currency, sales, amount, fees, back, back_amount}]; a refund stands in the month the robot saw it."""
    out = {}

    def cell(day, currency):
        return out.setdefault((day[:7], currency or '?'), dict(sales=0, amount=0, fees=0, back=0, part=0, back_amount=0))

    def plus(row, name, value):
        row[name] = None if value is None or row[name] is None else row[name] + value
    for day, _name, currency, price, fee, back, back_day, _aid in _rows(db_path):
        row = cell(day, currency)
        row['sales'] += 1
        plus(row, 'amount', price)
        plus(row, 'fees', fee)
        if back:
            gone = cell(back_day, currency)
            gone['back' if back == 'all' else 'part'] += 1
            plus(gone, 'back_amount', price if back == 'all' else None)      # the shop's list does not say how much of a part refund
    return [dict(month=m, currency=c, **row) for (m, c), row in sorted(out.items())]


def write(folder, db_path=None):
    """The two files, or [] when there is no sale yet."""
    rows = _rows(db_path)
    if not rows:
        return []
    by_month, each = os.path.join(folder, 'sales-by-month.csv'), os.path.join(folder, 'every-sale.csv')
    with open(by_month, 'w', newline='', encoding='utf-8-sig') as stream:
        table = csv.writer(stream)
        table.writerow(['Month', 'Currency', 'Sales', 'Sales amount', 'Shop fees', 'Full refunds', 'Part refunds', 'Refund amount'])
        for r in months(db_path):
            table.writerow([r['month'], r['currency'], r['sales'], _money(r['amount'], r['currency']), _money(r['fees'], r['currency']), r['back'], r['part'],
                            _money(r['back_amount'], r['currency'])])
    with open(each, 'w', newline='', encoding='utf-8-sig') as stream:
        table = csv.writer(stream)
        table.writerow(['Day (India)', 'Product', 'Currency', 'Amount', 'Shop fee', 'Refund', 'Refund seen on', 'Product number'])
        for day, name, currency, price, fee, back, back_day, aid in rows:
            name = "'" + name if name[:1] in '=+-@' else name                # a name can never start a formula
            table.writerow([day, name, currency or '?', _money(price, currency), _money(fee, currency), {'all': 'full', 'part': 'part'}.get(back, ''), back_day, aid or ''])      # two products can have one name
    return [by_month, each]
