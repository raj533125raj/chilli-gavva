"""Private attribution from official sales fields; never infer a missing referrer."""
import datetime as dt
import json
import sqlite3
from urllib.parse import parse_qs, urlsplit

ALIASES = {'site': 'site', 'pins': 'pins', 'pinterest': 'pins', 'channel': 'channel', 'telegram': 'channel',
           'video': 'video', 'youtube': 'video', 'community': 'community', 'sample': 'sample', 'pack': 'pack'}   # P2-F-1; U6-D-1: the next-pack line in a paid file
UTM_FIELDS = ('utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content')


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS sale_sources(sale_id TEXT PRIMARY KEY, ledger_id INTEGER NOT NULL, '
                 'source TEXT NOT NULL, evidence TEXT NOT NULL, real INTEGER NOT NULL, queued INTEGER NOT NULL DEFAULT 0)')


def source_of(sale, site_base=''):
    params = sale.get('url_params') if isinstance(sale.get('url_params'), dict) else {}
    referrer = sale.get('referrer') if isinstance(sale.get('referrer'), str) else ''
    try:
        parts = urlsplit(referrer if '://' in referrer else 'https://' + referrer)
        query_source = (parse_qs(parts.query).get('utm_source') or [''])[0]
    except ValueError:
        parts, query_source = urlsplit(''), ''
    for value in (sale.get('utm_source'), params.get('utm_source'), query_source):
        if isinstance(value, str) and value.strip().lower() in ALIASES:
            return ALIASES[value.strip().lower()]
    host = (parts.hostname or '').lower()
    def domain(name): return host == name or host.endswith('.' + name)
    if domain('pinterest.com') or domain('pin.it'): return 'pins'
    if domain('t.me') or domain('telegram.me') or domain('telegram.org'): return 'channel'
    if domain('youtube.com') or domain('youtu.be'): return 'video'
    if any(domain(name) for name in ('reddit.com', 'quora.com', 'facebook.com')): return 'community'
    try:
        base = urlsplit(site_base)
        if host and base.hostname and host == base.hostname.lower() and parts.path.startswith(base.path.rstrip('/') or '/'):
            return 'site'
    except ValueError:
        pass
    if referrer.strip().lower() == 'direct': return 'direct'
    return 'unknown'


def _mark_buyer(conn, sale_id, sale):
    """U6-I-1: a private mark, so a second order of the same buyer can be counted. No name, address or buyer number is kept."""
    import hashlib
    import secrets
    who = str(sale.get('purchaser_id') or sale.get('email') or sale.get('purchase_email') or '').strip().lower()
    if not who:
        return
    conn.execute('CREATE TABLE IF NOT EXISTS sale_buyers(sale_id TEXT PRIMARY KEY, buyer TEXT NOT NULL, order_mark TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS sale_buyer_salt(one INTEGER PRIMARY KEY CHECK(one=1), salt TEXT NOT NULL)')
    conn.execute('INSERT OR IGNORE INTO sale_buyer_salt VALUES(1,?)', (secrets.token_hex(16),))
    salt = conn.execute('SELECT salt FROM sale_buyer_salt').fetchone()[0]
    mark = lambda value: hashlib.sha256((salt + value).encode()).hexdigest()[:24]
    conn.execute('INSERT OR IGNORE INTO sale_buyers VALUES(?,?,?)', (sale_id, mark(who), mark(str(sale.get('order_id') or sale_id))))


def record(conn, sale_id, ledger_id, sale, site_base=''):
    schema(conn)
    fields = {k: sale[k][:2048] for k in ('referrer',) + UTM_FIELDS if isinstance(sale.get(k), str)}
    params = sale.get('url_params')
    if isinstance(params, dict):
        fields['url_params'] = {k: params[k][:256] for k in UTM_FIELDS if isinstance(params.get(k), str)}
    if type(sale.get('quantity')) is int and sale['quantity'] > 1:
        fields['quantity'] = sale['quantity']
    code = sale.get('offer_code')                                # Y6-A: which code brought this sale (counted, never public)
    code = (code.get('code') or code.get('name')) if isinstance(code, dict) else code
    if isinstance(code, str) and code.strip():
        fields['offer_code'] = code.strip()[:60]
    price = sale.get('price')
    # Lead fix (push132): a sale with NO price field still counts (amount unknown); only an explicit $0 price or a
    # test/unpaid/gift flag makes it not a real sale. Otherwise a missing field would silently hide real sales.
    known_free = type(price) is int and price <= 0
    real = int(not known_free and (price is None or type(price) is int) and sale.get('paid') is not False
               and not sale.get('test') and not sale.get('is_test') and not sale.get('is_gift_receiver_purchase'))
    old = conn.execute('SELECT source,evidence,real FROM sale_sources WHERE sale_id=?', (sale_id,)).fetchone()
    source = source_of(fields, site_base)
    if old:
        previous = json.loads(old[1])
        previous.update(fields)
        fields = previous
        source = source_of(fields, site_base)
        if source == 'unknown' and old[0] != 'unknown': source = old[0]
        if (type(price) is not int and sale.get('paid') is not False and not sale.get('test')
                and not sale.get('is_test') and not sale.get('is_gift_receiver_purchase')):
            real = old[2]
    conn.execute('INSERT INTO sale_sources(sale_id,ledger_id,source,evidence,real) VALUES(?,?,?,?,?) '
                 'ON CONFLICT(sale_id) DO UPDATE SET source=excluded.source,evidence=excluded.evidence,real=excluded.real',
                 (sale_id, ledger_id, source, json.dumps(fields), real))
    _mark_buyer(conn, sale_id, sale)
    return source, real


