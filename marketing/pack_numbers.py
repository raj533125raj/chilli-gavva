"""CND-2: numbers per LISTED pack, and the Sunday keep/change price advice.

Per listed pack and owner day (private table pack_numbers):
  views   Gumroad product endpoint, only when the official API returns a numeric view count;
          otherwise unknown (stored as NULL, never guessed as 0).
  sales   the Gumroad sales ledger (gumroad_sales, official sales API sync).
  clicks  sales by UTM source / referrer channel (marketing.analytics sale_channels, per pack).
Sunday: one advice per pack, words only (never an amount), and which channel gets more jobs comes from
marketing.decisions (the weekly Captain decision). The robot never changes a price itself.
"""
from __future__ import annotations

import datetime as dt

import gumroad_autolist as auto

KEEP, CHANGE, WAIT = 'keep', 'change', 'wait'
MIN_DAYS = 7               # a pack listed for less than a week: too early to judge
MANY_VIEWS = 100           # known views in 14 days with 0 sales -> try a lower price
OLD_DAYS = 14              # views unknown: 14 days and 0 sales -> change something


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS pack_numbers (aid INTEGER NOT NULL, day TEXT NOT NULL, views INTEGER, '
                 'sales INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(aid, day))')


def _views(client, product_id):
    try:
        product = client.get_product(product_id)
    except Exception:
        return None
    for key in ('page_views_count', 'views_count', 'product_views', 'views'):
        value = product.get(key)
        if type(value) is int and value >= 0:
            return value
    return None


def refresh(db_path=None, now=None, client=None):
    """Store today's views (when the API gives them) and sales for every listed pack. Returns rows stored."""
    import gumroad_sales
    import tg_listed
    day = auto.local_day(now)
    if client is None and auto.configured_token() and auto.get('probe', {}, db_path).get('ok'):
        client = auto.Client(auto.configured_token())
    records = auto.records(db_path)
    sales = {}
    for row in gumroad_sales.counts(db_path):
        if row['day'] == day:
            sales[row['id']] = int(row['sales'] or 0)
    stored = 0
    with auto.connect(db_path) as conn:
        schema(conn)
        for aid in tg_listed.listed_ids(db_path):
            product_id = (records.get(aid) or {}).get('product_id')
            views = _views(client, product_id) if client and product_id else None
            old = conn.execute('SELECT views FROM pack_numbers WHERE aid=? AND day=?', (aid, day)).fetchone()
            if views is None and old:
                views = old[0]       # a later API outage never erases a known number
            conn.execute('INSERT INTO pack_numbers VALUES(?,?,?,?) ON CONFLICT(aid,day) DO UPDATE SET '
                         'views=excluded.views, sales=excluded.sales', (aid, day, views, sales.get(aid, 0)))
            stored += 1
    return stored


def totals(aid, db_path=None, now=None, days=14):
    """{'views': int or None, 'sales': int, 'channels': {channel: sales}} over the last `days` owner days.

    Views are a running total from Gumroad (the product's count so far): the newest known value is used."""
    from marketing import analytics
    day = dt.date.fromisoformat(auto.local_day(now))
    since = (day - dt.timedelta(days=days - 1)).isoformat()
    with auto.connect(db_path) as conn:
        schema(conn)
        analytics.schema(conn)
        rows = conn.execute('SELECT day, views, sales FROM pack_numbers WHERE aid=? AND day>=? AND day<=? ORDER BY day',
                            (aid, since, day.isoformat())).fetchall()
        channels = dict(conn.execute('SELECT channel, COUNT(*) FROM sale_channels WHERE aid=? AND day>=? AND day<=? '
                                     'GROUP BY channel', (aid, since, day.isoformat())).fetchall())
    import gumroad_sales
    per_day = {}
    for row in gumroad_sales.counts(db_path):     # the sales ledger is the truth; a missed refresh day loses nothing
        if row['id'] == aid and since <= row['day'] <= day.isoformat():
            per_day[row['day']] = int(row['sales'] or 0)      # Y6-E: money that went back later is no sale any more
    if not gumroad_sales.counts(db_path):                     # the shop's list was never read: the saved days are all we have
        per_day = {d: int(s or 0) for d, _, s in rows}
    known = [v for _, v, _ in rows if v is not None]
    import money_count                                        # the visits of these days, not of the product's whole life
    grown = money_count.views(since, day.isoformat(), db_path, aid)
    return {'views': grown if grown is not None else known[-1] if known else None, 'sales': sum(per_day.values()), 'channels': channels}


def advice(aid, listed_ts, db_path=None, now=None):
    """(KEEP|CHANGE|WAIT, short Tenglish reason). No amounts."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        listed = dt.datetime.fromisoformat(str(listed_ts).replace('Z', '+00:00'))
        listed = listed if listed.tzinfo else listed.replace(tzinfo=dt.timezone.utc)
        age = (now - listed).days
    except (TypeError, ValueError):
        age = 0
    numbers = totals(aid, db_path, now)
    week = totals(aid, db_path, now, days=7)
    if age < MIN_DAYS:
        return WAIT, 'inka 7 rojulu kaaledu'
    if week['sales'] >= 2 or numbers['sales'] >= 3:
        return KEEP, f"{numbers['sales']} sales"
    if numbers['views'] is not None and numbers['views'] >= MANY_VIEWS and numbers['sales'] == 0:
        return CHANGE, f"{numbers['views']} views, 0 sales: price taggichi chudandi"
    if numbers['views'] == 0 and numbers['sales'] == 0:
        return KEEP, 'evaru chudaledu: price kaadu, traffic kavali'   # S1-J-1
    if numbers['views'] is None and age >= OLD_DAYS and numbers['sales'] == 0:
        return CHANGE, '14 rojulu 0 sales: title leda price marchi chudandi'
    return KEEP, 'traffic inka takkuva; channel jobs penchutunnam'


def sunday_line(db_path=None, now=None):
    """'Price: #12 keep (3 sales); #22 change (120 views, 0 sales: ...)' for packs past their first week."""
    import tg_listed
    parts = []
    for item in tg_listed.all_listed(db_path):
        verdict, why = advice(item['id'], item.get('listed_ts'), db_path, now)
        if verdict != WAIT:
            parts.append(f"#{item['id']} {verdict} ({why})")
    return ('Price: ' + '; '.join(parts[:3])) if parts else ''
