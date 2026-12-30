"""P3-C-1: the website launch check — runs the day GitHub Pages turns on (and after each publish while live).

Read-only. Uses the prepared site (products/listed-site, the same files publish.yml ships) and plain GETs of
OUR OWN public URLs plus the Gumroad product links on them (no login, no cookies, bounded):

  pages      every sitemap URL answers 200 (not only the pages the home page links to); product pages counted
  seo        Q3-A-1: the LIVE robots.txt points to sitemap.xml and blocks nothing; sitemap.xml is a valid urlset
  products   every Gumroad product link on those pages: 404 / 410 / "page not found" = broken; timeout = unknown
  required   home, privacy, contact, FAQ, licence, refund pages exist in the build
  mobile     375 px phone: viewport meta, images can shrink (max-width:100%), no fixed width wider than 375 px,
             buttons at least 40 px tall when the CSS sets a height
  text       which Cowork launch sections (cowork-out4 path-q: home / about / privacy / contact / FAQ) passed the
             truth gate into cowork_content/site_launch.json; held-back sections keep the site's own text

The result is saved under STATE_KEY; /site status shows ONE line (site_health.status_lines), the evening card
can use card_lines() (max 5 Tenglish lines).
"""
import html
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

STATE_KEY = 'site_launch_check'
MAX_PAGES = 400         # the site has over 150 pages; a page above the limit is reported, never taken as fine
SILENT_STOP = 5         # so many pages in a row without any answer: the site is down, the rest is not asked one by one
MAX_PRODUCT_LINKS = 60
PHONE = 375
REQUIRED = ('index.html', 'privacy/index.html', 'contact/index.html', 'faq/index.html', 'licence/index.html',
            'refund/index.html')
COWORK_SECTIONS = ('home', 'about', 'privacy', 'contact', 'faq')


def _styles(text):
    """All CSS of the page, with @media conditions removed (a "min-width: 640px" breakpoint is not a width)."""
    css = _raw_styles(text)
    return re.sub(r'@media[^{]*', '', css, flags=re.I)


def _raw_styles(text):
    return ' '.join(re.findall(r'<style[^>]*>(.*?)</style>', text, re.S | re.I)) + ' ' + ' '.join(
        re.findall(r'style="([^"]*)"', text, re.I))


def mobile_problems(site):
    """Offline 375 px checks on every built HTML page ([] = fine)."""
    site = Path(site)
    problems = []
    for path in sorted(site.rglob('*.html')):
        if path.parent == site and path.name.startswith('google'):
            continue
        rel = path.relative_to(site).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        if not re.search(r'<meta name="viewport" content="width=device-width', text, re.I):
            problems.append(rel + ': no phone viewport')
        css = _styles(text)
        if '<img' in text.lower() and not re.search(r'img[^{]*\{[^}]*(?<![-\w])(?:max-)?width:\s*100%', css, re.I):
            problems.append(rel + ': images cannot shrink on a phone')
        for prop, value in re.findall(r'(?<![-\w])(width|min-width)\s*:\s*(\d+)px', css, re.I):
            if int(value) > PHONE:
                problems.append(f'{rel}: fixed {prop} {value}px is wider than a phone')
                break
        for block in re.findall(r'\.(?:button|cta-btn)[^{]*\{([^}]*)\}', css, re.I):
            height = re.search(r'(?<![-\w])(?:min-)?height\s*:\s*(\d+)px', block)
            if height and int(height.group(1)) < 40:
                problems.append(rel + ': button too small to tap')
    return problems


def missing_pages(site):
    site = Path(site)
    return [name for name in REQUIRED if not (site / name).is_file()]


def cowork_text(path=None):
    """{'used': [...], 'held': [...]} for the Cowork launch sections (held = the site's own text is used)."""
    import site_launch
    data = site_launch.load(path)
    used = [s for s in COWORK_SECTIONS if data.get(s)]
    return {'used': used, 'held': [s for s in COWORK_SECTIONS if s not in used]}


def live_check(urls, fetch, sharing=None):
    """(ok pages, [bad page urls with code], [broken product links]) for the given public page URLs."""
    import site_health
    ok, bad, products = [], [], []
    urls, silent = list(urls), 0
    for place, url in enumerate(urls):
        if place >= MAX_PAGES or silent >= SILENT_STOP:
            bad.append(f'{url} (not checked, and {len(urls) - place - 1} more)')
            break
        try:
            code, body = fetch(url)
        except (OSError, ValueError):
            code, body = 0, ''
        silent = 0 if code else silent + 1
        if site_health.classify(code, body) != 'live':
            bad.append(f'{url} ({code or "no answer"})')
            continue
        ok.append(url)
        if sharing is not None and product_pages([url]):
            import site_sharing
            sharing.extend(site_sharing.page_problems(url, str(body)))
        for href in re.findall(r'href=["\']([^"\'#]+)', str(body)):
            target = urljoin(url, html.unescape(href).strip())
            if site_health._product_link(target) and site_health._plain(target) not in products:
                products.append(site_health._plain(target))
    broken = []
    for url in products[:MAX_PRODUCT_LINKS]:
        try:
            code, body = fetch(url)
        except (OSError, ValueError):
            continue
        if code in (404, 410) or (code == 200 and 'page not found' in str(body).lower()[:4000]):
            broken.append(url)
    return ok, bad, broken


