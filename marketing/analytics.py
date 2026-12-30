"""CXLF-1: which channel brings buyers — a private table per channel per day (never money).

Sources (all free, official, no scraping):
  sales   Gumroad sales API: each new sale's `referrer` (when Gumroad gives one) is mapped to a channel:
          utm_source in the referrer wins, else the referring host (pinterest.*, t.me, youtube.com, our site,
          reddit/quora/facebook = community, mail hosts = email); anything else is 'other'.
  visits  Pinterest API outbound clicks of the Pins the robot posted (needs the owner's Pinterest token).
          Our site has no free visit counter, so site/telegram/youtube/community/email visits are 'unknown'
          (shown as no number) — never guessed.
Every link the team shares carries utm_source=site|pinterest|telegram|youtube|community|email.
"""
import datetime as dt
import json
import os
import re
from urllib.parse import parse_qs, urlsplit

import gumroad_autolist as auto

CHANNELS = ('site', 'pinterest', 'telegram', 'youtube', 'community', 'email', 'sample')   # Q3-H-1: + free sample
CUBE_OF = {'site': 'site_seo', 'pinterest': 'pinterest', 'telegram': 'telegram_channel', 'youtube': 'short_video',
           'community': 'community_drafts', 'email': 'email_followers'}
NAMES = {'site': 'Website', 'pinterest': 'Pinterest', 'telegram': 'Telegram channel', 'youtube': 'YouTube',
         'community': 'Community', 'email': 'Email', 'sample': 'Free sample'}
HOSTS = (('pinterest', r'(^|\.)pinterest\.[a-z.]+$|(^|\.)pin\.it$'), ('telegram', r'(^|\.)t\.me$|(^|\.)telegram\.(org|me)$'),
         ('youtube', r'(^|\.)youtube\.com$|(^|\.)youtu\.be$'),
         ('community', r'(^|\.)(reddit|quora|facebook)\.com$|(^|\.)fb\.com$'),
         ('email', r'(^|\.)(mail\.google|outlook\.live|mail\.yahoo)\.com$'))


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS sale_channels (sale_id TEXT PRIMARY KEY, aid INTEGER NOT NULL, day TEXT NOT NULL, '
                 'channel TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS channel_visits (day TEXT NOT NULL, channel TEXT NOT NULL, source TEXT NOT NULL, '
                 'visits INTEGER NOT NULL, PRIMARY KEY(day,channel,source))')


def channel_of(referrer, site_base=''):
    text = str(referrer or '').strip()
    if not text or text.lower() == 'direct':
        return 'direct'
    parts = urlsplit(text if '://' in text else 'https://' + text)
    source = (parse_qs(parts.query).get('utm_source') or [''])[0].lower()
    source = {'pins': 'pinterest', 'channel': 'telegram', 'video': 'youtube'}.get(source, source)   # B12-B utm.py names
    if source in CHANNELS:
        return source
    host = (parts.hostname or '').lower()
    base = urlsplit(site_base or '')
    if host and base.hostname and host == base.hostname.lower() and parts.path.startswith(base.path.rstrip('/') or '/'):
        return 'site'
    for channel, pattern in HOSTS:
        if re.search(pattern, host):
            return channel
    return 'other'


def record_sale(conn, sale_id, aid, day, referrer, site_base=''):
    """Called inside gumroad_sales' own transaction for each NEW sale."""
    schema(conn)
    conn.execute('INSERT OR IGNORE INTO sale_channels VALUES(?,?,?,?)', (str(sale_id), int(aid), day,
                                                                        channel_of(referrer, site_base)))


def pinterest_clicks(db_path=None, now=None, env=None, client=None, days=14, max_pins=20):
    """Outbound clicks per day of posted Pins (Pinterest analytics API). Returns days stored, 0 without a token."""
    import pinterest_api
    from gumroad_api import APIError
    env = os.environ if env is None else env
    token = env.get('PINTEREST_ACCESS_TOKEN', '').strip()
    if client is None and not token:
        return 0
    with auto.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='pinterest_posts'").fetchone():
            return 0
        pins = [r[0] for r in conn.execute("SELECT pin_id FROM pinterest_posts WHERE state='posted' AND pin_id IS NOT NULL "
                                           "ORDER BY day DESC LIMIT ?", (max_pins,))]
    if not pins:
        return 0
    client = client or pinterest_api.Client(token, '')
    end = dt.date.fromisoformat(auto.local_day(now))
    start = end - dt.timedelta(days=days - 1)
    per_day = {}
    for pin in pins:
        if not re.fullmatch(r'[0-9A-Za-z_-]{1,64}', str(pin)):
            continue
        try:
            result = client._request('GET', f'pins/{pin}/analytics?start_date={start}&end_date={end}'
                                            '&metric_types=OUTBOUND_CLICK')
        except APIError:
            return 0  # one refused call means scope/rate trouble: keep the old numbers, try again tomorrow
        for row in ((result.get('all') or {}).get('daily_metrics') or []):
            if not isinstance(row, dict) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(row.get('date', ''))):
                continue
            value = (row.get('metrics') or {}).get('OUTBOUND_CLICK')
            if isinstance(value, int) and value >= 0:
                per_day[row['date']] = per_day.get(row['date'], 0) + value
    with auto.connect(db_path) as conn:
        schema(conn)
        for day, clicks in per_day.items():
            conn.execute('INSERT OR REPLACE INTO channel_visits VALUES(?,?,?,?)', (day, 'pinterest', 'pinterest_api', clicks))
    return len(per_day)


