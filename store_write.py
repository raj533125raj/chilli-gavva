"""T5: one guarded change of one live product that listing_repairs does not make itself (receipt words, refund days).

Same rules as every other store change: Autolist ON and robot not paused, the shared ledger (at most 3 different products
a day, a product already changed today first), reserve before sending, never repeat an unclear write, read back after it.
"""
import hashlib
import json
import sqlite3

import gumroad_autolist as auto
import listing_repairs as repairs
from gumroad_api import APIError
from listing_audit import image_urls
import shop_plug

DAILY = 3


def client_for(db_path=None):
    """The real store client, or None (no token, or an offline test run)."""
    if auto.guardrails._TEST_DATABASE is not None or not auto.configured_token() or not auto.get('probe', {}, db_path).get('ok'):
        return None
    return auto.Client(auto.configured_token())


def targets(db_path=None, now=None):
    """Listed PAID products [(aid, product id, title)]; the ones already changed today come first."""
    import gumroad_samples
    samples = {r['aid'] for r in gumroad_samples.rows(db_path)}
    with repairs.connect(db_path) as conn:
        used = repairs.used_products(conn, auto.local_day(now))
    rows = [(aid, str(r['product_id']), str(r.get('title') or '')) for aid, r in sorted(auto.records(db_path).items())
            if r.get('state') == 'listed' and r.get('product_id') and aid not in samples]
    import money_count
    busy = money_count.busiest(db_path, now)                 # Y6-G-1: then the pages people open most
    return sorted(rows, key=lambda r: (r[1] not in used, money_count.turn(r[0], busy)))


def waiting(db_path=None):
    """True while any earlier store write is still unconfirmed: nothing new is written then."""
    with repairs.connect(db_path) as conn:
        return bool(conn.execute("SELECT 1 FROM listing_repairs WHERE state='reserved'").fetchone())


def change(client, product, send, same, seen=None, db_path=None, now=None):
    """Send {field: value} to one product. same(product) says whether the live product already has it.
    seen: the fields a later GET shows unchanged in name (the ledger can confirm them after a crash).
    Returns 'done' | 'same' | 'full' (today's 3 products are used) | 'off' | 'unclear'."""
    pid = str(product['id'])
    if same(product):
        return 'same'
    if not repairs.allowed(db_path):
        return 'off'
    expected = dict(before=repairs.invariant(product), fields=dict(seen or {}), covers=len(image_urls(product)), thumbnail=False)
    day = auto.local_day(now)
    key = pid + ':t5:' + day + ':' + hashlib.sha256(json.dumps([expected, send], sort_keys=True).encode()).hexdigest()
    with repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = repairs.used_products(conn, day)
        if pid not in used and len(used) >= DAILY:
            return 'full'
        if conn.execute("SELECT 1 FROM listing_repairs WHERE key=? OR state='reserved'", (key,)).fetchone():
            return 'unclear'
        conn.execute('INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                     (key, pid, day, 'reserved', json.dumps(expected)))
    try:
        shop_plug.do(client, 'set_fields', pid, dict(send))
        actual = client.get_product(pid)
    except APIError:
        return 'unclear'
    if repairs.invariant(actual) != expected['before'] or not same(actual):
        return 'unclear'
    with repairs.connect(db_path) as conn:
        conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
    product.update(actual)
    return 'done'


ERRORS = (APIError, OSError, ValueError, KeyError, sqlite3.Error)
