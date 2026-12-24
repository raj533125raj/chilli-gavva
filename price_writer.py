"""U6-B-2: changes a price on the store, only after the owner's yes on /prices, and takes it back with /prices undo.

Same rules as every other store change: Autolist ON and robot not paused, the shared ledger (3 products a day, one changed today
first), a reservation row before sending, never an unclear write twice, read back after it. Extra rules for a price:
  * never below the owner's own lowest price (checked again right before sending);
  * a higher price only when the file the advice was made for is really live (name and size are compared);
  * a price the owner changed by hand on the store is his: the robot leaves it alone;
  * a bundle always stays cheaper than its parts as they are on the store at that moment.
"""
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import quote

import gumroad_autolist as auto
import listing_repairs as repairs
import price_advice
import store_write
from gumroad_api import APIError, has_file
from listing_audit import image_urls

OPEN = ('yes', 'undo', 'sent', 'unsent')


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS price_changes (aid INTEGER PRIMARY KEY, product_id TEXT, old INTEGER, new INTEGER, '
                 'state TEXT, day TEXT, reported INTEGER NOT NULL DEFAULT 0)')
    return conn


def rows(db_path=None):
    with connect(db_path) as conn:
        return {r[0]: dict(product_id=r[1], old=r[2], new=r[3], state=r[4], day=r[5], reported=r[6])
                for r in conn.execute('SELECT aid,product_id,old,new,state,day,reported FROM price_changes')}


def _state(aid, state, db_path, now=None):
    with connect(db_path) as conn:
        conn.execute('UPDATE price_changes SET state=?,day=?,reported=0 WHERE aid=?', (state, auto.local_day(now), aid))


def say_yes(shown, db_path=None, now=None):
    """The owner's yes counts for exactly the rows he saw: {aid: [today, want]}. Returns how many wait for the robot."""
    floor, count = price_advice.floor_cents(db_path), 0
    products = {aid: pid for aid, pid, _t in store_write.targets(db_path)}
    old = rows(db_path)
    with connect(db_path) as conn:
        for aid, (today, want) in shown.items():
            aid = int(aid)
            if aid not in products or want < floor or want == today or (old.get(aid) or {}).get('state') in ('sent', 'unsent', 'undo'):
                continue
            conn.execute("INSERT OR REPLACE INTO price_changes VALUES(?,?,?,?,'yes',?,0)", (aid, products[aid], today, want, auto.local_day(now)))
            count += 1
    return count


def undo(db_path=None, now=None):
    """Everything back: what was not sent yet is forgotten, what is live gets its earlier price again. Returns (forgotten, going back)."""
    with connect(db_path) as conn:
        gone = conn.execute("DELETE FROM price_changes WHERE state='yes'").rowcount
        back = conn.execute("UPDATE price_changes SET state='undo',day=? WHERE state IN ('live','sent')", (auto.local_day(now),)).rowcount
    return gone, back


def _new_file_live(aid, product, db_path, products_dir):
    folder = price_advice._folder(aid, db_path, products_dir)
    return bool(folder) and has_file(product, 'product.zip', (Path(folder) / 'product.zip').stat().st_size)


def _remember(aid, cents, db_path, products_dir):
    """The private price file beside the pack follows the store, so a bundle is counted from the real price."""
    import design_review
    folder = design_review.pack_folder(aid, products_dir)
    path = Path(folder) / 'listing-profile.private.json' if folder else None
    if path is None or path.is_symlink() or not path.is_file():
        return
    data = json.loads(path.read_text())
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(dict(data, price_cents=cents), sort_keys=True))
    os.replace(temporary, path)


