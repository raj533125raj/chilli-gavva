"""Y6-E: the ONE place that counts. Every page that shows views, visits, checkouts or sales asks here (or gumroad_sales.counts, the same book).

A sale       one paid order that the shop still counts: no free sample, no free download, no test or gift copy, no money that went back.
             A part of the money back keeps the sale. The copies in one order are one sale.
A day        the owner's day in India. 'A week' = seven such days, today included.
A visit      how much the shop's running view number grew since the day before the window, without our own page reads.
None         nobody counted this. It is never shown as 0.
"""
import datetime as dt
import sqlite3

import gumroad_autolist as auto


def window(days, now=None):
    """(first day, today)."""
    today = dt.date.fromisoformat(auto.local_day(now))
    return (today - dt.timedelta(days=days - 1)).isoformat(), today.isoformat()


def was_read(db_path=None):
    """Did the robot ever read the shop's list of sales?"""
    import weekly_score
    return bool(weekly_score._has_sales_data(db_path))


def sales(since=None, until=None, db_path=None, aid=None):
    import gumroad_sales
    rows = gumroad_sales.counts(db_path)
    if not rows and not was_read(db_path):
        return None
    return sum(int(r['sales'] or 0) for r in rows if (aid is None or r['id'] == aid) and (since or '') <= r['day'] <= (until or '9999'))


def views(since, until, db_path=None, aid=None, own=True):
    """Visits of people, at least (own=False: with our own reads still in it); None when the shop gave fewer than two numbers."""
    import robot_visits
    from marketing import pack_numbers
    before = (dt.date.fromisoformat(since) - dt.timedelta(days=1)).isoformat()
    with auto.connect(db_path) as conn:
        pack_numbers.schema(conn)
        seen = {}
        for number, count in conn.execute('SELECT aid,views FROM pack_numbers WHERE day>=? AND day<=? AND views IS NOT NULL ORDER BY day', (before, until)):
            seen.setdefault(number, []).append(count)
    known = {n: max(0, v[-1] - v[0]) for n, v in seen.items() if len(v) > 1}
    if not known or aid is not None and aid not in known:
        return None
    ours = (robot_visits.counts(since, until, db_path) or {'page': 0})['page'] if own else 0
    if aid is None:
        return max(0, sum(known.values()) - ours)
    return max(0, known[aid] - -(-ours // len(known)))              # our reads are counted for the shop, not per product: an equal part, rounded up


def busiest(db_path=None, now=None, days=30):
    """Y6-G: {pack number: place}, 0 = the product page people opened most in these days. Only pages with a counted visit are in it.
    One order for new names, new files and new pictures: where strangers look, the better page comes first."""
    from marketing import pack_numbers
    since, until = window(days + 1, now)
    try:
        with auto.connect(db_path) as conn:
            pack_numbers.schema(conn)
            rows = conn.execute('SELECT aid,MAX(views)-MIN(views) FROM pack_numbers WHERE day>=? AND day<=? AND views IS NOT NULL GROUP BY aid', (since, until)).fetchall()
    except sqlite3.Error:
        return {}
    return {int(aid): n for n, (aid, _grown) in enumerate(sorted(((a, g) for a, g in rows if g and g > 0), key=lambda r: (-r[1], r[0])))}


def turn(aid, order):
    return order.get(int(aid), len(order)) if aid is not None else len(order) + 1


def notes(db_path=None):
    """Ids of the typed rows ('sale pack 3 Gumroad') that the shop's own list already has: once it was read, Gumroad is counted there only."""
    if not auto.get('sales_read_day', '', db_path):
        return set()
    try:
        with auto.connect(db_path) as conn:
            return {r[0] for r in conn.execute("SELECT id FROM sales WHERE lower(store)='gumroad' AND id NOT IN (SELECT ledger_id FROM gumroad_sales)")}
    except sqlite3.Error:
        return set()
