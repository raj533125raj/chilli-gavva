"""CUA-1 / CUA-2: is the public website really alive?

Read-only. After a publish request (a newer publish-content result than our last check) and once a day while
/site auto is ON, the robot reads the public site home page with ONE plain GET (no login, no cookies).

  404 or "Site not found"  -> 'off'   evening card: "Website off undi — GitHub Settings → Pages → Source =
                                      GitHub Actions (okkasari)". Shown the day it turns off, then Sundays only.
  200                      -> 'live'  evening card: "Website live ✅ <url>" once, the day it turns live.
  timeout / other code     -> 'error' no evening line (the next check tries again).

/site status shows the result and the exact missing step (Pages source, github-pages environment, last
publish-content result).
"""
import datetime as dt
import html
import re
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit, urlunsplit

STATE_KEY = 'site_health'
USER_AGENT = 'chilli-site-health/1.0 (+read-only home page check)'
OFF_LINE = 'Website ON cheyyaledu: GitHub → chilli-gavva → Settings → Pages → Source = GitHub Actions (okkasari)'
TOLD_KEY = 'site_setup_told'
NOT_FOUND_WORDS = ('site not found', "there isn't a github pages site here")


def _now(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def _stamp(now=None):
    return _now(now).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def http_get(url, timeout=15):
    """(status code, body text). One plain https GET, bounded; HTTP errors return their code."""
    if not str(url).startswith('https://'):
        raise OSError('https only')
    __import__('robot_visits').note(url, 'site_check')   # T5-K-1: our own reads are told apart from buyers
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(getattr(response, 'status', 200)), response.read(512 * 1024).decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(512 * 1024).decode('utf-8', 'replace')
        except OSError:
            body = ''
        finally:
            exc.close()
        return int(exc.code), body


MAX_PAGES = 60          # B12-C: bounded crawl of OUR OWN site only
MAX_PRODUCT_LINKS = 60  # one plain GET per Gumroad product link found on those pages
BROKEN_KEY = 'site_broken_links'
_SKIP_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.css', '.js', '.xml', '.txt', '.json', '.ico', '.zip', '.pdf')


def _plain(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path, '', ''))


def _product_link(url):
    parts = urlsplit(url)
    host = (parts.hostname or '').lower()
    return (parts.scheme == 'https' and (host == 'gumroad.com' or host.endswith('.gumroad.com'))
            and re.fullmatch(r'/l/[^/]+/?', parts.path or '') is not None)


def link_check(base, fetch):
    """B12-C: read every page of our public site (same base, at most MAX_PAGES) and every Gumroad product link on
    them (at most MAX_PRODUCT_LINKS), one plain GET each. Returns (pages OK, [broken urls])."""
    root = base.rstrip('/') + '/'
    queue, seen, pages, broken, products = [root], {root}, [], [], []
    while queue and len(pages) + len(broken) < MAX_PAGES:
        url = queue.pop(0)
        try:
            code, body = fetch(url)
        except (OSError, ValueError):
            code, body = 0, ''
        if classify(code, body) != 'live':
            broken.append(url)
            continue
        pages.append(url)
        for href in re.findall(r'href=["\']([^"\'#]+)', str(body)):
            target = urljoin(url, html.unescape(href).strip())
            if _product_link(target):
                if _plain(target) not in products:
                    products.append(_plain(target))
            elif target.startswith(root) and not urlsplit(target).query:
                clean = _plain(target)
                if clean not in seen and not clean.lower().endswith(_SKIP_EXT):
                    seen.add(clean)
                    queue.append(clean)
    for url in products[:MAX_PRODUCT_LINKS]:
        try:
            # T5-K-1: the small data address is enough to see that the product exists; the page only when that says no
            code, body = fetch(__import__('robot_visits').json_url(url) or url)
            if code != 200:
                code, body = fetch(url)
        except (OSError, ValueError):
            continue            # timeout: unknown, never called broken
        if code == 404 or code == 410 or (code == 200 and 'page not found' in str(body).lower()[:4000]):
            broken.append(url)
    return pages, broken


def broken_links(db_path=None):
    """Plain product links the last check found broken: the next site build leaves them out."""
    import gumroad_autolist as auto
    return {_plain(u) for u in (auto.get(BROKEN_KEY, [], db_path) or []) if isinstance(u, str)}


