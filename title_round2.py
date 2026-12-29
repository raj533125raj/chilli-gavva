"""Q2-C-1: title tournament round 2 on the LIVE store, judged by REAL views.

For a live product whose title already tells the truth, one challenger title (the next gated option from
title_options.json, never the current one) runs for TRIAL_DAYS. It is compared with the 7 days before it on
views per day (Gumroad's own running view count, saved daily in pack_numbers; never guessed) and sales:
  win   challenger views/day >= old views/day and sales not lower  -> the challenger stays
  lose  anything else                                              -> the OLD title is written back
  wait  views unknown at the end of the trial: up to WAIT_DAYS more; still unknown -> old title back (no proof)
A product is never entered without known views before the trial (no numbers = no tournament).
Every challenger passes: title_options gate (true words, <= 60, no padding / safety words, not too close to
another live title), the truth gate (listing_truth.check with the live description) and no keyword stuffing.
Writes: name only, the shared 3-a-day cap (listing_repairs ledger), the owner's autolist switch, read-back;
price, files, link and publish state never change. Results are private (table title_round2).
"""
import datetime as dt
import re
import sqlite3

import guardrails
import gumroad_autolist as auto
from gumroad_api import APIError

TRIAL_DAYS = 7
BEFORE_DAYS = 7
WAIT_DAYS = 7
MIN_VIEWS = 20          # real views in the 7 days before: fewer -> too few to compare, no trial
QUIET_DAYS = 14         # no round 2 within 14 days of any other title change
MAX_WORDS = 9
SMALL = {'a', 'an', 'and', 'for', 'of', 'the', 'to', 'with', 'in', 'on', '&', 'by'}


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS title_round2 (product_id TEXT PRIMARY KEY, aid INTEGER, start_day TEXT, '
                 'old_title TEXT, challenger TEXT, state TEXT, before_vpd REAL, after_vpd REAL, before_sales INTEGER, '
                 'after_sales INTEGER, decided_day TEXT)')
    return conn


def stuffing(title):
    """Reasons a title is keyword stuffing ([] = fine): a content word twice, the same two-word phrase twice,
    more than MAX_WORDS words, or a list of keywords (3+ separators)."""
    words = [w.lower() for w in re.findall(r"[A-Za-z0-9][\w'-]*", str(title or ''))]
    content = [w for w in words if w not in SMALL]
    out = []
    repeated = sorted({w for w in content if content.count(w) > 1})
    if repeated:
        out.append('word repeated: ' + ', '.join(repeated))
    pairs = [' '.join(content[i:i + 2]) for i in range(len(content) - 1)]
    if any(pairs.count(p) > 1 for p in pairs):
        out.append('phrase repeated')
    if len(words) > MAX_WORDS:
        out.append(f'more than {MAX_WORDS} words')
    if len(re.findall(r'[,|/;]|\s-\s', str(title or ''))) >= 3:
        out.append('keyword list')
    return out


def challenger(aid, product, folder, live=()):
    """The first title option that is not the current title and passes every gate ('' = none)."""
    import file_facts
    import listing_truth
    import title_options
    import zipfile
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return ''
    facts['delivered'] = file_facts.delivered(product)
    current = str(product.get('name') or '')
    peers = [p for p in live if str(p.get('id')) != str(product.get('id'))]
    taken = [p.get('name', '') for p in peers]
    for title in title_options.options(aid):
        if title.casefold() == current.casefold() or stuffing(title):
            continue
        if title_options.reasons(title, facts, taken):
            continue
        if listing_truth.check(title, str(product.get('description') or ''), facts, peers, facts['delivered']):
            continue
        return title
    return ''


def _views(aid, db_path):
    """[(day, running view total)] known values, oldest first."""
    from marketing import pack_numbers
    with auto.connect(db_path) as conn:
        pack_numbers.schema(conn)
        return [(d, int(v)) for d, v in conn.execute(
            'SELECT day, views FROM pack_numbers WHERE aid=? AND views IS NOT NULL ORDER BY day', (aid,))]


def views_per_day(aid, start, end, db_path=None):
    """Real views per day between two days, from the two known totals closest inside [start, end]; None unknown."""
    inside = [(d, v) for d, v in _views(aid, db_path) if start <= d <= end]
    if len(inside) < 2:
        return None
    (d0, v0), (d1, v1) = inside[0], inside[-1]
    days = (dt.date.fromisoformat(d1) - dt.date.fromisoformat(d0)).days
    if days < 3 or v1 < v0:
        return None
    return (v1 - v0) / days


def _sales(aid, start, end, db_path=None):
    import gumroad_sales
    return sum(int(r['sales'] or 0) for r in gumroad_sales.counts(db_path) if r['id'] == aid and start <= r['day'] <= end)


