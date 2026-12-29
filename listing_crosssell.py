"""Q2-D-1: one "Goes well with" line on each live listing, pointing to a REAL live product or bundle that buyers can
see on the store page today.

Target (only products the latest public store check, at most CHECK_DAYS old, shows on the store page; published,
not deleted, not a free sample, not the product itself):
  1. a visible bundle that holds this product (its page lists this product's link),
  2. else the visible product with the most shared topic words in the title (ties: lower id),
  3. a bundle never points to one of its own members.
No fresh public check -> nothing is added (never a guess). A line whose target became hidden, unlisted or deleted
is removed (or moved to a visible target). Exactly ONE line per listing. Buyer-facing English, no price, no promise.
Writes: description only, the shared 3-a-day cap (listing_repairs ledger), switch, read-back; the truth gate
reads the page WITHOUT this line (it describes another product), and truth repairs keep it.
"""
import datetime as dt
import html
import re
import sqlite3

import gumroad_autolist as auto
from gumroad_api import APIError

CHECK_DAYS = 3
LINE_RX = re.compile(r'\s*<p>\s*Goes well with:.*?</p>', re.S | re.I)
GENERIC = {'spreadsheet', 'template', 'tracker', 'planner', 'printable', 'pdf', 'excel', 'log', 'sheet', 'kit',
           'pack', 'packs', 'bundle', 'one', 'download', 'in', 'for', 'and', 'with', 'the', 'a', 'an', 'of', 'to'}
LINK_RX = re.compile(r'href="([^"]+)"')


def strip(description):
    return LINE_RX.sub('', str(description or ''))


def current(description):
    """(url, title) of the existing line, or None."""
    match = LINE_RX.search(str(description or ''))
    if not match:
        return None
    link = LINK_RX.search(match.group(0))
    title = re.sub(r'<[^>]+>', '', match.group(0)).split(':', 1)[-1].strip()
    return (html.unescape(link.group(1)) if link else '', html.unescape(title))


def line(target):
    url = str(target.get('short_url') or target.get('url') or '')
    return ('<p>Goes well with: <a href="' + html.escape(url, quote=True) + '">' + html.escape(str(target['name']))
            + '</a></p>')


def visible_ids(db_path=None, now=None):
    """Product ids the latest public store check shows on the store page; None = no check in the last CHECK_DAYS."""
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    day = str(saved.get('day') or '')
    if 'api' not in saved or not day:
        return None
    today = dt.date.fromisoformat(auto.local_day(now))
    try:
        if (today - dt.date.fromisoformat(day)).days > CHECK_DAYS:
            return None
    except ValueError:
        return None
    return {'hidden': {str(h.get('id')) for h in saved.get('hidden') or []}}


def _url(product):
    return str(product.get('short_url') or product.get('url') or '')


def _code(url):
    found = re.search(r'/l/([A-Za-z0-9_-]+)', str(url or ''))
    return found.group(1) if found else ''


def members(bundle):
    """Link codes a bundle page lists as its items."""
    text = html.unescape(strip(bundle.get('description')))
    return {_code(u) for u in re.findall(r'https://[^\s<"\']+/l/[A-Za-z0-9_-]+', text) if _code(u)} - {
        c for c in map(_code, re.findall(r'https://[^\s<"\']+', text)) if c.endswith('-sample')}


def is_bundle(product):
    return bool(members(product)) and bool(re.search(r'(?i)\bbundle\b', str(product.get('name') or '')))


def _words(name):
    return {w for w in re.findall(r'[a-z0-9]+', str(name or '').lower()) if w not in GENERIC}


KINDS = {'spreadsheet', 'spreadsheets', 'planner', 'printable', 'pdf', 'tracker', 'trackers', 'template'}


def _kinds(name):
    words = set(re.findall(r'[a-z]+', str(name or '').lower()))
    return {w.rstrip('s') for w in words & KINDS}


def pool(live, seen, db_path=None):
    """Products a buyer can open from the store page today."""
    out = []
    for p in live:
        pid = str(p.get('id'))
        if (p.get('published') not in (True, 'true') or p.get('deleted') or pid in seen['hidden']
                or not _url(p).startswith('https://') or str(p.get('name') or '').lower().startswith('free sample')):
            continue
        if _code(_url(p)).endswith('-sample'):
            continue
        out.append(p)
    return out


def pick(product, live, seen, db_path=None):
    """The one target for this product's line, or None."""
    pid = str(product.get('id'))
    code = _code(_url(product))
    own = members(product) if is_bundle(product) else set()
    choices = [p for p in pool(live, seen, db_path) if str(p.get('id')) != pid and _code(_url(p)) not in own]
    holders = [p for p in choices if is_bundle(p) and code in members(p)]
    if holders:
        return sorted(holders, key=lambda p: str(p.get('id')))[0]
    words = _words(product.get('name'))
    scored = [(len(words & _words(p.get('name'))), p) for p in choices]
    scored = [(n, p) for n, p in scored if n > 0]
    if not scored:   # no shared topic word: a visible bundle of the same product type ('spreadsheet', 'planner' ...)
        by_code = {_code(_url(p)): p for p in live}
        def kinds_of(item):   # a bundle's type words come from its title and its member products' titles
            found = _kinds(item.get('name'))
            for code in members(item) if is_bundle(item) else ():
                found |= _kinds((by_code.get(code) or {}).get('name'))
            return found
        kinds = kinds_of(product)
        same = [p for p in choices if is_bundle(p) and kinds & kinds_of(p)]
        return sorted(same, key=lambda p: str(p.get('id')))[0] if same else None
    best = max(n for n, _p in scored)
    return sorted((p for n, p in scored if n == best), key=lambda p: str(p.get('id')))[0]


def wanted(product, live, seen, db_path=None):
    """The description this product should have (its own text + at most one line)."""
    base = strip(product.get('description')).rstrip()
    target = pick(product, live, seen, db_path)
    return (base + '\n' + line(target)) if target else base, target


def run(client, live, db_path=None, products_dir=None, now=None):
    """Add / move / remove the line where it differs; guarded writes. Returns changed product ids."""
    import listing_repairs
    if not listing_repairs.allowed(db_path):
        return []
    seen = visible_ids(db_path, now)
    if seen is None:
        return []
    day = auto.local_day(now)
    changed = []
    for product in listing_repairs.store_page_first(list(live), db_path):
        if product.get('published') not in (True, 'true') or product.get('deleted'):
            continue
        pid = str(product['id'])
        description, _target = wanted(product, live, seen, db_path)
        if description == str(product.get('description') or ''):
            continue
        try:
            with listing_repairs.connect(db_path) as conn:
                conn.execute('BEGIN IMMEDIATE')
                used = listing_repairs.used_products(conn, day)
                if pid not in used and len(used) >= 3:
                    break
                conn.execute('INSERT OR REPLACE INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                             (f'crosssell:{pid}:{day}', pid, day, 'reserved', listing_repairs.expect(product, {'description': description})))
            if not listing_repairs.allowed(db_path):
                break
            before = listing_repairs.invariant(product)
            client.update_listing(pid, description=description)
            actual = client.get_product(pid)
            if actual.get('description') != description or listing_repairs.invariant(actual) != before:
                break
            with listing_repairs.connect(db_path) as conn:
                conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (f'crosssell:{pid}:{day}',))
            product.update(actual)
            changed.append(pid)
        except (APIError, OSError, ValueError, KeyError, sqlite3.Error):
            break
    return changed