def copies(evidence):
    try:
        return max(1, int(json.loads(evidence).get('quantity') or 1))
    except (ValueError, TypeError, AttributeError):
        return 1


def code_uses(name, db_path=None):
    """How many kept sales used this code."""
    import guardrails
    try:
        with guardrails.connect(db_path) as conn:
            rows = conn.execute('SELECT a.evidence FROM sale_sources a JOIN gumroad_sales g ON g.sale_id=a.sale_id WHERE g.active=1 AND a.real=1').fetchall()
        return sum(str(json.loads(e).get('offer_code') or '').upper() == str(name).upper() for (e,) in rows)
    except (sqlite3.Error, ValueError):
        return 0


def counts(db_path=None, now=None, days=7):
    import guardrails
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None: now = now.replace(tzinfo=dt.timezone.utc)
    try:
        with (db_path if isinstance(db_path, sqlite3.Connection) else guardrails.connect(db_path)) as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sale_sources'").fetchone(): return {}
            rows = conn.execute('SELECT a.source,s.ts,s.count FROM sale_sources a JOIN sales s ON s.id=a.ledger_id '
                                'WHERE a.real=1 AND s.count>0').fetchall()
        result = {}
        for source, raw, count in rows:
            stamp = dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
            if stamp.tzinfo is None: stamp = stamp.replace(tzinfo=dt.timezone.utc)
            if now - dt.timedelta(days=days) <= stamp <= now:
                result[source] = result.get(source, 0) + count
        return result
    except (ValueError, sqlite3.Error):
        return {}


def weekly_line(db_path=None, now=None):
    rows = counts(db_path, now)
    return 'Ekkada nunchi vachharu: ' + ', '.join(f'{k} {v}' for k, v in sorted(rows.items())) if rows else ''


def queue_evening(db_path=None, now=None):
    import guardrails
    import message_diet
    with guardrails.connect(db_path) as conn:
        schema(conn)
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sales'").fetchone():
            return 0
        rows = conn.execute('SELECT a.sale_id,a.source,s.pack_id FROM sale_sources a JOIN sales s ON s.id=a.ledger_id '
                            'WHERE a.queued=0 AND a.real=1 AND s.count>0 ORDER BY s.ts,a.sale_id').fetchall()
    for sale_id, source, pack in rows:
        message_diet.enqueue(f'Kotha sale ✅ — source: {source}; Pack #{pack}', db_path, now, group=message_diet.EVENING_ONLY)
        with guardrails.connect(db_path) as conn:
            conn.execute('UPDATE sale_sources SET queued=1 WHERE sale_id=?', (sale_id,))
    return len(rows)


def by_pack(db_path=None, aid=None, start=None, end=None):
    """Real sales of one pack inside an owner-day window, counted per attributed source ('unknown' when none)."""
    import guardrails
    from contextlib import closing
    if aid is None or not start or not end:
        return {}
    try:
        with closing(db_path if isinstance(db_path, sqlite3.Connection) else guardrails.connect(db_path)) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {'sale_sources', 'gumroad_sales'} <= tables:
                return {}
            rows = conn.execute('SELECT a.source, COUNT(*) FROM gumroad_sales g JOIN sale_sources a ON a.sale_id=g.sale_id '
                                'WHERE g.aid=? AND g.day>=? AND g.day<=? AND g.active=1 AND a.real=1 '
                                'GROUP BY a.source ORDER BY a.source', (aid, start, end)).fetchall()
    except sqlite3.Error:
        return {}
    return {source: int(count) for source, count in rows}
