"""U5: places that may recommend us (partners_list.json), five a day, and who answered.

The robot sends nothing. The owner copies a message, opens the contact page and sends it. State is in the private DB:
  today(db, now)          the five places of the owner's day: due reminders first, then new places
  sent / skip / answer / listed   what the owner reports back
  run(db, now)            once a day: which of OUR free pages are online (a message never links to a missing page)
  evening_line / mark_reported    plug point of the evening card
"""
import datetime as dt
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

import gumroad_autolist as auto
import partner_words as words

LIST = Path(__file__).resolve().parent / 'partners_list.json'
A_DAY, REMIND_DAYS, EARLY = 5, 7, 20      # fewer than EARLY messages sent: too early to judge a number
ONLINE, TODAY, REPORTED = 'partners_online', 'partners_today', 'partners_reported'
LINK, PERCENT = 'partners_signup_link', 'partners_percent'
_cache = {}


def load(path=None):
    """[{n, key, group, site, page_title, page_url, detail, why, offer, kind, contact_url, ...}], n = its fixed number."""
    path = Path(path or LIST)
    stamp = (str(path), path.stat().st_mtime_ns) if path.is_file() else (str(path), 0)
    if _cache.get('stamp') != stamp:
        rows = json.loads(path.read_text(encoding='utf-8'))['rows'] if stamp[1] else []
        for n, r in enumerate(rows, 1):
            r['n'] = n
        _cache.update(stamp=stamp, rows=rows)
    return _cache['rows']


def place(n):
    rows = load()
    return rows[n - 1] if 1 <= n <= len(rows) else None


def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS partner_log (key TEXT PRIMARY KEY, n INTEGER NOT NULL, status TEXT NOT NULL, offer TEXT, kind TEXT, '
                 'link TEXT, sent_day TEXT, remind_day TEXT, answer_day TEXT, answer_kind TEXT, answer TEXT, listed_url TEXT)')


def log(db_path=None):
    """{key: row} of every place the owner did something with."""
    path = Path(db_path or auto.guardrails.DB_PATH)
    if not path.is_file():
        return {}
    with auto.connect(db_path) as conn:
        _schema(conn)
        conn.row_factory = sqlite3.Row
        return {r['key']: dict(r) for r in conn.execute('SELECT * FROM partner_log')}


def _save(row, db_path, **fields):
    with auto.connect(db_path) as conn:
        _schema(conn)
        conn.execute('INSERT OR IGNORE INTO partner_log(key,n,status) VALUES(?,?,?)', (row['key'], row['n'], 'new'))
        for name, value in fields.items():
            if name not in ('status', 'offer', 'kind', 'link', 'sent_day', 'remind_day', 'answer_day', 'answer_kind', 'answer', 'listed_url'):
                raise ValueError(name)
            conn.execute(f'UPDATE partner_log SET {name}=? WHERE key=?', (value, row['key']))


# ---- our own links ------------------------------------------------------------------------------------
def free_url(offer, db_path=None, known=None):
    """The page of one free tool or printable on our site, '' for a pack."""
    if offer.startswith('pack-'):
        return ''
    import free_tools
    import selltest_site
    folder = 'tools' if offer in {t['slug'] for t in free_tools.TOOLS} else 'printables'
    known = {} if known is None else known
    if 'our site' not in known:
        known['our site'] = selltest_site.base_url(db_path).rstrip('/')
    return known['our site'] + f'/{folder}/{offer}/'


def _is_up(url):
    import urllib.request
    try:
        request = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'site-link-check'})
        with urllib.request.urlopen(request, timeout=6) as answer:
            return answer.status == 200
    except (OSError, ValueError):
        return False


def refresh_online(db_path=None, now=None, is_up=None, force=False):
    """Ask only OUR website which free pages are there; once a day. Returns the pages that are online."""
    import os
    day = auto.local_day(now)
    saved = auto.get(ONLINE, {}, db_path) or {}
    if saved.get('day') == day and not force:
        return saved.get('urls', [])
    if is_up is None:
        if os.environ.get('CHILLI_TEST'):
            return saved.get('urls', [])
        is_up = _is_up
    from concurrent.futures import ThreadPoolExecutor
    urls = sorted({free_url(o, db_path) for o in words.OFFERS} - {''})
    with ThreadPoolExecutor(6) as pool:
        up = [u for u, ok in zip(urls, pool.map(is_up, urls)) if ok]
    auto.put(ONLINE, {'day': day, 'urls': up}, db_path)
    return up


