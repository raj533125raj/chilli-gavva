"""Which free page of our site brought a sale (job T4, path J). Only Gumroad's own numbers: a product link on a free
page carries utm_medium=tool|printable|guide|topic|template|answer and utm_campaign=<page>, and Gumroad gives those words back with a
sale. Gumroad's API has no visit counts, and our site has no tracker, so visits without a sale are not known here.

  rows(db, now)             {(medium, page): sales} of the last 7 days
  weekly_line(db, now)      pages online, pins in the feeds and these sales in one line, 'data ledu' when there is no number
  evening_line(db, now)     the same line at most once in 7 days; mark_reported(db, now) after it was sent
"""
import datetime as dt
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing

DAYS = 7
KEY = 'site_visits_reported'
NAMES = {'tool': 'tool', 'printable': 'printable', 'guide': 'guide', 'topic': 'topic page', 'template': 'template', 'answer': 'answer'}


def _now(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def _tag(evidence, field):
    params = evidence.get('url_params') if isinstance(evidence.get('url_params'), dict) else {}
    for value in (evidence.get(field), params.get(field)):
        if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value):
            return value.lower()
    return ''


def kind_of(medium, page):
    """Templates and answers use the nearest kind in their link until utm.py knows theirs; the page's name says what it is."""
    if medium in ('printable', 'guide'):
        import answer_pages
        import template_pages
        if medium == 'printable' and any(i['slug'] == page for i in template_pages.everything()):
            return 'template'
        if medium == 'guide' and any(a['slug'] == page for a in answer_pages.load()):
            return 'answer'
    return medium


def rows(db_path=None, now=None, days=DAYS):
    import guardrails
    end = _now(now)
    start = end - dt.timedelta(days=days)
    out = Counter()
    try:
        with closing(guardrails.connect(db_path)) as conn:
            if len(conn.execute("SELECT 1 FROM sqlite_master WHERE name IN ('sale_sources','sales')").fetchall()) < 2:
                return {}
            found = conn.execute('SELECT a.evidence,s.ts,s.count FROM sale_sources a JOIN sales s ON s.id=a.ledger_id '
                                 "WHERE a.real=1 AND a.source='site'").fetchall()
    except sqlite3.Error:
        return {}
    for evidence, stamp, count in found:
        try:
            when, fields = _now(dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))), json.loads(evidence)
        except ValueError:
            continue
        medium, page = _tag(fields, 'utm_medium'), _tag(fields, 'utm_campaign')
        if start <= when <= end and medium in NAMES and page:
            out[(kind_of(medium, page), page)] += int(count or 0)
    return dict(out)


def weekly_line(db_path=None, now=None):
    """Short on purpose: a longer line pushes the other weekly lines out of the evening card. Views and Gumroad clicks are not known
    (docs/U3-WEEKLY-LOOK.md), so they are not in it."""
    import gumroad_autolist as auto
    import pin_factory
    import site_finish
    pages = len(auto.get(site_finish.DATES_KEY, {}, db_path) or {})
    pins = int(pin_factory.status(db_path).get('released') or 0)
    found = sorted(rows(db_path, now).items(), key=lambda r: (-r[1], r[0]))
    if not (pages or pins or found):
        return 'Site pages, pins, site sales: data ledu'
    sales = ', '.join(f'{page} {NAMES[medium]} {n}' for (medium, page), n in found[:3]) or 'data ledu'
    return f"Site {pages or '?'} pages, {pins or '?'} pins; site sales: {sales}"


def evening_line(db_path=None, now=None):
    import gumroad_autolist as auto
    last = str(auto.get(KEY, '', db_path) or '')
    try:
        if last and _now(now).date() - dt.date.fromisoformat(last) < dt.timedelta(days=DAYS):
            return ''
    except ValueError:
        pass
    return weekly_line(db_path, now)


def mark_reported(db_path=None, now=None):
    import gumroad_autolist as auto
    auto.put(KEY, _now(now).date().isoformat(), db_path)
