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

STATE_KEY = 'free_directories_done'

# (key, name, link, what to paste) — {site}, {sitemap}, {store} are filled at show time.
PLACES = (
    ('google', 'Google Search Console', 'https://search.google.com/search-console',
     'Add property → URL prefix → {site} ; HTML tag code → /site verify google CODE ; Sitemaps → {sitemap}'),
    ('bing', 'Bing Webmaster Tools', 'https://www.bing.com/webmasters',
     'Import from Google Search Console (leda Add site → {site}) ; Sitemaps → {sitemap}'),
    ('yandex', 'Yandex Webmaster', 'https://webmaster.yandex.com',
     'Add site → {site} ; Indexing → Sitemap files → {sitemap}'),
    ('pinterest', 'Pinterest claim website', 'https://www.pinterest.com/settings/claim',
     'Claim → Website → {site} → HTML tag code copy chesi lead ki ivvandi (robot lo Pinterest tag slot inka ledu)'),
    ('gumroad', 'Gumroad profile website link', '{store}',
     'Settings → Profile → website / social link lo {site} paste'),
    ('github', 'GitHub repo About → Website', 'https://github.com/raj533125raj/chilli-gavva',
     'Repo page → About ⚙ → Website lo {site} paste → Save'),
    ('wayback', 'Internet Archive (Wayback Machine)', 'https://web.archive.org/save',
     '{site} paste → Save page (login avasaram ledu)'),
)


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


def next_place(db_path=None):
    """(number, total, name, link, paste) of the first place not done, or None when all are done."""
    finished = set(done(db_path))
    urls = _urls(db_path)
    for n, (key, name, link, paste) in enumerate(PLACES, 1):
        if key not in finished:
            return n, len(PLACES), name, link.format(**urls), paste.format(**urls)
    return None


def steps(db_path=None):
    urls = _urls(db_path)
    finished = set(done(db_path))
    return [('✅ ' if key in finished else '') + f'{n}. {name} — {link.format(**urls)} — {paste.format(**urls)}'
            for n, (key, name, link, paste) in enumerate(PLACES, 1)]


def mark_done(db_path=None):
    """The current place is done (owner said so). Returns the number of places done."""
    import gumroad_autolist as auto
    current = next_place(db_path)
    finished = done(db_path)
    if current is not None:
        finished.append(PLACES[current[0] - 1][0])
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
    return [dict(kind='dirs', key=PLACES[n - 1][0], value=50,
                 what=f'Free place {n}/{total}: {name} — {link}',
                 why='free ga site / store ni search + Pinterest ki chupistundi; meere login avvali',
                 yes=paste, yes_does='idi paste cheyandi (robot login avvadu)',
                 no='Todo done dirs', no_does='ee place ayyindi ani mark; next place vastundi',
                 after='meeru nokkakunda emi maaradu', since='', auto=False)]