def _shift(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def _recently_retitled(pid, day, db_path):
    import gumroad_retitle
    with gumroad_retitle.connect(db_path) as conn:
        row = conn.execute('SELECT day FROM listing_retitles WHERE product_id=?', (str(pid),)).fetchone()
    return bool(row and row[0] and row[0] > _shift(day, -QUIET_DAYS))


def _write(client, product, title, db_path, now, aid, reason):
    """One guarded name write: shared cap slot, switch, read-back. Returns the read-back product or None."""
    import listing_repairs
    day = auto.local_day(now)
    pid = str(product['id'])
    with listing_repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = listing_repairs.used_products(conn, day)
        if pid not in used and len(used) >= 3:
            return None
        conn.execute('INSERT OR REPLACE INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                     (f'round2:{pid}:{day}', pid, day, 'reserved', listing_repairs.expect(product, {'name': title})))
    if not listing_repairs.allowed(db_path):
        return None
    before = listing_repairs.invariant(product)
    client.update_listing(pid, name=title)
    actual = client.get_product(pid)
    if actual.get('name') != title or listing_repairs.invariant(actual) != before:
        return None
    with listing_repairs.connect(db_path) as conn:
        conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (f'round2:{pid}:{day}',))
    listing_repairs.save_fix(product, {'name': title}, [reason], db_path, now)
    listing_repairs.after_rename(aid, product, title, actual, db_path, now)
    product.update(actual)
    return actual


def decide(row, db_path=None, now=None):
    """'win' / 'lose' / 'wait' for a running trial, with (before_vpd, after_vpd, before_sales, after_sales)."""
    day = auto.local_day(now)
    start = row['start_day']
    end = _shift(start, TRIAL_DAYS)
    if day < end:
        return 'running', None
    before = views_per_day(row['aid'], _shift(start, -BEFORE_DAYS), start, db_path)
    after = views_per_day(row['aid'], start, end, db_path) or (
        views_per_day(row['aid'], start, min(day, _shift(end, WAIT_DAYS)), db_path) if day > end else None)
    sales = (_sales(row['aid'], _shift(start, -BEFORE_DAYS), _shift(start, -1), db_path),
             _sales(row['aid'], start, _shift(end, -1), db_path))
    if before is None or after is None:
        return ('lose' if day >= _shift(end, WAIT_DAYS) else 'wait'), (before, after) + sales
    won = after >= before and sales[1] >= sales[0]
    return ('win' if won else 'lose'), (before, after) + sales


def run(client, live, db_path=None, products_dir=None, now=None):
    """Decide running trials (losers get their old title back), then start new trials within the shared cap.
    Returns [(product id, 'start' | 'win' | 'lose')]."""
    import listing_repairs
    import listing_truth
    import file_facts
    import zipfile
    if not listing_repairs.allowed(db_path):
        return []
    day = auto.local_day(now)
    by_id = {str(p.get('id')): p for p in live}
    out = []
    with connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        running = [dict(r) for r in conn.execute("SELECT * FROM title_round2 WHERE state IN ('running','wait')")]
    for row in running:
        product = by_id.get(row['product_id'])
        if product is None:
            continue
        verdict, numbers = decide(row, db_path, now)
        if verdict == 'running':
            continue
        if verdict == 'wait':
            with connect(db_path) as conn:
                conn.execute("UPDATE title_round2 SET state='wait' WHERE product_id=?", (row['product_id'],))
            continue
        state = 'won'
        if verdict == 'lose':
            if str(product.get('name') or '') != row['challenger']:
                state = 'lost'                  # someone (the owner) renamed it meanwhile: never overwrite that
            else:
                try:
                    if _write(client, product, row['old_title'], db_path, now, row['aid'],
                              'round 2: challenger had fewer real views') is None:
                        continue                # cap or switch: tomorrow
                except (APIError, OSError, ValueError, KeyError, sqlite3.Error):
                    continue
                state = 'reverted'
        with connect(db_path) as conn:
            conn.execute('UPDATE title_round2 SET state=?, before_vpd=?, after_vpd=?, before_sales=?, after_sales=?, '
                         'decided_day=? WHERE product_id=?', (state, *(numbers or (None,) * 4), day, row['product_id']))
        out.append((row['product_id'], 'win' if state == 'won' else 'lose'))
    with connect(db_path) as conn:
        entered = {r[0] for r in conn.execute('SELECT product_id FROM title_round2')}
    products = auto.selltest.products_root(products_dir)
    for product in listing_repairs.store_page_first(list(live), db_path):
        pid = str(product.get('id'))
        if pid in entered or product.get('published') not in (True, 'true') or _recently_retitled(pid, day, db_path):
            continue
        folder = __import__('listing_audit').local_pack(product, db_path, products)
        aid = listing_repairs._aid(folder) if folder is not None else None
        if aid is None:
            continue
        before = views_per_day(aid, _shift(day, -BEFORE_DAYS), day, db_path)
        known = [v for d, v in _views(aid, db_path) if d >= _shift(day, -BEFORE_DAYS)]
        if before is None or len(known) < 2 or known[-1] - known[0] < MIN_VIEWS:
            continue                            # no real numbers: no tournament
        try:
            facts = file_facts.read(folder)
            facts['delivered'] = file_facts.delivered(product)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            continue
        peers = [p for p in live if str(p.get('id')) != pid]
        if listing_truth.check(str(product.get('name') or ''), str(product.get('description') or ''), facts, peers,
                               facts['delivered']):
            continue                            # an untrue listing is the repair queue's job first
        title = challenger(aid, product, folder, live)
        if not title:
            continue
        old = str(product.get('name') or '')
        try:
            if _write(client, product, title, db_path, now, aid, 'round 2 challenger') is None:
                break                           # cap reached (or switch off): the rest waits
        except (APIError, OSError, ValueError, KeyError, sqlite3.Error):
            break
        with connect(db_path) as conn:
            conn.execute("INSERT INTO title_round2(product_id,aid,start_day,old_title,challenger,state) "
                         "VALUES(?,?,?,?,?,'running')", (pid, aid, day, old, title))
        out.append((pid, 'start'))
    return out


def report(db_path=None):
    """Private rows for the lead / owner /fixes: product, old, challenger, state, views per day before/after."""
    with connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute('SELECT * FROM title_round2 ORDER BY start_day, product_id')]