def _send(client, product, cents, db_path, now):
    """'done' | 'full' | 'unclear'. The expected row holds the NEW price, so the daily read-back can settle a lost answer."""
    pid, day = str(product['id']), auto.local_day(now)
    expected = dict(before=dict(repairs.invariant(product), price=cents), fields={}, covers=len(image_urls(product)), thumbnail=False)
    key = pid + ':price:' + day + ':' + hashlib.sha256(json.dumps(expected, sort_keys=True).encode()).hexdigest()
    with repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = repairs.used_products(conn, day)
        if pid not in used and len(used) >= store_write.DAILY:
            return 'full'
        if conn.execute("SELECT 1 FROM listing_repairs WHERE key=? OR state='reserved'", (key,)).fetchone():
            return 'unclear'
        conn.execute('INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                     (key, pid, day, 'reserved', json.dumps(expected)))
    try:
        client._request('PUT', '/products/' + quote(pid, safe=''), {'price': cents}, retry=False)
        actual = client.get_product(pid)
    except APIError:
        return 'unclear'
    if repairs.invariant(actual) != expected['before']:
        return 'unclear'
    with repairs.connect(db_path) as conn:
        conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
    return 'done'


def _bundle_parts(aid, client, db_path):
    """What the single packs of this bundle cost on the store now; None when it is no bundle."""
    import gumroad_bundles
    row = next((r for r in gumroad_bundles.rows(db_path) if r['aid'] == aid), None)
    if row is None:
        return None
    pids = {a: p for a, p, _t in store_write.targets(db_path)}
    return sum(int(client.get_product(pids[m])['price']) for m in row['members'])


def run(db_path=None, now=None, client=None, products_dir=None):
    """Once per robot run. Returns the pack numbers whose price changed now."""
    import gumroad_bundles
    todo = {aid: r for aid, r in rows(db_path).items() if r['state'] in OPEN}
    if not todo or not repairs.allowed(db_path):
        return []
    client = client or store_write.client_for(db_path)
    if client is None:
        return []
    done, bundles = [], {r['aid'] for r in gumroad_bundles.rows(db_path)}
    # Down before up is not needed; a bundle comes after its single packs.
    for aid, row in sorted(todo.items(), key=lambda r: (r[0] in bundles, r[0])):
        back = row['state'] in ('undo', 'unsent')
        start, goal = (row['new'], row['old']) if back else (row['old'], row['new'])
        try:
            product = client.get_product(row['product_id'])
            price = product.get('price')
            if price == goal:                              # already there (an earlier answer was lost, or the owner did it)
                _state(aid, 'undone' if back else 'live', db_path, now)
                _remember(aid, goal, db_path, products_dir)
                continue
            if row['state'] in ('sent', 'unsent'):         # sent once, not seen: never a second time by itself
                if not store_write.waiting(db_path):
                    _state(aid, 'owner', db_path, now)
                continue
            if price != start:
                _state(aid, 'owner', db_path, now)         # the owner's own hand price stays
                continue
            if store_write.waiting(db_path):
                break
            if goal < price_advice.floor_cents(db_path) and not back:
                _state(aid, 'owner', db_path, now)
                continue
            if aid in bundles:
                if goal >= _bundle_parts(aid, client, db_path):
                    continue                               # the parts are not at their new price yet: wait
            elif goal > start and not back and not _new_file_live(aid, product, db_path, products_dir):
                continue                                   # the bigger file is not live yet: the price waits too
            if (rows(db_path).get(aid) or {}).get('state') != row['state']:
                continue                                   # the owner said undo while we were reading
            _state(aid, 'unsent' if back else 'sent', db_path, now)
            result = _send(client, product, goal, db_path, now)
        except store_write.ERRORS:
            break
        if result == 'full':
            _state(aid, row['state'], db_path, now)
            break
        if result != 'done':
            break
        _state(aid, 'undone' if back else 'live', db_path, now)
        _remember(aid, goal, db_path, products_dir)
        done.append(aid)
    return done


def evening_line(db_path=None, now=None):
    """No amounts: the evening card is not private-marked."""
    fresh = [aid for aid, r in rows(db_path).items() if r['state'] in ('live', 'undone', 'owner') and not r['reported']]
    waiting = sum(r['state'] in ('yes', 'undo') for r in rows(db_path).values())
    return f'Prices: {len(fresh)} products marchanu' + (f', inka {waiting}' if waiting else '') + ' (/prices)' if fresh else ''


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE price_changes SET reported=1 WHERE state IN ('live','undone','owner')")
