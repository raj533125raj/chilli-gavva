"""CXLB-1/2: the public website publishes itself (only after the owner's /site auto on) and is easy for
Google and Bing to find.

  auto switch   /site auto on|off (default OFF). OFF = pages are prepared privately, nothing is published.
  request       after each new listing, or once a day when the prepared site changed, the robot records a
                publish request; listed_site.dispatch (after the state save) starts publish.yml for it.
  pages         free-sample pages, how-to blog articles (max 2 per week per niche), site navigation and
                related links, Google verification file, IndexNow key file.
  check         every page: unique title + description, alt text on images, no broken internal links,
                Product JSON-LD without price/offers/reviews, no money amounts.
  indexnow      after Pages deploys, publish.yml pings IndexNow (free, no login) with the sitemap URLs —
                only when the owner's switch is ON (/site indexnow on; default OFF, Q3-C-1).

    python3 site_seo.py check --site site
    python3 site_seo.py indexnow --site site
"""
import argparse
import datetime as dt
import html
import json
import re
import secrets
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import gumroad_autolist as auto

AUTO_KEY = 'site_auto'
REQUEST_KEY = 'site_publish_request'
INDEXNOW_KEY = 'indexnow_key'
GOOGLE_FILE_KEY = 'google_site_file'
BLOG_PER_NICHE_WEEK = 2
INDEXNOW_URL = 'https://api.indexnow.org/indexnow'
INDEXNOW_SENT_KEY, INDEXNOW_WAIT_KEY = 'indexnow_sent', 'indexnow_wait'   # U3-E-1: {page: mark of its words}
INDEXNOW_ON_KEY = 'indexnow_on'   # Q3-C-1: owner switch, OFF by default (/site indexnow on|off)
FORBIDDEN_SCHEMA = ('offers', 'price', 'pricecurrency', 'review', 'aggregaterating', 'lowprice', 'highprice')


# ---- owner switch + publish request --------------------------------------------------------------
def auto_on(db_path=None):
    return auto.get(AUTO_KEY, False, db_path) is True


def set_auto(on, db_path=None):
    auto.put(AUTO_KEY, bool(on), db_path)
    return auto_on(db_path)