def table(db_path=None, since=None, until=None):
    """{channel: {'visits': int or None (unknown), 'sales': int}} over [since, until] (owner days)."""
    result = {c: {'visits': None, 'sales': 0} for c in CHANNELS}
    with auto.connect(db_path) as conn:
        schema(conn)
        args = (since or '0000-00-00', until or '9999-12-31')
        for channel, visits in conn.execute('SELECT channel,SUM(visits) FROM channel_visits WHERE day>=? AND day<=? '
                                            'GROUP BY channel', args):
            result.setdefault(channel, {'visits': None, 'sales': 0})['visits'] = int(visits or 0)
        has_sales = conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone()
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        # Y6-E: free samples, free downloads, tests and gifts are no sales; the same sales as gumroad_sales.counts and /money
        query = ('SELECT c.channel,COUNT(*) FROM sale_channels c JOIN gumroad_sales s ON s.sale_id=c.sale_id '
                 + ('JOIN sale_sources a ON a.sale_id=c.sale_id AND a.real=1 ' if 'sale_sources' in have else '')
                 + 'WHERE s.active=1 AND c.day>=? AND c.day<=? '
                 + ('AND s.aid NOT IN (SELECT aid FROM gumroad_samples) ' if 'gumroad_samples' in have else '')
                 + 'GROUP BY c.channel') if has_sales else None
        for channel, sales in (conn.execute(query, args) if query else []):
            result.setdefault(channel, {'visits': None, 'sales': 0})['sales'] = int(sales)
    return result


def daily_rows(db_path=None, since=None):
    """Private per channel per day rows: [{'day','channel','visits','sales'}]."""
    rows = {}
    with auto.connect(db_path) as conn:
        schema(conn)
        for day, channel, visits in conn.execute('SELECT day,channel,SUM(visits) FROM channel_visits WHERE day>=? '
                                                 'GROUP BY day,channel', (since or '0000-00-00',)):
            rows[(day, channel)] = {'day': day, 'channel': channel, 'visits': int(visits), 'sales': 0}
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():
            for day, channel, sales in conn.execute(
                    'SELECT c.day,c.channel,COUNT(*) FROM sale_channels c JOIN gumroad_sales s ON s.sale_id=c.sale_id '
                    'WHERE s.active=1 AND c.day>=? GROUP BY c.day,c.channel', (since or '0000-00-00',)):
                rows.setdefault((day, channel), {'day': day, 'channel': channel, 'visits': None, 'sales': 0})['sales'] = sales
    return [rows[key] for key in sorted(rows)]


def count(ctx):
    """The analytics cube's daily job: refresh Pinterest clicks, then summarise today and the last 7 days."""
    db, now = ctx.get('db_path'), ctx.get('now')
    refreshed = pinterest_clicks(db, now, env=ctx.get('env'), client=ctx.get('pinterest_client'))
    try:   # CND-2: per listed pack views (when Gumroad gives them) and sales, for the Sunday price advice
        from marketing import pack_numbers
        pack_numbers.refresh(db, now, ctx.get('gumroad_client'))
    except Exception:
        pass
    day = dt.date.fromisoformat(auto.local_day(now))
    week = table(db, (day - dt.timedelta(days=6)).isoformat(), day.isoformat())
    known = {c: v for c, v in week.items() if v['sales'] or v['visits']}
    return json.dumps({'pinterest_days': refreshed, 'week': known}, sort_keys=True)


def public_counts(db_path=None, now=None):
    """Counts only (no money) for web/data/status.json: last 7 days per channel + team jobs done."""
    day = dt.date.fromisoformat(auto.local_day(now))
    since = (day - dt.timedelta(days=6)).isoformat()
    week = table(db_path, since, day.isoformat())
    from marketing import team
    jobs = {}
    for row in team.jobs(None, db_path, since=since, state='done'):
        if row['cube'] != 'captain':
            jobs[row['cube']] = jobs.get(row['cube'], 0) + 1
    channels = {c: {'visits': v['visits'], 'sales': v['sales']} for c, v in week.items() if v['visits'] or v['sales']}
    return {'days': 7, 'jobs_done': jobs, 'channels': channels} if jobs or channels else {}
