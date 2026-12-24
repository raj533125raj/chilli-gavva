"""Q3-G-1: free places to submit the store / website — ONE owner /todo row, worked through one place at a time.

Every place is free and the OWNER signs in there by hand: the robot never logs in, never submits a form,
never posts. Each entry says the name, the link and exactly what to paste (filled with our real site URL,
sitemap URL and store profile at the time the row is shown). The row appears only after the website is LIVE
(publish result 'live'), because every place reads the live site.

    todo_rows(db_path)   -> [] or ONE owner_todo row (the next place not done yet)
    mark_done(db_path)   -> the next place moves up ('todo done dirs'); returns how many are done
    steps(db_path)       -> the full list as short lines (for a /todo detail or the summary doc)

Wiring into owner_todo.py / tg_todo.py (not Q3 files): docs/Q3-HANDOFF-card.patch.
Choices: no paid listing sites, no 'SEO directory' link farms (Google treats them as spam), no Google Business
Profile (needs a real-world address or service area), no marketplace that charges a fee.
"""
from __future__ import annotations

import json
from pathlib import Path

STATE_KEY = 'free_directories_done'

# U5-G-1: 30 places read on 24 Dec 2026 (directories.json: what the public page says about price and rules, with its address), best first.
# {site}, {sitemap}, {store} are filled at show time. 'needs' = part of our site that must be online before the place is offered.
ROWS = json.loads((Path(__file__).resolve().parent / 'directories.json').read_text(encoding='utf-8'))
PLACES = tuple((r['key'], r['name'], r['link'], r['paste']) for r in ROWS)
PICTURES = Path(__file__).resolve().parent.parent / 'site_assets' / 'share'


def one_line(text):
    return ' '.join(text.split())


def _urls(db_path=None):
    import selltest_site
    import site_trust
    site = selltest_site.base_url(db_path).rstrip('/') + '/'
    store = site_trust._gumroad_profile(db_path) or 'https://gumroad.com/settings/profile'
    return {'site': site, 'sitemap': site + 'sitemap.xml', 'store': store}


def done(db_path=None):
    import gumroad_autolist as auto
    value = auto.get(STATE_KEY, [], db_path)
    return [k for k in value if k in {p[0] for p in PLACES}] if isinstance(value, list) else []


def _ready(row, db_path=None):
    """False while the page this place should link to is not online (partners.refresh_online looks once a day)."""
    if not row['needs']:
        return True
    import gumroad_autolist as auto
    import partners
    urls = (auto.get(partners.ONLINE, {}, db_path) or {}).get('urls', [])
    return any('/' + row['needs'] + '/' in url for url in urls)


def _next_row(db_path=None):
    finished = set(done(db_path))
    return next((r for r in ROWS if r['key'] not in finished and _ready(r, db_path)), None)


def next_place(db_path=None):
    """(number, total, name, link, paste) of the first place not done that can be used now, or None."""
    row = _next_row(db_path)
    if row is None:
        return None
    urls = _urls(db_path)
    return len(done(db_path)) + 1, len(PLACES), row['name'], row['link'].format(**urls), row['paste'].format(**urls)


def today(db_path=None, now=None):
    """The next place with everything to copy for /partners place, None before the site is live or when nothing is left."""
    import pinterest_rss
    row, current = _next_row(db_path), next_place(db_path)
    if row is None or not pinterest_rss.site_live(db_path):
        return None
    number, total, name, url, paste = current
    picture = PICTURES / row['picture'] if row['picture'] else None
    note = row['note'] + (f" Category: {row['category']}." if row['category'] else '')
    return dict(n=number, total=total, name=name, url=url, paste=paste, note=note, picture=str(picture) if picture and picture.is_file() else '')


def steps(db_path=None):
    urls = _urls(db_path)
    finished = set(done(db_path))
    return [('✅ ' if key in finished else '') + f'{n}. {name} — {link.format(**urls)} — {one_line(paste.format(**urls))}'
            for n, (key, name, link, paste) in enumerate(PLACES, 1)]


def skip(db_path=None):
    """The owner does not want this place: it is not shown again."""
    return mark_done(db_path)


def mark_done(db_path=None):
    """The current place is done (owner said so). Returns the number of places done."""
    import gumroad_autolist as auto
    current = _next_row(db_path)
    finished = done(db_path)
    if current is not None:
        finished.append(current['key'])
        auto.put(STATE_KEY, finished, db_path)
    return len(finished)


def todo_rows(db_path=None):
    """ONE /todo row (owner_todo _item shape) after the site is LIVE; [] before, or when all places are done."""
    import pinterest_rss
    if not pinterest_rss.site_live(db_path):
        return []
    current = next_place(db_path)
    if current is None:
        return []
    n, total, name, link, paste = current
    return [dict(kind='dirs', key=_next_row(db_path)['key'], value=50,
                 what=f'Free place {n}/{total}: {name} — {link}',
                 why='free ga site / store ni search + Pinterest ki chupistundi; meere login avvali',
                 yes=one_line(paste), yes_does='idi paste cheyandi (robot login avvadu)',
                 no='Todo done dirs', no_does='ee place ayyindi ani mark; next place vastundi',
                 after='meeru nokkakunda emi maaradu', since='', auto=False)]