def _stamp(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    return now.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def tags_mark(db_path=None):
    """R1-B-1: fingerprint of the verification tags / file the owner gave ('' when there are none)."""
    import hashlib
    import google_verification
    text = google_verification.metas(db_path) + str(auto.get(GOOGLE_FILE_KEY, '', db_path) or '')
    return hashlib.sha256(text.encode()).hexdigest()[:16] if text else ''


def tag_missing_live(db_path=None):
    """True when the live home page was read after a finished publish and a saved tag is still not there."""
    import site_launch_check
    result = auto.get(RESULT_KEY, None, db_path)
    return (isinstance(result, dict) and result.get('state') == 'live'
            and 'missing' in (site_launch_check.saved(db_path).get('verify') or {}).values())


def due(db_path=None, now=None):
    """(True, reason) when the prepared site should go live now."""
    import tg_listed
    if not auto_on(db_path):
        return False, 'auto off'
    digest = auto.get('pages_catalog', None, db_path)
    if not digest:
        return False, 'site not prepared'
    last = auto.get(REQUEST_KEY, None, db_path)
    listed = set(tg_listed.listed_ids(db_path))
    if not isinstance(last, dict):
        return True, 'first publish'
    if listed - set(last.get('listed') or []):
        return True, 'new listing'
    mark = tags_mark(db_path)
    if mark and mark != last.get('tags', ''):
        # R1-B-1: 22 Dec a pasted Google tag waited for the once-a-day slot. The owner is waiting to press Verify,
        # and a tag changes only when the owner pastes one, so it does not wait.
        return True, 'verify tag'
    if mark and last.get('day') != auto.local_day(now) and tag_missing_live(db_path):
        return True, 'verify tag live lo ledu'
    if digest != last.get('digest') and last.get('day') != auto.local_day(now):
        return True, 'site changed'
    return False, 'nothing new'


def request(db_path=None, now=None):
    """Record a publish request before the state save (the dispatch step after the save reads it)."""
    import tg_listed
    ok, reason = due(db_path, now)
    if not ok:
        return None
    row = {'ts': _stamp(now), 'day': auto.local_day(now), 'digest': auto.get('pages_catalog', None, db_path),
           'listed': sorted(tg_listed.listed_ids(db_path)), 'reason': reason, 'tags': tags_mark(db_path)}
    auto.put(REQUEST_KEY, row, db_path)
    auto.put(INDEXNOW_WAIT_KEY, unsent_pages(db_path), db_path)      # what this publish tells IndexNow
    return row


def tag_saved_note(name, db_path=None, now=None):
    """R1-B-1: after a tag is saved: ask for the publish (only through the owner's /site auto switch) and say
    exactly what happens next. The owner never has to check by hand."""
    import site_health
    if not auto_on(db_path):
        return ('Kani site publish switch OFF lo undi; ON cheste ne tag live avtundi.\nNext: /site auto on')
    request(db_path, now)
    if site_health.setup_missing(db_path):
        return 'Kani GitHub Pages inka ON ledu; adi ayyaka tag live avtundi.\nNext: /setup'
    return ('Site publish adigesanu ✅ ' + name + ' tag live ayyindo ledo nene chustanu.\n'
            'Next: emi cheyakkarledu; LIVE ayyaka message pampistanu.')


def pending_request(db_path=None, runs=()):
    """The request publish.yml still has to serve: none when auto is OFF or a run started after it."""
    row = auto.get(REQUEST_KEY, None, db_path)
    if not auto_on(db_path) or not isinstance(row, dict) or not row.get('ts'):
        return None
    for run in runs or ():
        created = str(run.get('created_at') or '')
        if created >= row['ts'] and (run.get('status') != 'completed' or run.get('conclusion') == 'success'):
            return None
    return row


RESULT_KEY = 'site_publish_result'
_RESULT_WORDS = {'started': 'start ayyindi (Pages deploy jarugutondi)', 'live': 'LIVE ✅',
                 'failed': 'FAIL ❌', 'running': 'jarugutondi',
                 'setup_missing': 'deploy kaaledu (Pages setup ledu) ❌'}


def record_result(state, detail='', db_path=None, now=None, run_ts=''):
    """The last website publish result: started -> running -> live / failed (from the publish.yml runs)."""
    row = {'state': state, 'detail': str(detail)[:80], 'ts': run_ts or _stamp(now), 'day': auto.local_day(now)}
    auto.put(RESULT_KEY, row, db_path)
    if state == 'live':
        mark_sent(db_path)
    return row


def deploy_skipped(job_list):
    """B11-C-1: publish.yml ends green even when its Pages preflight (check-setup) said the setup is missing:
    the build-and-deploy job is then 'skipped'. True only when the jobs say so."""
    jobs = [j for j in job_list or () if isinstance(j, dict)]
    deploy = [j for j in jobs if 'deploy' in str(j.get('name') or '').lower()]
    return bool(deploy) and all(j.get('conclusion') == 'skipped' for j in deploy)


def record_runs(runs, db_path=None, jobs=None):
    """Update the result from the GitHub publish.yml runs started after the last request (newest first).
    jobs(run) -> the run's job list (read-only Actions API); a green run whose deploy job was skipped is the
    preflight's 'Pages setup missing', never 'live'."""
    last = auto.get(RESULT_KEY, None, db_path)
    if not isinstance(last, dict) or last.get('state') not in ('started', 'running'):
        return last
    mine = [r for r in runs or () if str(r.get('created_at') or '') >= str(last.get('ts') or '')]
    if not mine:
        return last
    run = max(mine, key=lambda r: str(r.get('created_at') or ''))
    if run.get('status') != 'completed':
        state, detail = 'running', ''
    elif run.get('conclusion') == 'success':
        state, detail = 'live', ''
        if jobs is not None:
            try:
                if deploy_skipped(jobs(run)):
                    state, detail = 'setup_missing', 'Pages preflight: setup ledu, deploy skip ayyindi'
            except (OSError, ValueError, TypeError, KeyError):
                pass   # jobs unknown: the public URL check still decides live / 404
    else:
        state, detail = 'failed', f"publish.yml {run.get('conclusion') or 'failed'}"
    row = dict(last, state=state, detail=detail)
    auto.put(RESULT_KEY, row, db_path)
    if state == 'live':
        mark_sent(db_path)
    return row


def result_line(db_path=None):
    row = auto.get(RESULT_KEY, None, db_path)
    if not isinstance(row, dict):
        return 'Last publish: inka ledu'
    words = _RESULT_WORDS.get(row.get('state'), str(row.get('state')))
    return f"Last publish: {row.get('day', '')} {words}" + (f" ({row['detail']})" if row.get('detail') else '')


def status_text(db_path=None):
    import selltest_site
    row = auto.get(REQUEST_KEY, None, db_path)
    last = (f"Last request: {row['day']} ({row['reason']}); " if isinstance(row, dict) else 'Publish request inka ledu; ') \
        + result_line(db_path)
    return ('Site auto: ' + ('ON ✅ kotha listing / roju marpu unte robot publish chestundi' if auto_on(db_path)
                             else 'OFF (pages private ga ready; publish cheyadu)')
            + ' · ' + indexnow_status_line(db_path) + '\n'
            + last + '\n' + health_lines(db_path, selltest_site.base_url(db_path) + '/')
            + 'Next: ' + ('/site auto off' if auto_on(db_path) else '/site auto on'))


def health_lines(db_path, url):
    """CUA-2: the last website check (with the URL) and the exact missing step, one per line."""
    import site_health
    lines = site_health.status_lines(db_path)
    lines[0] += ' — ' + url
    return '\n'.join(lines) + '\n'


# ---- IndexNow + Google verification file ------------------------------------------------------------
def indexnow_key(db_path=None, create=True):
    key = auto.get(INDEXNOW_KEY, '', db_path)
    if isinstance(key, str) and re.fullmatch(r'[a-f0-9]{32}', key):
        return key
    if not create:
        return ''
    key = secrets.token_hex(16)
    auto.put(INDEXNOW_KEY, key, db_path)
    return key


def set_google_file(name, db_path=None):
    """Search Console 'HTML file' method: only the public file name google<code>.html, never a login."""
    name = str(name or '').strip()
    if not re.fullmatch(r'google[a-zA-Z0-9]{8,64}\.html', name):
        raise ValueError('google....html file name matrame ivvandi')
    auto.put(GOOGLE_FILE_KEY, name, db_path)
    return name


def write_root_files(site, db_path=None):
    """IndexNow key file and the Google verification file (when the owner gave one)."""
    import selltest_site
    written = []
    key = indexnow_key(db_path)
    selltest_site.safe_path(site, key + '.txt').write_text(key)
    written.append(key + '.txt')
    google = auto.get(GOOGLE_FILE_KEY, '', db_path)
    if isinstance(google, str) and re.fullmatch(r'google[a-zA-Z0-9]{8,64}\.html', google):
        selltest_site.safe_path(site, google).write_text('google-site-verification: ' + google)
        written.append(google)
    for old in Path(site).glob('*.txt'):
        if re.fullmatch(r'[a-f0-9]{32}\.txt', old.name) and old.name not in written:
            old.unlink()
    return written


def sitemap_urls(site):
    import xml.etree.ElementTree as ET
    path = Path(site) / 'sitemap.xml'
    if not path.is_file():
        return []
    namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    return [loc.text for loc in ET.parse(path).getroot().iter(namespace + 'loc') if loc.text]


def indexnow_on(db_path=None):
    """Q3-C-1: True only after the owner sent /site indexnow on (default OFF)."""
    return auto.get(INDEXNOW_ON_KEY, False, db_path) is True


def set_indexnow(on, db_path=None):
    auto.put(INDEXNOW_ON_KEY, bool(on), db_path)
    return indexnow_on(db_path)


def indexnow_after_publish(site, db_path=None, opener=None):
    """Q3-C-1: the ping publish.yml runs after each deploy. Switch OFF -> no network call at all ('off').
    Returns ('off' | 'skipped' | 'sent', HTTP status or 0). Sitemap ping: Google and Bing retired their old
    sitemap-ping URLs, so the free ways left are IndexNow (Bing, Yandex, others) + robots.txt Sitemap line +
    the owner's one-time Search Console sitemap submit."""
    if not indexnow_on(db_path):
        return 'off', 0
    status = indexnow(site, db_path, opener)
    return ('sent' if status else 'skipped'), status


def unsent_pages(db_path=None):
    """U3-E-1: {page: mark} of the pages whose words IndexNow has not heard yet (new or changed since the last ping).
    publish.yml cannot save anything, so the robot's own run keeps the list: request() notes it, a live publish ticks it off."""
    import site_finish
    sent = auto.get(INDEXNOW_SENT_KEY, {}, db_path) or {}
    return {rel: row[0] for rel, row in (auto.get(site_finish.DATES_KEY, {}, db_path) or {}).items() if sent.get(rel) != row[0]}


def mark_sent(db_path=None):
    """A publish is live: with the switch ON its pages were sent. Returns the number of pages ticked off."""
    waiting = auto.get(INDEXNOW_WAIT_KEY, {}, db_path) or {}
    if not waiting or not indexnow_on(db_path):
        return 0
    import site_finish
    known = auto.get(site_finish.DATES_KEY, {}, db_path) or {}
    sent = {**(auto.get(INDEXNOW_SENT_KEY, {}, db_path) or {}), **waiting}
    auto.put(INDEXNOW_SENT_KEY, {rel: mark for rel, mark in sent.items() if rel in known}, db_path)
    auto.put(INDEXNOW_WAIT_KEY, {}, db_path)
    return len(waiting)


def never_sent(db_path=None):
    """Pages IndexNow never heard of at all, sorted."""
    sent = auto.get(INDEXNOW_SENT_KEY, {}, db_path) or {}
    return sorted(rel for rel in unsent_pages(db_path) if rel not in sent)


def indexnow_status_line(db_path=None):
    """Short Tenglish part of the first /site status line (keeps the reply within 5 lines)."""
    if indexnow_on(db_path):
        left = len(never_sent(db_path))
        return 'IndexNow: ON ✅ (publish tarvata Bing/Yandex ki cheptundi' + (f'; {left} pages inka cheppaledu' if left else '') + ')'
    return 'IndexNow: OFF (/site indexnow on)'


def indexnow(site, db_path=None, opener=None):
    """Tell Bing/Yandex/others (IndexNow) about every new or changed sitemap URL. Free, no login. Returns HTTP status or 0
    (0 also when there is nothing new)."""
    import selltest_site
    key = indexnow_key(db_path, create=False)
    urls = sitemap_urls(site)
    if not key or not urls or not (Path(site) / (key + '.txt')).is_file():
        return 0
    base = selltest_site.base_url(db_path)
    host = urlsplit(base).hostname
    import site_finish
    dated, waiting = auto.get(site_finish.DATES_KEY, {}, db_path) or {}, unsent_pages(db_path)
    quiet = {base + '/' + rel for rel in dated if rel not in waiting}      # heard already, words unchanged
    urls = [u for u in urls if urlsplit(u).hostname == host and u not in quiet][:10000]
    if not urls:
        return 0
    body = json.dumps({'host': host, 'key': key, 'keyLocation': base + '/' + key + '.txt', 'urlList': urls}).encode()
    opener = opener or urllib.request.urlopen
    try:
        req = urllib.request.Request(INDEXNOW_URL, data=body, method='POST',
                                     headers={'Content-Type': 'application/json; charset=utf-8',
                                              'User-Agent': 'chilli-site-indexnow'})
        with opener(req, timeout=20) as response:
            return int(getattr(response, 'status', 200))
    except urllib.error.HTTPError as exc:
        code = exc.code
        exc.close()
        return code
    except (OSError, ValueError):
        return 0


# ---- extra pages ---------------------------------------------------------------------------------
def _e(value):
    return html.escape(str(value), quote=True)


def niche_slug(fmt):
    return 'niche-' + re.sub(r'[^a-z0-9]+', '-', str(fmt).lower()).strip('-')


def nav_html(base, model, models):
    """Breadcrumb navigation and related products of the same category (internal links)."""
    slug = niche_slug(model['format'])
    category = model['format'].replace('_', ' ').title()
    related = [m for m in models if m is not model and m['format'] == model['format']][:4]
    top = ('<nav aria-label="Site"><a href="' + _e(base + '/') + '">Home</a> › <a href="' + _e(base + '/' + slug + '/')
           + '">' + _e(category) + ' packs</a>' + (' › <a href="' + _e(model['sample_page']) + '">Free sample</a>'
                                                     if model.get('sample_page') else '') + '</nav>')
    bottom = ''
    if related:
        bottom = ('<section><h2>More ' + _e(category.lower()) + ' packs</h2><ul>' + ''.join(
            '<li><a href="' + _e(m['url']) + '">' + _e(m['title']) + '</a></li>' for m in related) + '</ul></section>')
    if model.get('full_link'):
        bottom += '<p><a rel="noopener" href="' + _e(model['full_link']) + '">Full version on Gumroad</a></p>'
    return top, bottom


def unique_copy(models):
    """Give clashing titles the pack's own listing title, and clashing descriptions a title prefix
    (both are the pack's own words, never invented text)."""
    import landing_page
    import pin_ready

    def clashes(key):
        seen = {}
        for model in models:
            seen.setdefault(key(model).strip().lower(), []).append(model)
        return [m for group in seen.values() if len(group) > 1 for m in group]

    for model in clashes(lambda m: m['title']):
        own = ' '.join(str(pin_ready.read_listing(model['image_root']).get('title') or '').split())
        if own:
            model['title'] = own
    for model in clashes(lambda m: landing_page.make_meta_description(m['description'], m['title'])):
        model['description'] = model['title'] + ': ' + model['description']
    return models


def add_nav(page, base, model, models):
    top, bottom = nav_html(base, model, models)
    page = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + top, page, count=1)
    return page.replace('</body>', bottom + '</body>', 1)


