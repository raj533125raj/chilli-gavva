"""T5-K-1: how often our own robot opens our product pages, so the owner's visit number is not our own checks.

note()       every robot read of a product address: 'page' (the real page) or 'json' (the store's small public data address)
json_url()   the data address of a product page: enough for name, text, links, pictures and "is it published"
real()       (lowest, highest) likely visits by people for a view count

Gumroad's public code (read 23 Dec 2026) counts a view in a separate browser step, not when the page or the .json address is
only read. That is not proven for our shop, so both ends are shown until a week of numbers settles it.
"""
import re
from urllib.parse import urlsplit, urlunsplit

import gumroad_autolist as auto

PRODUCT = re.compile(r'^/l/[^/]+?(\.json)?/?$')


def json_url(url):
    """'' when the address is not one of a store product."""
    parts = urlsplit(str(url or ''))
    host = (parts.hostname or '').lower()
    if parts.scheme != 'https' or not (host == 'gumroad.com' or host.endswith('.gumroad.com')) or not PRODUCT.match(parts.path):
        return ''
    path = parts.path.rstrip('/')
    return urlunsplit((parts.scheme, parts.netloc, path if path.endswith('.json') else path + '.json', '', ''))


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS robot_visits (day TEXT NOT NULL, module TEXT NOT NULL, kind TEXT NOT NULL, '
                 'count INTEGER NOT NULL, PRIMARY KEY(day,module,kind))')
    return conn


def note(url, module, db_path=None, now=None):
    """Count one read. Never stops the caller."""
    if not json_url(url):
        return
    kind = 'json' if urlsplit(url).path.rstrip('/').endswith('.json') else 'page'
    try:
        with connect(db_path) as conn:
            conn.execute('INSERT INTO robot_visits VALUES(?,?,?,1) ON CONFLICT(day,module,kind) DO UPDATE SET count=count+1',
                         (auto.local_day(now), str(module), kind))
    except Exception:
        pass


def counts(since, until, db_path=None):
    """{'page': n, 'json': n}, or None when nothing was ever counted (then nothing is claimed)."""
    with connect(db_path) as conn:
        if not conn.execute('SELECT 1 FROM robot_visits WHERE day<=? LIMIT 1', (until,)).fetchone():
            return None
        rows = dict(conn.execute('SELECT kind,SUM(count) FROM robot_visits WHERE day>=? AND day<=? GROUP BY kind', (since, until)))
    return {'page': int(rows.get('page') or 0), 'json': int(rows.get('json') or 0)}


def real(views, since, until, db_path=None):
    """(lowest, highest, robot page reads) or None when the robot's own reads are not known."""
    own = counts(since, until, db_path)
    return None if own is None or views is None else (max(0, views - own['page']), views, own['page'])


def words(views, since, until, db_path=None):
    """'~40-60 real visits (robot 20 sarlu chusindi)': views the store counted, less the robot's own page reads."""
    row = real(views, since, until, db_path)
    if row is None:
        return ''
    low, high, own = row
    return f"~{low if low == high else f'{low}-{high}'} real visits (robot {own} sarlu chusindi)"
