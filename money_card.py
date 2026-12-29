"""U6-I: the private money card (/money) and what happens by itself at the first sale.

Only counted facts: a number nobody counted is '?', never 0. Gumroad sales come from the official sales list; other shops from
the private sales notes (/sold), and from kdp_books / order_desk when those modules offer money_counts(db_path, since, until).
"""
import datetime as dt
import sqlite3

import gumroad_autolist as auto

SPANS = (1, 7, 30)
FRONT = 'shelf_front'                                # packs shelf.first() puts at the very front after a sale
OTHERS = (('Amazon', 'kdp_books'), ('Custom', 'order_desk'))


def _spans(now=None):
    day = dt.date.fromisoformat(auto.local_day(now))
    return [((day - dt.timedelta(days=n - 1)).isoformat(), day.isoformat()) for n in SPANS]


def visitors(since, until, db_path=None):
    """(real visits, checkouts) of the whole shop, None = not counted. Our own page reads are taken away."""
    import keep_or_stop
    import robot_visits
    from marketing import pack_numbers
    before = (dt.date.fromisoformat(since) - dt.timedelta(days=1)).isoformat()
    with keep_or_stop.connect(db_path) as conn:
        pack_numbers.schema(conn)
        seen = {}
        for aid, views in conn.execute('SELECT aid,views FROM pack_numbers WHERE day>=? AND day<=? AND views IS NOT NULL ORDER BY day', (before, until)):
            seen.setdefault(aid, []).append(views)
        long = (dt.date.fromisoformat(until) - dt.date.fromisoformat(since)).days >= 29
        pasted = conn.execute('SELECT views,checkouts FROM keep_counts WHERE aid=0 AND day>=? AND day<=? ORDER BY day DESC LIMIT 1',
                              ((dt.date.fromisoformat(until) - dt.timedelta(days=7)).isoformat(), until)).fetchone() if long else None
    grown = [max(0, v[-1] - v[0]) for v in seen.values() if len(v) > 1]
    views = sum(grown) if grown else pasted[0] if pasted else None
    if views is not None:
        views = max(0, views - (robot_visits.counts(since, until, db_path) or {'page': 0})['page'])
    return views, pasted[1] if pasted else None


def sales(since, until, db_path=None):
    """{'count': n or None, 'best': (aid, n) or None}: real, kept, paid Gumroad sales."""
    import gumroad_sales
    import weekly_score
    if weekly_score.sales(since, until, db_path) is None:
        return {'count': None, 'best': None}
    packs = {}
    for row in gumroad_sales.counts(db_path):
        if since <= row['day'] <= until and row['sales']:
            packs[row['id']] = packs.get(row['id'], 0) + int(row['sales'])
    ours = {aid: n for aid, n in packs.items() if aid != gumroad_sales.OTHER}
    return {'count': sum(packs.values()), 'best': max(ours.items(), key=lambda p: (p[1], -p[0])) if ours else None}


def second_sales(since, until, db_path=None):
    """How many buyers came back for another order (their names are never kept, only a private mark)."""
    try:
        with auto.connect(db_path) as conn:
            return conn.execute('SELECT COUNT(*) FROM (SELECT b.buyer FROM sale_buyers b JOIN gumroad_sales g ON g.sale_id=b.sale_id '
                                'JOIN sale_sources a ON a.sale_id=b.sale_id WHERE g.active=1 AND a.real=1 GROUP BY b.buyer '
                                'HAVING COUNT(DISTINCT b.order_mark)>1 AND MAX(g.day)>=? AND MAX(g.day)<=?)', (since, until)).fetchone()[0]
    except sqlite3.Error:
        return 0


def sources(since, until, db_path=None):
    try:
        with auto.connect(db_path) as conn:
            return dict(conn.execute('SELECT a.source,COUNT(*) FROM gumroad_sales g JOIN sale_sources a ON a.sale_id=g.sale_id WHERE g.day>=? '
                                     'AND g.day<=? AND g.active=1 AND a.real=1 GROUP BY a.source ORDER BY 2 DESC,1', (since, until)))
    except sqlite3.Error:
        return {}