def _ld(data):
    return ('<script type="application/ld+json">' + json.dumps(data).replace('<', '\\u003c').replace('>', '\\u003e')
            + '</script>')


def breadcrumb_ld(base, model):
    """P3-B-1: BreadcrumbList matching the visible nav: Home > <Format> packs > product."""
    category = model['format'].replace('_', ' ').title() + ' packs'
    trail = [('Home', base + '/'), (category, base + '/' + niche_slug(model['format']) + '/'), (model['title'], model['url'])]
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': name, 'item': url}
                                for n, (name, url) in enumerate(trail, 1)]}


def faq_ld(faq):
    """P3-B-1: FAQPage from the SAME question/answer pairs the page shows (none -> None)."""
    pairs = [(str(q).strip(), str(a).strip()) for q, a in (faq or []) if str(q).strip() and str(a).strip()]
    if not pairs:
        return None
    return {'@context': 'https://schema.org', '@type': 'FAQPage',
            'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                           for q, a in pairs]}


def add_structured_data(page, base, model):
    """P3-B-1: breadcrumb + FAQ JSON-LD on a product page (Product JSON-LD comes from selltest_site.render,
    without price/offers/reviews: the public money rule). Also an og:image alt text."""
    blocks = [breadcrumb_ld(base, model)]
    faq = faq_ld(model.get('faq'))
    if faq:
        blocks.append(faq)
    extra = ''.join(_ld(b) for b in blocks)
    if 'og:image:alt' not in page:
        extra += '<meta property="og:image:alt" content="' + _e(model['title'] + ' cover') + '">'
    return page.replace('</head>', extra + '</head>', 1)


def sample_page(model, sample_url, sample_dir, base, db_path=None):
    """Free sample page: what the sample contains, Free sample → Full version."""
    import public_catalog
    import selltest_site
    import zipfile
    with zipfile.ZipFile(Path(sample_dir) / 'product.zip') as archive:
        files = sorted(n for n in archive.namelist() if not n.endswith('/'))
    url = base + '/sample-' + str(model['sample_aid']) + '/'
    images = [n for n in ('cover.png', 'preview-1.png', 'preview-2.png', 'preview-3.png') if (Path(sample_dir) / n).is_file()]
    body = ('<p>Try ' + _e(model['title']) + ' first: the free sample has two real content pages and a guide to the full version.</p>'
            + ''.join('<img src="' + _e(url + n) + '" width="320" height="320" loading="lazy" alt="'
                      + _e(model['title'] + (' free sample cover' if n == 'cover.png' else ' free sample page ' + n[8:-4])) + '">'
                      for n in images)
            + '<h2>What is in the free sample</h2><ul>' + ''.join('<li>' + _e(f) + '</li>' for f in files) + '</ul>'
            + '<p><a class="button" rel="noopener" href="' + _e(selltest_site.tracked_link(sample_url, 'site'))
            + '">Get the free sample</a></p><h2>Full version</h2><p>The complete pack is a separate download: '
            + '<a href="' + _e(model['url']) + '">' + _e(model['title']) + '</a>.</p>')
    page = public_catalog.page('Free sample: ' + model['title'],
                               ('Free sample of ' + model['title'] + ': two real pages to try before the full version.')[:155],
                               url, body, url + 'cover.png' if images else '', base=base, db_path=db_path)
    return url, page


# ---- blog: helpful how-to articles from the real pack facts ----------------------------------------
def blog_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS site_blog (aid INTEGER PRIMARY KEY, niche TEXT NOT NULL, day TEXT NOT NULL)')


def blog_rows(db_path=None):
    with auto.connect(db_path) as conn:
        blog_schema(conn)
        return [dict(zip(('aid', 'niche', 'day'), r)) for r in conn.execute('SELECT aid,niche,day FROM site_blog ORDER BY day,aid')]


def blog_allowed(niche, db_path=None, now=None):
    """Max 2 new articles per niche in any 7 days."""
    day = dt.date.fromisoformat(auto.local_day(now))
    since = (day - dt.timedelta(days=6)).isoformat()
    return sum(1 for r in blog_rows(db_path) if r['niche'] == niche and r['day'] >= since) < BLOG_PER_NICHE_WEEK


def add_blog(aid, niche, db_path=None, now=None):
    if not blog_allowed(niche, db_path, now):
        return False
    with auto.connect(db_path) as conn:
        blog_schema(conn)
        cur = conn.execute('INSERT OR IGNORE INTO site_blog VALUES(?,?,?)', (int(aid), niche, auto.local_day(now)))
        return cur.rowcount == 1


def article(model, pack_dir, base, db_path=None):
    """A how-to article built only from listing.txt, the buyer ZIP file list and the pack's own steps."""
    import pin_ready
    import public_catalog
    listing = pin_ready.read_listing(pack_dir)
    items = pin_ready.buyer_items(listing, 6)
    steps = pin_ready.use_steps(listing)
    title = model['title']
    first = pin_ready.first_sentence(listing.get('description') or model['description'], 200) or title
    url = base + '/blog/' + str(model['pack_id']) + '/'
    category = model['format'].replace('_', ' ')
    body = ('<p>' + _e(first) + '</p>'
            '<h2>What you need before you start</h2><p>A device that opens the included files'
            + (' and a printer if you prefer paper' if any('print' in s.lower() for s in steps) else '') + '. '
            'Set aside a quiet moment to look through every file once.</p>'
            '<h2>What is in the pack</h2><ul>' + ''.join('<li>' + _e(i) + '</li>' for i in (items or model['files'][:6])) + '</ul>'
            '<h2>How to use it, step by step</h2><ol>' + ''.join('<li>' + _e(s) + '</li>' for s in steps) + '</ol>'
            '<h2>Tips that keep it useful</h2><ul><li>Keep one untouched copy of the original files.</li>'
            '<li>Start with one page or tab and add the rest when it feels natural.</li>'
            '<li>Look back once a week and keep only the parts you really use.</li></ul>'
            '<h2>See the real pages</h2><p><img src="' + _e(model['url'] + 'cover.png') + '" width="320" height="320" '
            'loading="lazy" alt="' + _e(title + ' cover') + '"></p><p>Read the full file list and previews on the '
            '<a href="' + _e(model['url']) + '">' + _e(title) + ' page</a>'
            + (' or <a href="' + _e(model['sample_page']) + '">try the free sample</a>' if model.get('sample_page') else '')
            + '. More <a href="' + _e(base + '/' + niche_slug(model['format']) + '/') + '">' + _e(category) + ' packs</a>.</p>')
    headline = 'How to use ' + title
    page = public_catalog.page(headline[:90], ('How to use ' + title + ' step by step: what is inside and simple tips.')[:155],
                               url, body, model['url'] + 'cover.png', kind='article', base=base, db_path=db_path)
    return url, page


# ---- site check (used by tests and by publish.yml before upload) -----------------------------------
class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.description, self.images, self.links, self.jsonld = '', '', [], [], []
        self.canonical = ''
        self._in_title = self._in_json = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title':
            self._in_title = True
        elif tag == 'meta' and a.get('name') == 'description':
            self.description = a.get('content') or ''
        elif tag == 'link' and (a.get('rel') or '').lower() == 'canonical':
            self.canonical = a.get('href') or ''
        elif tag == 'img':
            self.images.append(a)
        elif tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        elif tag == 'script' and a.get('type') == 'application/ld+json':
            self._in_json = True
            self.jsonld.append('')

    def handle_endtag(self, tag):
        if tag == 'title':
            self._in_title = False
        elif tag == 'script':
            self._in_json = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_json:
            self.jsonld[-1] += data


def _schema_keys(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield str(key).lower()
            yield from _schema_keys(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from _schema_keys(inner)


def check_site(site, base):
    """Problems of the built site (empty list = good)."""
    import selltest_site
    site = Path(site)
    problems, titles, descriptions = [], {}, {}
    host_base = base.rstrip('/')
    for path in sorted(site.rglob('*.html')):
        if path.name.startswith('google') and path.parent == site:
            continue
        text = path.read_text(encoding='utf-8')
        rel = path.relative_to(site).as_posix()
        try:
            selltest_site.public_check(text)
        except ValueError:
            problems.append(rel + ': money or private data')
        parser = _Page()
        parser.feed(text)
        if not text.lower().startswith('<!doctype html>'):
            problems.append(rel + ': no doctype')
        if not parser.title.strip() or not parser.description.strip():
            problems.append(rel + ': title/description missing')
        if rel != 'google-site-verification.html':   # CUB-1: one canonical link to the page's own public URL
            own = host_base + '/' + (rel[:-len('index.html')] if rel.endswith('index.html') else rel)
            if not parser.canonical:
                problems.append(rel + ': canonical missing')
            elif parser.canonical.rstrip('/') != own.rstrip('/'):
                problems.append(rel + ': canonical points elsewhere ' + parser.canonical)
        titles.setdefault(parser.title.strip(), []).append(rel)
        descriptions.setdefault(parser.description.strip(), []).append(rel)
        for image in parser.images:
            if not (image.get('alt') or '').strip():
                problems.append(rel + ': image without alt ' + str(image.get('src')))
        for block in parser.jsonld:
            try:
                data = json.loads(block)
            except ValueError:
                problems.append(rel + ': JSON-LD broken')
                continue
            bad = set(_schema_keys(data)) & set(FORBIDDEN_SCHEMA)
            if bad:
                problems.append(rel + ': JSON-LD has ' + ', '.join(sorted(bad)))
        for href in parser.links + [i.get('src') or '' for i in parser.images]:
            target = None
            if href.startswith(host_base + '/'):
                target = href[len(host_base) + 1:]
            elif not re.match(r'^[a-z]+:|^#|^//', href):
                target = (path.parent / href).resolve().relative_to(site.resolve()).as_posix() if href else None
            if target is None:
                continue
            target = target.split('#')[0].split('?')[0]
            candidate = site / target
            if target in ('', '.') or target.endswith('/'):
                candidate = candidate / 'index.html'
            if not candidate.is_file():
                problems.append(rel + ': broken link ' + href)
    problems += product_page_problems(site, host_base)
    problems += article_link_problems(site, host_base)
    problems += sitemap_problems(site, host_base)
    problems += __import__('site_finish').problems(site, host_base)   # T4-I/K: search details, scripts, size
    for kind, seen in (('title', titles), ('description', descriptions)):
        for value, pages in seen.items():
            if value and len(pages) > 1:
                problems.append('same ' + kind + ' on ' + ', '.join(pages[:3]))
    return problems


def product_page_problems(site, base):
    """P3-B-1: every product page (listed-N/) has Product + BreadcrumbList JSON-LD, FAQPage when it shows a FAQ
    (same number of questions), and an og:image that is a published file of this site."""
    site = Path(site)
    problems = []
    for path in sorted(site.glob('listed-*/index.html')):
        if not re.fullmatch(r'listed-\d+', path.parent.name):
            continue
        rel = path.relative_to(site).as_posix()
        text = path.read_text(encoding='utf-8')
        if 'name="robots" content="noindex' in text:      # Y6: the small page of a product that rests sells nothing
            continue
        parser = _Page()
        parser.feed(text)
        types = {}
        for block in parser.jsonld:
            try:
                data = json.loads(block)
            except ValueError:
                continue
            if isinstance(data, dict):
                types[data.get('@type')] = data
        for need in ('Product', 'BreadcrumbList'):
            if need not in types:
                problems.append(rel + ': no ' + need + ' JSON-LD')
        shown = text.count('class="faq-question"')
        if shown and len((types.get('FAQPage') or {}).get('mainEntity') or []) != shown:
            problems.append(rel + ': FAQPage JSON-LD does not match the visible FAQ')
        crumbs = (types.get('BreadcrumbList') or {}).get('itemListElement') or []
        if crumbs and crumbs[-1].get('item') != parser.canonical:
            problems.append(rel + ': breadcrumb does not end at the page')
        image = re.search(r'<meta property="og:image" content="([^"]+)"', text)
        target = image.group(1) if image else ''
        if not target.startswith(base + '/') or not (site / target[len(base) + 1:]).is_file():
            problems.append(rel + ': og:image missing or not published')
    return problems


def article_link_problems(site, base):
    """Q3-E-1: every how-to article (blog page with a 'Related product' card) and each product page it links to
    link BOTH ways: the product page must link back to the article."""
    site = Path(site)
    problems = []
    for path in sorted(site.glob('blog/*/index.html')):
        text = path.read_text(encoding='utf-8')
        if '<h2>Related product</h2>' not in text:
            continue
        article = base + '/blog/' + path.parent.name + '/'
        for pack in sorted(set(re.findall(r'href="' + re.escape(base) + r'/(listed-\d+)/"', text))):
            product = site / pack / 'index.html'
            if product.is_file() and 'href="' + article + '"' not in product.read_text(encoding='utf-8'):
                problems.append(pack + '/index.html: no link back to ' + 'blog/' + path.parent.name + '/')
    return problems


def sitemap_problems(site, base):
    """CUB-1: sitemap.xml lists only published pages (each URL has a real page), every public page is in it,
    and robots.txt points to it."""
    site = Path(site)
    base = base.rstrip('/')
    if not (site / 'sitemap.xml').is_file():
        return ['sitemap.xml missing'] if any(site.rglob('index.html')) else []   # an empty site has nothing to list
    problems = []
    listed = set()
    for url in sitemap_urls(site):
        if not url.startswith(base + '/'):
            problems.append('sitemap: other host ' + url)
            continue
        target = url[len(base) + 1:]
        listed.add(target)
        page = site / target / 'index.html' if (target == '' or target.endswith('/')) else site / target
        if not page.is_file():
            problems.append('sitemap: not published ' + url)
    for path in sorted(site.rglob('index.html')):
        rel = path.parent.relative_to(site).as_posix()
        rel = '' if rel == '.' else rel + '/'
        if rel not in listed:
            problems.append('sitemap: page missing ' + (rel or '/'))
    robots = site / 'robots.txt'
    if not robots.is_file() or ('Sitemap: ' + base + '/sitemap.xml') not in robots.read_text():
        problems.append('robots.txt: no Sitemap line')
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'indexnow'])
    parser.add_argument('--site', default=str(Path(__file__).resolve().parent / 'site'))
    parser.add_argument('--db')
    args = parser.parse_args(argv)
    import selltest_site
    if args.action == 'check':
        problems = check_site(args.site, selltest_site.base_url(args.db))
        print('\n'.join(problems[:50]) or 'Site check OK')
        return 1 if problems else 0
    state, status = indexnow_after_publish(args.site, args.db)
    if state == 'off':
        print('IndexNow ping: switch OFF (/site indexnow on)')
    else:
        print('IndexNow ping: ' + (str(status) if status else 'skipped'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
