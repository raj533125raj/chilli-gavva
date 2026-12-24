"""V6-F: once a day the robot walks through our shop and website like a buyer. Read-only, no login, no cookies.

At most 40 polite requests: shop page, five product pages in turn, website home, ten pages in turn, feed, free files and
the channel page. It looks at what a buyer needs: does the page open, is the picture there, is the name ours, is a price
shown, is the file the size we made, does the buy button lead to our shop, is a word of another product on the page, do
links work.

run(db_path, now)          plug point of cowork_channel.robot_day; the first robot run of a day does the walk
evening_line(db_path, now) one line, only when a buyer would stumble and only when it is new
wanted(db_path)            product ids the guarded repair (listing_repairs) should take first
"""
import datetime as dt
import html
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

STATE = 'live_check'
MAX_REQUESTS = 40
PRODUCTS, PAGES, FILES = 5, 10, 2
KEEP_DAYS = 14
PAUSE = 1.0           # seconds between two requests
AGENT = 'chilli-live-check/1.0 (+read-only daily check of our own pages)'
FILE_LINK = re.compile(r'\.(?:pdf|xlsx|csv|zip|docx|ics)$', re.I)
STARTS = {'pdf': b'%PDF', 'xlsx': b'PK', 'zip': b'PK', 'docx': b'PK', 'ics': b'BEGIN:VCALENDAR'}
BOT_WALL = re.compile(r'(?i)just a moment|verify you are human|cf-challenge|attention required')
# What a buyer would stumble over (owner words) and who can repair it. 'robot': the guarded repair or the next site build.
WORDS = {
    'shop_closed': ('shop page open avvaledu', 'owner'),
    'shop_empty': ('shop page lo products levu', 'owner'),
    'shop_picture': ('shop page lo picture leni product undi', 'robot'),
    'closed': ('product page open avvaledu', 'robot'),
    'hidden': ('product page lo buy cheyyaleru', 'robot'),
    'picture': ('product page lo picture ledu', 'robot'),
    'price': ('product page lo price ledu', 'owner'),
    'other': ('product page lo vere product peru undi', 'robot'),
    'site_closed': ('website open avvaledu', 'owner'),
    'page_closed': ('website page open avvaledu', 'robot'),
    'page_picture': ('website page lo picture kanipinchatledu', 'robot'),
    'button': ('website buy button tappu chotuki veltondi', 'robot'),
    'file': ('free file open avvaledu', 'robot'),
    'feed': ('website feed chadavadam avvaledu', 'robot'),
    'channel': ('Telegram channel page khaaliga undi', 'owner'),
}
QUIET = {'name', 'size'}   # repaired without telling the owner: a buyer does not stumble over them
STEPS = {
    'shop_closed': 'Gumroad app lo shop page open cheyandi',
    'shop_empty': 'Gumroad → Settings → Profile → Products section chudandi',
    'price': 'Gumroad → Products → ee product → Price chudandi',
    'site_closed': '/site status chudandi',
    'channel': '/channel check pampandi',
}


class Stop(Exception):
    """The day's requests are used up."""