def others(since, until, db_path=None):
    """{shop: count} of every other shop that has a number."""
    import importlib
    import importlib.util
    found = {}
    try:
        with auto.guardrails.connect(db_path) as conn:
            for store, count, stamp in conn.execute("SELECT store,count,ts FROM sales WHERE lower(store)<>'gumroad' AND count>0"):
                day = auto.local_day(dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00')))
                if since <= day <= until:
                    found[str(store)] = found.get(str(store), 0) + int(count)
    except (sqlite3.Error, ValueError):
        pass
    for name, module in OTHERS:
        try:
            if importlib.util.find_spec(module):
                count = importlib.import_module(module).money_counts(db_path, since, until)
                if type(count) is int:
                    found[name] = max(count, found.get(name, 0))      # the same sale may also stand in the notes: never added twice
        except Exception:
            continue
    return found


def next_thing(db_path=None, now=None, products_dir=None):
    """The ONE step that helps most now: (words, command)."""
    import keep_or_stop
    import newyear_offer
    import price_advice
    import shelf
    if not auto.enabled(db_path):
        return 'Autolist OFF: store lo emi marchalenu', '/autolist on'
    act = [r for r in keep_or_stop.rows(db_path) if r['action'] not in ('early', 'keep', 'bundle')]
    if act:
        return f"#{act[0]['aid']}: {keep_or_stop.step(act[0])[0]}", keep_or_stop.step(act[0])[1]
    if any(r['state'] == 'go' for r in price_advice.table(db_path, products_dir)):
        return 'prices okasari chudandi', '/prices'
    day = dt.date.fromisoformat(auto.local_day(now))
    if ((day.month, day.day) >= (12, 20) or (day.month, day.day) <= (1, 5)) and not newyear_offer.state(db_path):
        return 'New Year code kavala? meere cheppandi', '/newyear'
    if shelf.doubles(db_path, products_dir, now):
        return 'okate laaga unna products: unchala?', '/shelf'
    return 'visitors kavali: ee roju oka post', '/traffic'


def text(db_path=None, now=None, products_dir=None):
    from owner_private import OwnerPrivateText
    spans = _spans(now)
    word = lambda n: '?' if n is None else str(n)
    seen, sold = [visitors(*s, db_path) for s in spans], [sales(*s, db_path) for s in spans]
    month = spans[-1]
    lines = [f"Money: ee roju / 7 / 30 rojulu. Visitors {'/'.join(word(v) for v, _c in seen)}; checkout (30) {word(seen[-1][1])}"]
    came, back = sources(*month, db_path), second_sales(*month, db_path)
    lines.append(f"Sales {'/'.join(word(s['count']) for s in sold)}; malli konnavallu {back}"
                 + ('; ' + ', '.join(f'{k} {v}' for k, v in list(came.items())[:3]) if came else ''))
    read = auto.get('sales_read_day', '', db_path)
    if sold[-1]['count'] is not None and read and read != spans[0][1]:
        lines[-1] += f' (ee roju store chadavaledu; last {read})'
    best, more = sold[-1]['best'], others(*month, db_path)
    tail = ([f"Best: #{best[0]} ({best[1]})"] if best else []) + [f'{k} {v}' for k, v in more.items()]
    if tail:
        lines.append('; '.join(tail))
    words, command = next_thing(db_path, now, products_dir)
    if seen[-1][0] is None:
        lines.append('Visitors: Gumroad Analytics lo chusi "/keep 0 views 83 checkouts 4" laaga pampavachu')
    return OwnerPrivateText('\n'.join(lines) + f'\nNext: {command} ({words})')


# ---- the first sale ------------------------------------------------------------------------------------------
def more_like(aid, title, db_path=None, now=None):
    """Up to 3 live packs that fit after this one: the same kind first, then the jobs that usually come next."""
    import next_step
    mine = next_step.topic(title)
    order = (mine,) + next_step.AFTER.get(mine, ())
    packs = [(order.index(next_step.topic(name)), n) for n, (name, _u) in next_step.live(db_path, now).items()
             if n != aid and mine and next_step.topic(name) in order]
    return [n for _rank, n in sorted(packs)[:3]]


def after_first_sale(aid, title, db_path=None, now=None):
    """Put the sold pack and its neighbours at the front of the shelf. Returns the neighbours. Never stops a sale message."""
    try:
        found = more_like(aid, title, db_path, now)
        auto.put(FRONT, [aid] + found, db_path)
        return found
    except Exception:
        return []