def pack_link(offer, n, db_path=None, known=None):
    """The shop page of a pack with this place's own tag, '' when the pack is not listed now. known = {offer: address} of one look at many places."""
    if known is not None and offer in known:
        import utm
        return utm.tag(known[offer], 'community', f'partner-{n}') if known[offer] else ''
    import gumroad_bundles
    import tg_listed
    import utm
    aid = int(offer[5:])
    row = (tg_listed.get_listed(aid, db_path) or next((r for r in gumroad_bundles.rows(db_path) if r['aid'] == aid), None)
           or next((r for a, r in auto.records(db_path).items() if a == aid and r['state'] == 'listed'), None))
    url = str((row or {}).get('url') or '')
    if known is not None:
        known[offer] = url.split('?')[0]
    return utm.tag(url.split('?')[0], 'community', f'partner-{n}') if url else ''


def offer_link(row, db_path=None, up=None, known=None):
    """(offer, kind, link) that really works today, or None. A free page that is not online gives way to a free test copy of
    a listed pack; a list of free things never gets a paid pack instead."""
    up = (auto.get(ONLINE, {}, db_path) or {}).get('urls', []) if up is None else up
    offer, kind = words.offer_for(row)
    if not offer.startswith('pack-'):
        url = free_url(offer, db_path, known)
        if url in up:
            return offer, kind, url
        if row['group'] == 'lists':
            return None
        kind = 'try'
        choices = words.PACK_FOR[row['group']]
    else:
        choices = (offer,) + words.PACK_FOR.get(row['group'], ())
    if kind == 'share' and not signup_link(db_path):
        kind = 'try'
    return next(((o, kind, link) for o in choices if (link := pack_link(o, row['n'], db_path, known))), None)


# ---- the day ------------------------------------------------------------------------------------------
def _days(day, now):
    return (dt.date.fromisoformat(auto.local_day(now)) - dt.date.fromisoformat(day)).days


def due_reminders(db_path=None, now=None):
    done = log(db_path)
    return [r for r in load() if (d := done.get(r['key'])) and d['status'] == 'sent' and not d['remind_day'] and d['sent_day']
            and _days(d['sent_day'], now) >= REMIND_DAYS]


def today(db_path=None, now=None):
    """[(row, 'new' | 'reminder')]: the same five all day long, also after some of them are done."""
    day = auto.local_day(now)
    saved = auto.get(TODAY, {}, db_path) or {}
    if saved.get('day') == day and saved.get('rows'):
        keys = {r['key']: r for r in load()}
        return [(keys[k], what) for k, what in saved['rows'] if k in keys]
    done = log(db_path)
    picked = [(r, 'reminder') for r in due_reminders(db_path, now)][:A_DAY]
    up, known = (auto.get(ONLINE, {}, db_path) or {}).get('urls', []), {}
    for row in load():
        if len(picked) >= A_DAY:
            break
        if row['key'] not in done and offer_link(row, db_path, up, known):
            picked.append((row, 'new'))
    if picked:
        auto.put(TODAY, {'day': day, 'rows': [(r['key'], what) for r, what in picked]}, db_path)
    return picked


def is_done(row, what, done):
    state = done.get(row['key'])
    return bool(state) and (state['status'] != 'sent' or what == 'new' or bool(state['remind_day']))


def text_for(row, what, db_path=None):
    """(subject, message) to copy, or None when our link is not there today."""
    state = log(db_path).get(row['key'])
    if what == 'reminder' and state:
        return 'Re: ' + words.subject(row, state['offer'], state['kind']), words.reminder(row, state['link'], state['offer'], state['kind'])
    found = offer_link(row, db_path)
    if not found:
        return None
    offer, kind, link = found
    return words.subject(row, offer, kind), words.message(row, link, offer, kind)


def sent(numbers, db_path=None, now=None):
    """The owner sent these. A second 'sent' after REMIND_DAYS is the reminder. Returns the numbers that were noted."""
    day, noted = auto.local_day(now), []
    for n in dict.fromkeys(numbers):
        row = place(n)
        state = log(db_path).get(row['key']) if row else None
        if row and state is None:
            found = offer_link(row, db_path)
            if found:
                _save(row, db_path, status='sent', offer=found[0], kind=found[1], link=found[2], sent_day=day)
                noted.append(n)
        elif row and state['status'] == 'sent' and not state['remind_day'] and _days(state['sent_day'], now) >= REMIND_DAYS:
            _save(row, db_path, remind_day=day)
            noted.append(n)
    return noted


def skip(numbers, db_path=None):
    noted = []
    for n in dict.fromkeys(numbers):
        row = place(n)
        state = log(db_path).get(row['key']) if row else None
        if row and (state is None or state['status'] == 'sent'):
            _save(row, db_path, status='skipped')
            noted.append(n)
    return noted