def live_tags(base, fetch, db_path=None):
    """P3-H-1: {'google'|'bing'|'pinterest': 'live' | 'missing'} for each verification code the owner saved, read from the LIVE
    home page head (what Search Console / Bing read). Engines without a saved code are left out."""
    import google_verification
    tags = {engine: tag(db_path) for engine, (_name, _key, tag, _save) in google_verification.ENGINES.items()}
    tags = {k: v for k, v in tags.items() if v}
    if not tags:
        return {}
    try:
        code, body = fetch(base + '/')
    except (OSError, ValueError):
        code, body = 0, ''
    head = str(body).split('</head>')[0] if code == 200 else ''
    return {k: ('live' if v in head else 'missing') for k, v in tags.items()}


def seo_files_live(base, fetch):
    """Q3-A-1: the LIVE robots.txt + sitemap.xml are valid ([] = fine).
    robots.txt: answers 200, has 'Sitemap: <base>/sitemap.xml', does not block the whole site.
    sitemap.xml: answers 200, parses as a sitemaps.org <urlset> with at least one <loc>, every <loc> on our base."""
    import xml.etree.ElementTree as ET
    problems = []
    try:
        code, body = fetch(base + '/robots.txt')
    except (OSError, ValueError):
        code, body = 0, ''
    lines = [line.strip() for line in str(body).splitlines()]
    if code != 200:
        problems.append(f'robots.txt not 200 ({code or "no answer"})')
    else:
        if 'Sitemap: ' + base + '/sitemap.xml' not in lines:
            problems.append('robots.txt: no Sitemap line')
        if any(re.fullmatch(r'Disallow:\s*/', line, re.I) for line in lines):
            problems.append('robots.txt blocks the whole site')
    try:
        code, body = fetch(base + '/sitemap.xml')
    except (OSError, ValueError):
        code, body = 0, ''
    if code != 200:
        problems.append(f'sitemap.xml not 200 ({code or "no answer"})')
        return problems
    namespace = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    try:
        root = ET.fromstring(str(body).encode('utf-8'))
    except ET.ParseError:
        return problems + ['sitemap.xml is not valid XML']
    if root.tag != namespace + 'urlset':
        return problems + ['sitemap.xml has no <urlset>']
    import site_sharing
    problems += site_sharing.sitemap_problems(root)
    locs = [(loc.text or '').strip() for loc in root.iter(namespace + 'loc')]
    if not locs:
        problems.append('sitemap.xml lists no pages')
    elif any(not loc.startswith(base + '/') for loc in locs):
        problems.append('sitemap.xml has a link outside the site')
    return problems


def product_pages(urls):
    """Q3-A-1: the product pages among page URLs (listed-N and sample-N pages)."""
    return [u for u in urls if re.search(r'/(?:listed|sample)-\d+/$', u)]


def verify_lines(db_path=None, products_dir=None):
    """Lines for /site verify (status): per engine, saved -> in the prepared site -> live -> what to click."""
    import google_verification
    import selltest
    codes = {'google': google_verification.meta(db_path), 'bing': google_verification.bing_meta(db_path)}
    home = selltest.products_root(products_dir) / 'listed-site' / 'index.html'
    prepared = home.read_text(encoding='utf-8') if home.is_file() else ''
    live = saved(db_path).get('verify') or {}
    lines = []
    for engine, name, where in (('google', 'Google', 'Search Console'), ('bing', 'Bing', 'Bing Webmaster Tools')):
        if not codes[engine]:
            lines.append(f'{name}: code ledu → /site verify {engine} CODE')
        elif live.get(engine) == 'live':
            lines.append(f'{name}: tag LIVE ✅ → {where} lo Verify nokkandi')
        elif codes[engine] in prepared:
            lines.append(f'{name}: tag site build lo undi; publish ayyaka LIVE check (/site status)')
        else:
            lines.append(f'{name}: code save ayyindi; next site build lo tag vastundi')
    return lines