def classify(code, body):
    """'live' / 'off' / 'error' from one response."""
    text = str(body or '').lower()
    if code == 404 or any(word in text for word in NOT_FOUND_WORDS):
        return 'off'
    if code == 200:
        return 'live'
    return 'error'


def saved(db_path=None):
    import gumroad_autolist as auto
    row = auto.get(STATE_KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def due(db_path=None, now=None):
    """(True, why) when a check should run now: a publish result newer than the last check, or the daily check."""
    import gumroad_autolist as auto
    import site_seo
    row = saved(db_path)
    result = auto.get(site_seo.RESULT_KEY, None, db_path)
    if isinstance(result, dict) and str(result.get('ts') or '') > str(row.get('checked_ts') or ''):
        return True, 'after publish'
    if site_seo.auto_on(db_path) and row.get('day') != auto.local_day(now):
        return True, 'daily'
    return False, ''


def run(db_path=None, now=None, fetch=None):
    """Check the public home page when due. Returns the saved row (or None when nothing was checked)."""
    import gumroad_autolist as auto
    import selltest_site
    ok, why = due(db_path, now)
    if not ok:
        return None
    if fetch is None:
        import llm_provider_state   # offline tests never reach the real site
        if llm_provider_state.running_tests():
            return None
        fetch = http_get
    url = selltest_site.base_url(db_path) + '/'
    try:
        code, body = fetch(url)
        state = classify(code, body)
    except (OSError, ValueError) as exc:   # timeout, DNS, TLS: try again on the next check
        code, state = 0, 'error'
        why += ' (' + type(exc).__name__ + ')'
    previous = saved(db_path)
    day = auto.local_day(now)
    row = dict(previous, state=state, code=int(code or 0), url=url, day=day, checked_ts=_stamp(now), why=why)
    if state == 'off' and previous.get('state') != 'off':
        row['off_since'] = day
    if state == 'live' and previous.get('state') != 'live':
        row['live_since'] = day
        auto.put(TOLD_KEY, '', db_path)   # a later break is told again once
    if state == 'live' and (why.startswith('after publish') or 'pages' not in previous):
        pages, broken = link_check(url.rstrip('/'), fetch)   # B12-C: every page + product link, after a publish
        row.update(pages=len(pages), broken=len(broken), links_day=day)
        auto.put(BROKEN_KEY, [u for u in broken if _product_link(u)], db_path)
        try:   # P3-C-1: launch-day check (every sitemap URL 200, required pages, phone layout, Cowork text)
            import site_launch_check
            site_launch_check.run(db_path, fetch, now=now)
        except (OSError, ValueError, KeyError):
            pass
    auto.put(STATE_KEY, row, db_path)
    return row


def setup_missing(db_path=None):
    """True when the robot can see the Pages setup is missing: the last publish run's preflight skipped the deploy
    (site_seo 'setup_missing'), or the public URL answers 404 / 'Site not found'."""
    import gumroad_autolist as auto
    import site_seo
    row = saved(db_path)
    if row.get('state') == 'live':
        return False
    result = auto.get(site_seo.RESULT_KEY, None, db_path)
    return (isinstance(result, dict) and result.get('state') == 'setup_missing') or row.get('state') == 'off'


def evening_line(db_path=None, now=None):
    """B11-C-1: one short line for the evening card ('' when there is nothing new to say).
    Setup missing -> OFF_LINE the first evening the robot knows it, then Sundays only.
    Live -> 'Website live ✅ <url>' the day it turns live."""
    import gumroad_autolist as auto
    import notification_hours
    row = saved(db_path)
    day = auto.local_day(now)
    if row.get('state') == 'live':
        if 'pages' in row and row.get('links_day') == day and (row.get('live_since') == day or row.get('broken')):
            if row.get('broken'):
                return (f"Website: {row['pages']} pages, {row['broken']} broken links — next build lo teesestanu "
                        "(/site status)")
            return f"Website live ✅ {str(row.get('url') or '').rstrip('/')} — {row['pages']} pages, 0 broken"
        return ('Website live ✅ ' + str(row.get('url') or '').rstrip('/')) if row.get('live_since') == day else ''
    if not setup_missing(db_path):
        return ''
    told = auto.get(TOLD_KEY, '', db_path)
    if not told or told == day:
        if not told:
            auto.put(TOLD_KEY, day, db_path)
        return OFF_LINE
    return OFF_LINE if notification_hours.local_now(now).weekday() == 6 else ''


def missing_step(db_path=None):
    """The exact next setup step, from the last check and the last publish-content result."""
    import gumroad_autolist as auto
    import site_seo
    row = saved(db_path)
    result = auto.get(site_seo.RESULT_KEY, None, db_path)
    state = result.get('state') if isinstance(result, dict) else None
    if row.get('state') == 'live':
        return ''
    if state == 'setup_missing':
        return ('Pages preflight: setup ledu. GitHub → chilli-gavva → Settings → Pages → Source = GitHub Actions '
                '(okkasari); tarvata robot malli publish chestundi')
    if state is None and site_seo.auto_on(db_path):   # B11-H-1: never ask for /site auto on when it is ON
        return 'Site auto ON ✅; robot next run lo publish chestundi, tarvata /site status chudandi'
    if state is None:
        return ('publish-content inka run avvaledu: /site auto on pampandi (leda GitHub → Actions → '
                'publish-content → Run workflow, publish_approved tick)')
    if state == 'failed':
        return ('publish-content FAIL: GitHub Settings → Environments → github-pages → main branch allow cheyandi; '
                'Settings → Pages → Source = GitHub Actions')
    if state in ('started', 'running'):
        return 'publish-content jarugutondi: 5 nimishalu aagi /site status malli chudandi'
    if row.get('state') == 'off':
        return 'publish-content green, kani site 404: GitHub Settings → Pages → Source = GitHub Actions (okkasari)'
    return ''


def status_lines(db_path=None):
    """Lines for /site status: the last check and (when not live) the missing step."""
    row = saved(db_path)
    words = {'live': 'LIVE ✅', 'off': 'OFF ❌ (404 / Site not found)', 'error': 'check fail (timeout/error)'}
    if row.get('state'):
        lines = [f"Website check: {words.get(row['state'], row['state'])} {row.get('day', '')}"]
        if 'pages' in row:
            lines.append(f"Links check {row.get('links_day', '')}: {row['pages']} pages, {row.get('broken', 0)} broken")
    else:
        lines = ['Website check: inka jaragaledu']
    try:
        import site_launch_check
        launch = site_launch_check.status_line(db_path)
        if launch and row.get('state') == 'live':
            lines.append(launch)
    except (OSError, ValueError):
        pass
    step = missing_step(db_path)
    if step:
        lines.append('Missing step: ' + step)
    return lines


def probe(db_path=None, now=None, fetch=None, notify_verification=True):
    """X26-C: one request per robot run; notify once from observed evidence.

    Daily/deploy deep audits remain available via run(); routine probes never crawl.
    A Pages-enabled timestamp may be supplied by the deploy observer; otherwise the
    first observed 404 while auto is on starts the conservative three-day clock.
    """
    import gumroad_autolist as auto
    import selltest_site
    import site_seo
    import message_diet
    if fetch is None:
        import llm_provider_state
        if llm_provider_state.running_tests():
            return None
        fetch = http_get
    url = selltest_site.base_url(db_path).rstrip('/')+'/'
    try:
        code, body = fetch(url)
    except (OSError, ValueError):
        code, body = 0, ''
    previous = saved(db_path)
    state = classify(code, body)
    row = dict(previous, state=state, code=code, url=url, day=auto.local_day(now), checked_ts=_stamp(now), why='run probe')
    if state == 'live':
        import verification_paste
        verification_paste.observe(body, db_path, now, notify=notify_verification)
        if previous.get('state') != 'live':
            row['live_since'] = auto.local_day(now)
        if not auto.get('site_first_live_told', False, db_path):
            message_diet.enqueue('Website live ✅ '+url+'\nNext: /setup', db_path, now)
            auto.put('site_first_live_told', True, db_path)
        row.pop('probe_off_since', None)
    elif code == 404 and site_seo.auto_on(db_path):
        since = previous.get('probe_off_since') or auto.get('pages_on_at', '', db_path) or _stamp(now)
        row['probe_off_since'] = since
        try:
            elapsed = _now(now) - dt.datetime.fromisoformat(since.replace('Z', '+00:00'))
        except (ValueError, TypeError):
            elapsed = dt.timedelta(0)
        if elapsed >= dt.timedelta(days=3) and not auto.get('site_404_three_days_told', False, db_path):
            message_diet.enqueue('Website 3 rojulu 404: GitHub → Settings → Pages → Source = GitHub Actions; Actions → publish-content latest run check cheyandi. /setup', db_path, now)
            auto.put('site_404_three_days_told', True, db_path)
    auto.put(STATE_KEY, row, db_path)
    return row