def http_get(url, timeout=20):
    """(status, type, bytes). One plain https GET of a public page."""
    import urllib.error
    import urllib.request
    if not str(url).startswith('https://'):
        raise OSError('https only')
    request = urllib.request.Request(url, headers={'User-Agent': AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, answer.headers.get('Content-Type', ''), answer.read(3 * 1024 * 1024)
    except urllib.error.HTTPError as problem:
        with problem:
            return problem.code, '', b''


class Walk:
    """Counts requests, waits between them, and leaves a place alone as soon as it says 'too many'."""

    def __init__(self, fetch, db_path=None, now=None, pause=PAUSE, sleep=time.sleep):
        self.fetch, self.db_path, self.now, self.pause, self.sleep = fetch, db_path, now, pause, sleep
        self.count, self.closed, self.seen, self.unknown, self.judged, self.ids = 0, set(), {}, 0, set(), {}

    def get(self, url):
        """(status, type, bytes); status 0 = not known (network, bot wall): never called broken."""
        url = str(url).split('#')[0]
        host = urlsplit(url).hostname or ''
        if url in self.seen:
            return self.seen[url]
        if host in self.closed:
            return 0, '', b''
        if self.count >= MAX_REQUESTS:
            raise Stop
        if self.count:
            self.sleep(self.pause)
        self.count += 1
        import robot_visits
        robot_visits.note(url, STATE, self.db_path, self.now)
        try:
            status, kind, body = self.fetch(url)
        except Exception:
            status, kind, body = 0, '', b''
        if status in (403, 429, 503) or status >= 500 or BOT_WALL.search(body[:3000].decode('utf-8', 'replace')):
            if status in (403, 429, 503) or status == 200:
                self.closed.add(host)
            status, body = 0, b''
        if not status:
            self.unknown += 1
        self.seen[url] = (status, kind, body)
        return self.seen[url]

    def text(self, url):
        status, _kind, body = self.get(url)
        return status, body.decode('utf-8', 'replace')


def plain(text):
    """Letters and digits only: the shop changes hyphens and spaces."""
    return ' '.join(re.findall(r'[a-z0-9]+', html.unescape(str(text or '')).lower()))


def code_of(url):
    found = re.search(r'/l/([A-Za-z0-9_-]+)', str(url or ''))
    return found.group(1) if found else ''


def size_bytes(words):
    """'5.96 KB' -> 6103, None when the shop names no size."""
    found = re.fullmatch(r'\s*([\d.,]+)\s*(bytes?|KB|MB|GB)\s*', str(words or ''), re.I)
    if not found:
        return None
    try:
        return round(float(found[1].replace(',', '')) * {'b': 1, 'k': 1024, 'm': 1024 ** 2, 'g': 1024 ** 3}[found[2][0].lower()])
    except ValueError:
        return None


def page_data(text):
    found = re.search(r'data-page="([^"]+)"', text)
    try:
        return json.loads(html.unescape(found.group(1))).get('props') or {} if found else {}
    except (ValueError, AttributeError):
        return {}


def look_shop(walk, shop):
    status, text = walk.text(shop)
    if not status:
        return []
    walk.judged.add(shop)
    if status != 200:
        return [('shop_closed', shop, '')]
    cards = [card for section in page_data(text).get('sections') or [] if isinstance(section, dict)
             for card in (section.get('search_results') or {}).get('products') or [] if isinstance(card, dict)]
    if not cards and not re.search(r'/l/[A-Za-z0-9_-]+', text):
        return [('shop_empty', shop, '')]
    found = []
    for card in cards:                                      # a card without a picture is an empty folder sign in the shop
        address = str(card.get('url') or '').split('?')[0]
        if address.startswith('https://'):
            walk.judged.add('card ' + address)
            walk.ids[address] = str(card.get('id') or '')
            if not card.get('thumbnail_url'):
                found.append(('shop_picture', 'card ' + address, str(card.get('name') or '')))
    return found


def look_product(walk, row, names, size=None):
    """One product like a buyer sees it. names: {link code: our name} of every live product."""
    import robot_visits
    url, code = row['url'], code_of(row['url'])
    status, text = walk.text(robot_visits.json_url(url) or url)
    if not status:
        return []
    if status != 200:                                       # the data address may be gone while the page is fine
        status, text = walk.text(url)
        if not status or status == 200:
            return []
        walk.judged.add(url)
        return [('closed', url, row['name'])]
    try:
        product = json.loads(text)
    except ValueError:
        return []
    if not isinstance(product, dict) or not product.get('name'):
        return []
    walk.judged.add(url)
    walk.ids[url] = str(product.get('id') or '')
    found = []
    if product.get('is_published') is False:
        found.append('hidden')
    covers = [c for c in product.get('covers') or [] if isinstance(c, dict)]
    if not covers:
        found.append('picture')
    else:
        status, kind, body = walk.get(str(covers[0].get('url') or ''))
        if status and (status != 200 or kind and not kind.startswith(('image/', 'video/', 'application/octet')) or len(body) < 500):
            found.append('picture')
    if not (product.get('display_price') or product.get('price_formatted') or product.get('price_cents') is not None):
        found.append('price')
    if row['name'] and plain(product['name']) != plain(row['name']):
        found.append('name')
    # Another product's full name in the text, outside a link, is a copy mistake. Bundles name their parts on purpose.
    body = re.sub(r'(?is)<a\b.*?</a>', ' ', str(product.get('description_html') or ''))
    words = f" {plain(re.sub('<[^>]+>', ' ', body))} "
    own = f" {plain(product['name'])} "
    if 'bundle' not in own and any(len(name.split()) >= 3 and f' {name} ' in words and f' {name} ' not in own
                                   for other, name in names.items() if other != code):
        found.append('other')
    shown = next((size_bytes(a.get('value')) for a in product.get('attributes') or []
                  if isinstance(a, dict) and str(a.get('name')).lower() == 'size'), None)
    if size and shown and abs(shown - size) > max(1024, size * .02):
        found.append('size')
    return [(problem, url, str(product['name'])) for problem in found]


def links_of(text, base):
    out = []
    for target in re.findall(r'<a\b[^>]*\bhref=["\']([^"\'#]+)', text):
        target = urljoin(base, html.unescape(target).strip())
        if target.startswith('https://') and target not in out:
            out.append(target)
    return out


def look_page(walk, url, shop_host, codes, root):
    """One page of our website. Returns (problems, links)."""
    status, text = walk.text(url)
    if not status:
        return [], []
    walk.judged.add(url)
    if status != 200 or 'site not found' in text.lower():
        return [('site_closed' if url == root else 'page_closed', url, '')], []
    found = []
    pictures = [urljoin(url, html.unescape(src)) for src in re.findall(r'<img\b[^>]*\bsrc=["\']([^"\']+)', text)]
    pictures = [src for src in pictures if src.startswith('https://') and src not in walk.seen]
    if pictures:
        status, kind, body = walk.get(pictures[0])
        if status and (status != 200 or len(body) < 100):
            found.append(('page_picture', url, ''))
    links = links_of(text, url)
    for link in links:
        host = urlsplit(link).hostname or ''
        if '/l/' in urlsplit(link).path and host.endswith('gumroad.com'):
            if host != shop_host or codes and code_of(link) not in codes:
                found.append(('button', url, code_of(link)))
                break
    return found, links


def look_file(walk, url):
    status, _kind, body = walk.get(url)
    if not status:
        return []
    walk.judged.add(url)
    start = STARTS.get(urlsplit(url).path.rsplit('.', 1)[-1].lower(), b'')
    return [] if status == 200 and len(body) > 20 and body.startswith(start) else [('file', url, '')]


def look_feed(walk, url):
    import xml.etree.ElementTree as tree
    status, _kind, body = walk.get(url)
    if not status:
        return []
    walk.judged.add(url)
    try:
        good = status == 200 and b'<!ENTITY' not in body and tree.fromstring(body).tag.rsplit('}', 1)[-1] in ('rss', 'feed')
    except tree.ParseError:
        good = False
    return [] if good else [('feed', url, '')]


def look_channel(walk, name):
    status, text = walk.text('https://t.me/s/' + name.lstrip('@'))
    if not status:
        return []
    address = 'https://t.me/' + name.lstrip('@')
    walk.judged.add(address)
    return [] if status == 200 and 'tgme_widget_message' in text else [('channel', address, '')]


def may_read(walk, host):
    """The shop's own robots.txt decides; unreachable means a plain read of a public page is fine."""
    import public_store

    def fetch(url):
        status, text = walk.text(url)
        if status != 200:
            raise OSError('no robots.txt')
        return text
    return public_store.allowed_by_robots(f'https://{host}/', fetch)


def in_turn(items, start, count):
    """count items from start on, round and round; and where to start tomorrow."""
    if not items:
        return [], 0
    start %= len(items)
    taken = (items[start:] + items[:start])[:count]
    return taken, (start + len(taken)) % len(items)


def our_products(db_path=None):
    """Live single packs: [{'aid', 'url', 'name', 'id'}] from the robot's own receipts."""
    import gumroad_autolist as auto
    rows = []
    for aid, row in sorted(auto.records(db_path).items()):
        if row['state'] == 'listed' and code_of(row['url']) and str(row['url']).startswith('https://'):
            rows.append({'aid': aid, 'url': row['url'].split('?')[0], 'name': row['title'] or '', 'id': str(row['product_id'] or '')})
    return rows


def made_size(aid, products_dir=None):
    import product_builder
    root = Path(products_dir or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR) / 'upload'
    found = list(root.glob(f'{int(aid)}-*/product.zip'))
    return found[0].stat().st_size if len(found) == 1 else None


def channel_name(db_path=None):
    try:
        import public_channel
        return public_channel.username(db_path) or ''
    except Exception:
        return ''


def walk_once(db_path=None, now=None, fetch=None, products_dir=None, turn=None, sleep=time.sleep):
    """The whole walk. Returns {'requests', 'unknown', 'problems': [[problem, address, name]], 'turn'}."""
    import selltest_site
    turn = dict(turn or {})
    walk = Walk(fetch or http_get, db_path, now, sleep=sleep)
    rows = our_products(db_path)
    codes = {code_of(row['url']): plain(row['name']) for row in rows}
    hosts = [urlsplit(row['url']).hostname for row in rows]
    shop_host = max(set(hosts), key=hosts.count) if hosts else ''
    root = selltest_site.base_url(db_path).rstrip('/') + '/'
    problems = []
    try:
        if shop_host and not may_read(walk, shop_host):
            walk.closed.add(shop_host)
        if shop_host:
            problems += look_shop(walk, f'https://{shop_host}/')
        taken, turn['products'] = in_turn(rows, int(turn.get('products', 0)), PRODUCTS)
        for row in taken:
            problems += look_product(walk, row, codes, made_size(row['aid'], products_dir))
        # Bundles, samples and hand-made products are not in the receipts, so only the shop's address is judged.
        found, links = look_page(walk, root, shop_host, (), root)
        problems += found
        if links:
            _status, listing = walk.text(root + 'sitemap.xml')
            pages = [html.unescape(u) for u in re.findall(r'<loc>\s*([^<\s]+)', listing)] or links
            pages = sorted({u for u in pages if u.startswith(root) and u != root and not FILE_LINK.search(u)
                            and not u.endswith(('.xml', '.txt', '.png', '.jpg', '.json'))})
            todo, turn['pages'] = in_turn(pages, int(turn.get('pages', 0)), PAGES)
            files = [u for u in links if u.startswith(root) and FILE_LINK.search(u)]
            for url in todo:
                found, more = look_page(walk, url, shop_host, (), root)
                problems += found
                files += [u for u in more if u.startswith(root) and FILE_LINK.search(u) and u not in files]
            home = walk.seen.get(root, (0, '', b''))[2].decode('utf-8', 'replace')
            feed = re.search(r'<link\b[^>]*type=["\']application/(?:rss|atom)\+xml["\'][^>]*>', home)
            address = re.search(r'href=["\']([^"\']+)', feed.group(0)) if feed else None
            if address:
                problems += look_feed(walk, urljoin(root, html.unescape(address.group(1))))
            some, turn['files'] = in_turn(files, int(turn.get('files', 0)), FILES)
            for url in some:
                problems += look_file(walk, url)
        name = channel_name(db_path)
        if name:
            problems += look_channel(walk, name)
    except Stop:
        pass
    return {'requests': walk.count, 'unknown': walk.unknown, 'problems': [list(p) for p in problems],
            'judged': sorted(walk.judged), 'ids': walk.ids, 'turn': turn}


def run(db_path=None, now=None, fetch=None, products_dir=None, sleep=time.sleep):
    """Once a day; first hand over the lines another step could not save (V6-E). Returns the saved result."""
    import gumroad_autolist as auto
    if os.environ.get('RUNNER_TEMP'):
        import run_failure
        run_failure.deliver_notes(Path(os.environ['RUNNER_TEMP']) / 'robot-failure-state.json', db_path, now)
    day = auto.local_day(now)
    old = auto.get(STATE, {}, db_path) or {}
    if old.get('day') == day or fetch is None and os.environ.get('CHILLI_TEST') == '1':
        return old
    # The day is taken before the walk: a crash in the middle never makes a second walk today.
    auto.put(STATE, dict(old, day=day), db_path)
    result = walk_once(db_path, now, fetch, products_dir, old.get('turn'), sleep)
    # A problem on a page that was not visited today stays open until that page is seen again, at most KEEP_DAYS.
    oldest = (dt.date.fromisoformat(day) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    keep = [p for p in old.get('open') or [] if p[1] not in result['judged'] and p[3] >= oldest]
    today = [p + [day] for p in result['problems']]
    still = {(p[0], p[1]) for p in today + keep}
    told = [t for t in old.get('told') or [] if tuple(t) in still]
    saved = dict(day=day, requests=result['requests'], unknown=result['unknown'], turn=result['turn'],
                 open=(today + keep)[:60], told=told,
                 ids={**(old.get('ids') or {}), **result['ids']})
    auto.put(STATE, saved, db_path)
    if fetch is None:
        weekly_pictures(db_path, now, products_dir)
    return saved


def stumbles(db_path=None):
    import gumroad_autolist as auto
    return [p for p in (auto.get(STATE, {}, db_path) or {}).get('open') or [] if p[0] in WORDS]


def wanted(db_path=None):
    """Store ids of products (also bundles) whose page the guarded repair should take first today."""
    import gumroad_autolist as auto
    saved = auto.get(STATE, {}, db_path) or {}
    ids = {**(saved.get('ids') or {}), **{row['url']: row['id'] for row in our_products(db_path) if row['id']}}
    found = [ids.get(p[1].removeprefix('card '), '') for p in saved.get('open') or []
             if p[0] in ('shop_picture', 'picture', 'name', 'other', 'hidden')]
    return list(dict.fromkeys(i for i in found if i))


def _new(db_path):
    import gumroad_autolist as auto
    told = {tuple(t) for t in (auto.get(STATE, {}, db_path) or {}).get('told') or []}
    order = list(WORDS)
    return sorted((p for p in stumbles(db_path) if (p[0], p[1]) not in told), key=lambda p: (WORDS[p[0]][1] != 'owner', order.index(p[0])))


def evening_line(db_path=None, now=None):
    """'' or one short line. The owner's own step comes first; the rest is the robot's work."""
    fresh = _new(db_path)
    if not fresh:
        return ''
    problem, url, name = fresh[0][:3]
    words, who = WORDS[problem]
    place = f' ({name[:40].rstrip()})' if name and problem != 'button' else ''
    more = f' + {len(fresh) - 1} more' if len(fresh) > 1 else ''
    return f"Buyer check: {words}{place}{more} — " + (STEPS[problem] if who == 'owner' else 'robot fix chestundi')


def mark_reported(db_path=None):
    import gumroad_autolist as auto
    saved = auto.get(STATE, {}, db_path) or {}
    if saved:
        saved['told'] = [[p[0], p[1]] for p in stumbles(db_path)]
        auto.put(STATE, saved, db_path)


# ---- V6-F-3: how a phone sees the shop and the website, once a week -----------------------------
def picture_folder(products_dir=None):
    import product_builder
    return Path(products_dir or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR) / 'live-check'


def phone_picture(url, target, browser=None, limit=60):
    """One page of ours in a real browser with the width of a phone; False when it could not be drawn."""
    import shutil
    import subprocess
    import tempfile
    import shop_page
    browser = browser or shop_page._chrome()
    if not browser or not str(url).startswith('https://'):
        return False
    with tempfile.TemporaryDirectory(prefix='chilli-phone-', ignore_cleanup_errors=True) as tmp:
        raw = Path(tmp) / 'page.png'
        work = subprocess.Popen([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
                                 '--disable-background-networking', f"--user-data-dir={Path(tmp) / 'profile'}", '--window-size=500,1080',
                                 '--virtual-time-budget=8000', f'--screenshot={raw}', url],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        size, end = -1, time.monotonic() + limit
        while work.poll() is None and time.monotonic() < end:
            now = raw.stat().st_size if raw.is_file() else -1
            if now > 0 and now == size:
                break                      # the picture is complete; the browser itself often stays open longer
            size = now
            time.sleep(.5)
        if work.poll() is None:
            work.kill()
        work.wait()
        if not raw.is_file() or not raw.stat().st_size:
            return False
        from PIL import Image
        with Image.open(raw) as picture:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            fresh = Path(target).with_suffix('.new')
            picture.convert('RGB').save(fresh, 'JPEG', quality=80, optimize=True)
        shutil.move(fresh, target)
    return True


def weekly_pictures(db_path=None, now=None, products_dir=None, draw=None):
    """Two pictures, at most every seven days. Returns the new files; [] when nothing is due or no browser is here."""
    import gumroad_autolist as auto
    import selltest_site
    import shop_page
    day = dt.date.fromisoformat(auto.local_day(now))
    last = auto.get(STATE + '_pictures', '', db_path) or ''
    if last and (day - dt.date.fromisoformat(last)).days < 7 or draw is None and not shop_page._chrome():
        return []
    hosts = [urlsplit(row['url']).hostname for row in our_products(db_path)]
    if not hosts:
        return []
    auto.put(STATE + '_pictures', day.isoformat(), db_path)      # taken first: a browser that hangs does so once a week
    done = []
    for name, url in (('phone-shop.jpg', f'https://{max(set(hosts), key=hosts.count)}/'),
                      ('phone-website.jpg', selltest_site.base_url(db_path).rstrip('/') + '/')):
        target = picture_folder(products_dir) / name
        if (draw or phone_picture)(url, target):
            done.append(target)
    return done


def card(db_path=None, products_dir=None):
    """(text, [pictures]) for /health shop."""
    import gumroad_autolist as auto
    saved = auto.get(STATE, {}, db_path) or {}
    pictures = [p for p in (picture_folder(products_dir) / n for n in ('phone-shop.jpg', 'phone-website.jpg')) if p.is_file()]
    if not saved.get('day'):
        return 'Buyer check inka jaragaledu; robot next run lo chestundi.\nNext: repu /health shop chudandi.', pictures
    rows = sorted(stumbles(db_path), key=lambda p: WORDS[p[0]][1] != 'owner')
    lines = [f"Buyer check {saved['day']}: {saved.get('requests', 0)} pages chusanu" +
             (f", {saved['unknown']} teliyaledu (network)" if saved.get('unknown') else '')]
    for problem, url, name in (row[:3] for row in rows[:3]):
        words, who = WORDS[problem]
        lines.append('- ' + words + (f' ({name[:40].rstrip()})' if name and problem != 'button' else f' ({urlsplit(url).path[-40:]})')
                     + ('' if who == 'owner' else ': robot fix chestundi'))
    if not rows:
        lines.append('Buyer ki ibbandi emi kanipinchaledu \u2705')
    if len(rows) > 3:
        lines[0] += f'; motham {len(rows)}'
    step = STEPS[rows[0][0]] if rows and WORDS[rows[0][0]][1] == 'owner' else 'emi cheyyakkarledu'
    return '\n'.join(lines + [f'Next: {step}.']), pictures