def answer(n, text, db_path=None, now=None):
    """Keep the answer and return (kind, draft, owner note); no reminder goes to a place that answered."""
    import partner_replies
    row = place(n)
    state = log(db_path).get(row['key']) if row else None
    if not state or not state['sent_day']:
        return None
    kind = partner_replies.kind_of(text)
    draft, note = partner_replies.draft(kind, row, state['link'], db_path)
    _save(row, db_path, status=state['status'] if state['status'] == 'listed' else 'answered', answer_day=auto.local_day(now),
          answer_kind=kind, answer=str(text)[:1500])
    return kind, draft, note


def listed(n, url, db_path=None):
    row = place(n)
    if not row or row['key'] not in log(db_path) or not re.fullmatch(r'https?://[^\s/]+\.[^\s]+', url or ''):
        return False
    _save(row, db_path, status='listed', listed_url=url[:300])
    return True


# ---- the partner share --------------------------------------------------------------------------------
def signup_link(db_path=None):
    return str(auto.get(LINK, '', db_path) or '')


def set_signup_link(url, db_path=None):
    """Only a Gumroad page over https, without any key in it."""
    if not re.fullmatch(r'https://(?:[a-z0-9-]+\.)?gumroad\.com/[A-Za-z0-9/_-]+(?:\?[A-Za-z0-9=&_-]*)?', url or ''):
        return False
    auto.put(LINK, url, db_path)
    return True


def percent(db_path=None):
    value = auto.get(PERCENT, 0, db_path)
    return value if type(value) is int and 1 <= value <= 75 else 0


def set_percent(value, db_path=None):
    auto.put(PERCENT, int(value) if 1 <= int(value) <= 75 else 0, db_path)
    return percent(db_path)


# ---- numbers (U5-L) -----------------------------------------------------------------------------------
def sales(db_path=None):
    """{place number: sales} from the tag 'partner-N' that the shop gives back with a sale."""
    path = Path(db_path or auto.guardrails.DB_PATH)
    if not path.is_file():
        return {}
    out = Counter()
    with auto.connect(db_path) as conn:
        if len(conn.execute("SELECT 1 FROM sqlite_master WHERE name IN ('sale_sources','sales')").fetchall()) < 2:
            return {}
        found = conn.execute('SELECT a.evidence,s.count FROM sale_sources a JOIN sales s ON s.id=a.ledger_id WHERE a.real=1').fetchall()
    for evidence, count in found:
        hit = re.search(r'\bpartner-(\d+)\b', str(evidence))
        if hit:
            out[int(hit[1])] += int(count or 0)
    return dict(out)


def numbers(db_path=None):
    """Totals. Clicks are not here: neither the shop's API nor our site counts them."""
    rows = [r for r in log(db_path).values() if r['sent_day']]
    return dict(places=len(load()), sent=len(rows), answered=sum(1 for r in rows if r['answer_day']),
                listed=sum(1 for r in rows if r['status'] == 'listed'), sales=sum(sales(db_path).values()))


def weekly_line(db_path=None):
    n = numbers(db_path)
    if not n['sent']:
        return ''
    line = f"Partners: {n['sent']} pampincharu, {n['answered']} answers, {n['listed']} link pettaru, {n['sales']} sales"
    return line + (' (inka early, konchem wait cheyandi)' if n['sent'] < EARLY else '')


def place_rows(db_path=None):
    """[(n, site, sent, answered, listed, sales)] of every place that got a message, best result first."""
    sold = sales(db_path)
    rows = [(r['n'], next((p['site'] for p in load() if p['key'] == k), k), 1 + bool(r['remind_day']), bool(r['answer_day']),
             r['status'] == 'listed', sold.get(r['n'], 0)) for k, r in log(db_path).items() if r['sent_day']]
    return sorted(rows, key=lambda r: (-r[5], -r[4], -r[3], r[0]))


# ---- plug points --------------------------------------------------------------------------------------
def run(db_path=None, now=None):
    if load():
        refresh_online(db_path, now)


def evening_line(db_path=None, now=None):
    """Sunday: the numbers. Else reminders that are due, or (at most every third day) that five messages wait."""
    day = auto.local_day(now)
    last = auto.get(REPORTED, '', db_path) or ''
    if last == day or not load():
        return ''
    if dt.date.fromisoformat(day).weekday() == 6 and weekly_line(db_path):
        return weekly_line(db_path)
    due = len(due_reminders(db_path, now))
    if due:
        return f'Partners: {due} reminder ready, okkasari matrame. /partners'
    newest = max((r['sent_day'] or '' for r in log(db_path).values()), default='')
    if newest and _days(newest, now) < 1 or last and _days(last, now) < 3:
        return ''
    ready = sum(1 for _r, what in today(db_path, now) if what == 'new')
    return f'Partners: {ready} message ready, copy chesi pampadame. /partners' if ready else ''


def mark_reported(db_path=None, now=None):
    auto.put(REPORTED, auto.local_day(now), db_path)