def todays_pages(urls, day, most=MAX_PAGES):
    """Home and every product page each day; of all other pages (almost 500 since push140) the next part each day, so that every page of
    the site is opened within a few days instead of only the first 80 for ever."""
    urls = list(dict.fromkeys(urls))
    if len(urls) <= most:
        return urls
    products = set(product_pages(urls))
    first = [u for i, u in enumerate(urls) if i == 0 or u in products][:most - 20]
    rest = [u for u in urls if u not in set(first)]
    size = most - len(first)
    parts = -(-len(rest) // size)
    start = day.toordinal() % parts * size
    return first + rest[start:start + size]


def run(db_path=None, fetch=None, site_dir=None, now=None):
    """Run the whole launch check and save it. Returns the saved row."""
    import gumroad_autolist as auto
    import selltest
    import selltest_site
    import site_seo
    site = Path(site_dir) if site_dir else selltest.products_root(None) / 'listed-site'
    base = selltest_site.base_url(db_path)
    urls = site_seo.sitemap_urls(site)
    if base + '/' not in urls:
        urls = [base + '/'] + urls
    import datetime as dt
    urls = todays_pages(urls, dt.date.fromisoformat(auto.local_day(now)))
    if fetch is None:
        import site_health
        fetch = site_health.http_get
    sharing = []
    ok, bad, broken = live_check(urls, fetch, sharing)
    seo = seo_files_live(base, fetch)
    import site_sharing
    seo += sharing + site_sharing.local_problems(site, base)
    try:
        code, body = fetch(base+'/404.html')
    except (OSError, ValueError):
        code, body = 0, ''
    if code != 200 or 'Browse the store' not in str(body):
        seo.append('404.html unavailable or store link missing')
    import pinterest_rss   # S1-G-1: the Pinterest feeds must really open on the public site
    pinterest_rss.live_check(db_path, fetch)
    feed_problem = pinterest_rss.live_problem(db_path)
    if feed_problem:
        seo.append(feed_problem)
    verify = live_tags(base, fetch, db_path)
    mobile = mobile_problems(site) if site.is_dir() else ['prepared site missing']
    missing = missing_pages(site) if site.is_dir() else list(REQUIRED)
    text = cowork_text()
    product_urls = product_pages(urls)
    row = {'day': auto.local_day(now), 'pages_ok': len(ok), 'pages_bad': bad[:10], 'products_broken': broken[:10],
           'product_pages': len(product_urls), 'product_pages_ok': len([u for u in product_urls if u in ok]),
           'seo': seo, 'mobile': mobile[:10], 'missing': missing, 'cowork_used': text['used'],
           'cowork_held': text['held'], 'verify': verify, 'ok': not (bad or broken or seo or mobile or missing)}
    auto.put(STATE_KEY, row, db_path)
    return row


def saved(db_path=None):
    import gumroad_autolist as auto
    row = auto.get(STATE_KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def status_line(db_path=None):
    """ONE line for /site status ('' before the first launch check)."""
    row = saved(db_path)
    if not row:
        return ''
    if row.get('ok'):
        return (f"Launch check {row.get('day', '')}: ✅ {row.get('pages_ok', 0)} pages 200 "
                f"({row.get('product_pages_ok', 0)} product pages), sitemap + robots OK, phone layout OK")
    parts = []
    if row.get('pages_bad'):
        parts.append(f"{len(row['pages_bad'])} pages not 200")
    if row.get('products_broken'):
        parts.append(f"{len(row['products_broken'])} store links broken")
    if row.get('seo'):
        parts.append(row['seo'][0])
    if row.get('mobile'):
        parts.append(f"{len(row['mobile'])} phone problems")
    if row.get('missing'):
        parts.append('missing: ' + ', '.join(p.split('/')[0] for p in row['missing'][:3]))
    return f"Launch check {row.get('day', '')}: ❌ " + '; '.join(parts)


def card_lines(db_path=None):
    """Max 5 Tenglish lines with the result and the first things to fix."""
    row = saved(db_path)
    if not row:
        return []
    lines = [status_line(db_path)]
    for url in (row.get('pages_bad') or [])[:1]:
        lines.append('Page open avvatledu: ' + url)
    for url in (row.get('products_broken') or [])[:1]:
        lines.append('Store link broken: ' + url + ' (next build lo teesestanu)')
    for problem in (row.get('mobile') or [])[:1]:
        lines.append('Phone lo: ' + problem)
    for engine, state in (row.get('verify') or {}).items():
        if state == 'live':
            lines.append(('Google' if engine == 'google' else 'Bing') + ' tag LIVE ✅ → Verify nokkandi (/site verify)')
    if row.get('cowork_held'):
        lines.append('Cowork text gate lo aagindi (' + ', '.join(row['cowork_held']) + '); site own text vadutundi')
    return lines[:5]
