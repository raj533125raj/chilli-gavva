"""T5-B-1: 30 days of channel posts worth following, one planned post a day.

Mix (from what we really have, nothing invented):
  tip      an approved Cowork tip with a drawn picture (channel_art)
  free     a free tool or printable (share_items.json when it exists, else the live free tools of our site)
  product  a listed, not-hidden product with 3 real pictures and one tracked link
Rules, all checked again right before each send:
  * at most every THIRD channel post is a product, counted over ALL channel senders (channel_log);
  * no repeated or nearly repeated text, words of a season only in that season, no same topic twice in a row;
  * the owner first sees the next 7 posts as ONE album; nothing goes out on that day or before it;
  * /channel on, Autolist ON, robot not paused, owner quiet hours, the shared 3-posts-a-day limit;
  * an unclear delivery is never repeated.
"""
import datetime as dt
import hashlib
import json
import re
import tempfile
from pathlib import Path

import gumroad_autolist as auto
import public_channel

ROOT = Path(__file__).resolve().parent
STATE = 'channel_plan'
DAYS, ALBUM = 30, 7
SHARE_FILES = (ROOT / 'share_items.json', ROOT / 'site' / 'share_items.json')
TOOLS = {   # the free tools already in site/tools: (title, one line)
    'tools/study-hours-planner/': ('Study hours planner', 'Split your study hours over the days you have left.'),
    'tools/budget-50-30-20/': ('50/30/20 budget split', 'Type your monthly amount and see the three parts.'),
    'tools/freelance-hourly-rate/': ('Freelance hourly rate helper', 'Work out an hourly rate from your own numbers.'),
    'tools/invoice-late-fee/': ('Invoice late fee helper', 'Check what a late fee would be before you write the reminder.'),
}
SEASON_WORDS = [(r'year-end|end of the year', {12}), (r'new[- ]year', {12, 1}), (r'\bjanuary\b', {12, 1}),
                (r'\bfebruary\b', {2}), (r'\bmarch\b', {3}), (r'\bdecember\b', {12}), (r'holiday|christmas', {11, 12}),
                (r'before a new term', {1, 8, 9}), (r'back[- ]to[- ]school', {7, 8, 9})]


# ---- storage -----------------------------------------------------------------------------------------
def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS channel_plan (n INTEGER PRIMARY KEY, kind TEXT NOT NULL, ref TEXT NOT NULL, '
                 'text TEXT NOT NULL, link TEXT NOT NULL, picture TEXT NOT NULL, state TEXT NOT NULL, day TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS channel_log (id INTEGER PRIMARY KEY, day TEXT NOT NULL, product INTEGER NOT NULL)')
    return conn


def _state(db_path=None):
    value = auto.get(STATE, {}, db_path)
    return value if isinstance(value, dict) else {}


def active(db_path=None):
    """True once the owner switched the channel on the new way; the older one-by-one tip queues then rest."""
    return bool(_state(db_path))


def rows(db_path=None, state='waiting'):
    with connect(db_path) as conn:
        found = conn.execute('SELECT n,kind,ref,text,link,picture FROM channel_plan WHERE state=? ORDER BY n', (state,)).fetchall()
    return [dict(zip(('n', 'kind', 'ref', 'text', 'link', 'picture'), row)) for row in found]


def _mark(n, state, day, db_path=None):
    with connect(db_path) as conn:
        conn.execute('UPDATE channel_plan SET state=?,day=? WHERE n=?', (state, day, n))


# ---- the "every third post" rule, shared by every sender ------------------------------------------------
def log(product, db_path=None, now=None):
    with connect(db_path) as conn:
        conn.execute('INSERT INTO channel_log(day,product) VALUES(?,?)', (auto.local_day(now), int(bool(product))))


def product_allowed(db_path=None):
    """True when the last two channel posts were not products. Without the plan the older rules stay as they are."""
    if not active(db_path):
        return True
    with connect(db_path) as conn:
        last = [r[0] for r in conn.execute('SELECT product FROM channel_log ORDER BY id DESC LIMIT 2')]
    return len(last) == 2 and not any(last)


# ---- choosing --------------------------------------------------------------------------------------------
def _words(text):
    return {w for w in re.findall(r'[a-z]{4,}', str(text).lower())
            if w not in {'your', 'with', 'each', 'that', 'this', 'from', 'then', 'them', 'when', 'before', 'once', 'keep', 'write'}}


def near(a, b):
    """The same tip in other words: half of the shorter one's real words are shared."""
    a, b = _words(a), _words(b)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= .5


def in_season(text, day):
    low = str(text).lower()
    if any(re.search(rx, low) and day.month not in months for rx, months in SEASON_WORDS):
        return False
    return all(int(year) == day.year and int(month) == day.month for year, month in re.findall(r'\b(20\d\d)-(\d\d)\b', low))


def _sent_texts(db_path=None):
    out = []
    with connect(db_path) as conn:
        for table in ('channel_queue', 'channel_tips', 'channel_plan'):
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                out += [r[0] for r in conn.execute(f'SELECT text FROM {table}')]
    return out


def _tips(db_path=None):
    import channel_queue
    out = []
    for post in channel_queue.waiting(db_path):
        if not post['codes'] and not post['always']:
            text = re.sub(r'^Tip \d+:\s*', '', post['text'])
            if channel_queue.truth_ok(text):
                out.append(dict(kind='tip', ref=post['key'], text=text, link='', picture=''))
    return out


def _inside(url, base):
    return str(url).startswith(base.rstrip('/') + '/') and not re.search(r'[\s<>"@]', str(url))


def free_items(db_path=None, files=None):
    """Free tools and printables with a link on OUR site, only while the site is really live."""
    import channel_queue
    import selltest_site
    import site_health
    if site_health.saved(db_path).get('state') != 'live':
        return []
    base = selltest_site.base_url(db_path)
    raw = []
    for path in files or SHARE_FILES:
        try:
            data = json.loads(Path(path).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        raw = data if isinstance(data, list) else data.get('items', []) if isinstance(data, dict) else []
        break
    if not raw:                                              # U4-H-1: every free printable of the site is one post, then the tools
        import free_printables
        raw = [{'title': p['short'], 'line': p['line'], 'link': f"{base.rstrip('/')}/printables/{p['slug']}/"} for p in free_printables.PRINTABLES]
        raw += [{'title': t, 'line': line, 'link': base.rstrip('/') + '/' + slug} for slug, (t, line) in TOOLS.items()]
    out = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        title = ' '.join(str(item.get('title') or '').split())
        line = ' '.join(str(item.get('line') or item.get('one_line') or item.get('text') or '').split())
        link = str(item.get('link') or item.get('url') or '')
        text = 'Free: ' + title + '. ' + line
        if title and line and _inside(link, base) and channel_queue.truth_ok(text):
            out.append(dict(kind='free', ref='free:' + link, text=text, link=link,
                            picture=str(item.get('picture') or item.get('image') or '')))
    return out


def products(db_path=None, products_dir=None):
    """Listed, not-hidden products that have at least two real pictures, with a fresh true line."""
    import design_review
    import pin_ready
    import site_articles
    hidden = site_articles._hidden_product_ids(db_path)
    out = []
    for aid, product_id, url in design_review.live_packs(db_path):
        if product_id in hidden:
            continue
        pack = design_review.pack_folder(aid, products_dir)
        link = _product_link(url)
        if pack is None or not link or len(pictures(aid, products_dir, db_path)) < 2:
            continue
        try:
            title = ' '.join(str(pin_ready.read_listing(pack).get('title') or '').split())[:120]
        except (OSError, ValueError):
            continue
        text = title + '\nLook at the real pages here. The full file list is on the product page.'
        if title and _product_ok(text):
            out.append(dict(kind='product', ref='pack:' + str(aid), text=text, link=link, picture=''))
    return out


def _product_link(url):
    import tg_listed
    import utm
    clean = tg_listed.validate_url(url)[0]
    return utm.tag(clean, 'channel') if clean else ''


def _product_ok(text):
    import secret_guard
    import sell_ready
    return not re.search(r'https?://|@\w|[<>]', text) and not sell_ready.check_money_text(text) and not secret_guard.scan_text(text)


def pictures(aid, products_dir=None, db_path=None):
    """Up to 3 different approved pictures of the pack: cover first."""
    import design_review
    import instagram_drafts
    pack = design_review.pack_folder(aid, products_dir)
    if pack is None:
        return []
    try:
        art = instagram_drafts.artwork(aid, pack, db_path)
    except (OSError, ValueError, KeyError):
        return []
    return list(dict.fromkeys(str(p) for p in art))[:3]


def make(db_path=None, products_dir=None, now=None, days=DAYS, share_files=None):
    """Write the next `days` waiting posts. Pattern: tip, free (or tip), product (or tip). Returns the count."""
    import channel_art
    import season
    start = dt.date.fromisoformat(auto.local_day(now)) + dt.timedelta(days=1)
    used = _sent_texts(db_path)
    with connect(db_path) as conn:
        refs = {r[0] for r in conn.execute('SELECT ref FROM channel_plan')}
        n = conn.execute('SELECT COALESCE(MAX(n),0) FROM channel_plan').fetchone()[0]
    tips, free = _tips(db_path), [i for i in free_items(db_path, share_files) if i['ref'] not in refs]
    goods = [i for i in products(db_path, products_dir) if i['ref'] not in refs]
    goods = season.peak_first(goods, lambda i: i['text'].split('\n')[0], start)
    plan, last = [], ''
    for offset in range(days):
        day, pick = start + dt.timedelta(days=offset), None
        if offset % 3 == 2 and goods:
            pick = goods.pop(0)
        elif free and (offset % 3 == 1 or offset % 6 == 3 or offset % 3 == 2):   # also every second tip place, and a free product place
            pick = free.pop(0)
        if pick is None:
            good = [t for t in tips if in_season(t['text'], day) and not any(near(t['text'], old) for old in used)]
            pick = next((t for t in good if channel_art.topic_key(t['text']) != last), good[0] if good else None)
            if pick is None:
                break
            tips.remove(pick)
        used.append(pick['text'])
        last = channel_art.topic_key(pick['text'])
        plan.append(pick)
    with connect(db_path) as conn:
        for number, item in enumerate(plan, n + 1):
            conn.execute('INSERT INTO channel_plan VALUES(?,?,?,?,?,?,?,?)', (number, item['kind'], item['ref'], item['text'],
                                                                             item['link'], item['picture'], 'waiting', ''))
    return len(plan)


# ---- drawing and showing ----------------------------------------------------------------------------------
def caption(item):
    return item['text'] + ('\n' + item['link'] if item['link'] else '')


def printable_picture(slug, text, target):
    """The real page with entries written in (made up), or the empty page; None without the picture tools."""
    import channel_art
    import short_pages
    title, line = text[len('Free: '):].split('. ', 1)
    try:
        if slug in short_pages.FILLS:
            import short_kinds
            import social_sets
            topic = {'habit-grid': 'habits', 'cleaning-list': 'habits', 'debt-payoff-chart': 'debt', 'job-application-list': 'resume',
                     'study-timetable': 'study', 'week-planner': 'calendar', 'goal-page': 'calendar'}.get(slug, 'budget')
            return social_sets.page_picture(short_kinds.Page(slug), topic, line, target)
        import mockups
        sheet = Path(target).with_suffix('.page.png')
        mockups.render_pdf_page(str(short_pages.path(slug)), 1, 1400).convert('RGB').save(sheet)
        return channel_art.page_card(title + ': free to print', sheet, target, label='FREE PAGE', about=title)
    except Exception:                                        # no Poppler here, or a page that cannot be drawn: the normal card is used
        return None


def images(item, folder, products_dir=None, db_path=None):
    """The picture files of one post ([] = no picture tool here)."""
    import channel_art
    if item['kind'] == 'product':
        return pictures(int(item['ref'].split(':')[1]), products_dir, db_path)
    if item['kind'] == 'free' and item['picture']:
        path = (ROOT / 'site' / item['picture'].lstrip('/')).resolve()
        if (ROOT / 'site').resolve() in path.parents and path.is_file() and path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
            return [str(path)]
    target = Path(folder) / f"post-{item['n']}.png"
    printable = re.search(r'/printables/([\w-]+)/$', item['link'])
    if item['kind'] == 'free' and printable:
        made = printable_picture(printable[1], item['text'], target)
        if made:
            return [made]
    try:
        if item['kind'] == 'free':
            title, line = item['text'][len('Free: '):].split('. ', 1)
            made = channel_art.tool_card(title, line, target)
        else:
            made = channel_art.tip_card(item['text'], target)
    except (OSError, ValueError):
        return []
    return [str(made)] if made else []


def album_caption(count):
    return ('Channel lo modata velle ' + str(count) + ' posts ivi; repati nundi rojuki 1.\n'
            'Prathi 3 posts lo product okati matrame.\n'
            'Okati vaddu ante: /channel skip 3 (aa picture number).\nNext: /channel off (anni aapali ante)')


def show(send_album, db_path=None, products_dir=None, now=None):
    """Send the next 7 as ONE album to the owner. The first post may go out from the next day on."""
    items = rows(db_path)[:ALBUM]
    if not items:
        return False
    with tempfile.TemporaryDirectory() as folder:
        paths = [found[0] for found in (images(item, folder, products_dir, db_path) for item in items) if found]
        # Without pictures there is no honest preview: nothing is marked as shown and nothing goes out.
        if len(paths) != len(items) or send_album(paths, album_caption(len(items))) is False:
            return False
    auto.put(STATE, {'shown': auto.local_day(now)}, db_path)
    return True


def start(db_path=None, products_dir=None, now=None, send_album=None):
    """The owner switched the channel on. Returns the words for the answer."""
    if not active(db_path):
        auto.put(STATE, {'shown': ''}, db_path)
    if not rows(db_path):
        make(db_path, products_dir, now)
    if _state(db_path).get('shown'):
        return 'Rojuki 1 post.'
    if send_album and show(send_album, db_path, products_dir, now):
        return 'Paina 7 posts chudandi; repati nundi rojuki 1.'
    return 'Mundu 7 posts meeku chupistanu; tarvate post chestanu.'


def skip(place, db_path=None, now=None):
    """Drop post `place` (1 = next). Returns its text or ''."""
    waiting = rows(db_path)
    if not 1 <= place <= min(len(waiting), ALBUM):
        return ''
    _mark(waiting[place - 1]['n'], 'skipped', auto.local_day(now), db_path)
    return waiting[place - 1]['text']


def preview_text(db_path=None):
    items = rows(db_path)
    if not items:
        return 'Plan lo posts levu; next run lo kothavi ready chestanu.\nNext: /channel status'
    names = {'tip': 'Tip', 'free': 'Free', 'product': 'Product'}
    lines = [f'{i}. {names[item["kind"]]}: {caption(item)}' for i, item in enumerate(items[:ALBUM], 1)]
    return f'Plan lo {len(items)} posts unnayi; next {len(lines)}:\n\n' + '\n\n'.join(lines) + '\n\nNext: /channel skip 3 (okati vaddu ante)'


def status_line(db_path=None):
    with connect(db_path) as conn:
        done = conn.execute("SELECT COUNT(*) FROM channel_plan WHERE state='sent'").fetchone()[0]
    return f'30-day plan: {len(rows(db_path))} waiting, {done} sent; rojuki 1'


# ---- sending -----------------------------------------------------------------------------------------------
def _ready(item, db_path=None, products_dir=None, day=None):
    """Everything is checked again: a product must still be listed, a text must still be true and in season."""
    import channel_queue
    if item['kind'] == 'product':
        return product_allowed(db_path) and any(p['ref'] == item['ref'] and p['link'] == item['link'] and p['text'] == item['text']
                                                for p in products(db_path, products_dir))
    if item['kind'] == 'free':
        import selltest_site
        import site_health
        return (site_health.saved(db_path).get('state') == 'live' and _inside(item['link'], selltest_site.base_url(db_path))
                and channel_queue.truth_ok(item['text']))
    return channel_queue.truth_ok(item['text']) and in_season(item['text'], day)


def run(db_path=None, now=None, products_dir=None, send=None, send_album=None, env=None):
    """At most one planned post a day. Returns its number or None."""
    import guardrails
    import notification_hours
    now = now or dt.datetime.now(dt.timezone.utc)
    channel = public_channel.username(db_path)
    if not active(db_path) or not channel or not auto.enabled(db_path) or not guardrails.automation_allowed(db_path) \
            or notification_hours.quiet(now):
        return None
    token = owner = ''
    if send is None or send_album is None:
        import notify
        _ok, token, owner = notify._telegram_configured()
        if not token:
            return None
        import telegram_inbox as inbox
        send_album = send_album or (lambda paths, text: inbox.send_media_group(token, owner, paths, caption=text))

        def telegram(target, paths, text):
            if not paths:
                return (inbox._call(token, 'sendMessage', {'chat_id': target, 'text': text}) or {}).get('ok') is True
            return inbox.send_media_group(token, target, paths, caption=text)
        send = send or telegram
    if len(rows(db_path)) < 3:
        make(db_path, products_dir, now)
    day = auto.local_day(now)
    if not _state(db_path).get('shown'):
        show(send_album, db_path, products_dir, now)
        return None
    if _state(db_path)['shown'] >= day:
        return None
    with connect(db_path) as conn:
        if conn.execute("SELECT 1 FROM channel_plan WHERE day=? AND state IN ('sent','reserved','uncertain')", (day,)).fetchone():
            return None
    today = dt.date.fromisoformat(day)
    item = next((i for i in rows(db_path) if _ready(i, db_path, products_dir, today)), None)
    if item is None:
        return None
    text = caption(item)
    if item['kind'] == 'product':
        import gumroad_offers
        offer = gumroad_offers.mention(int(item['ref'].split(':')[1]), db_path, now)   # T5-I-1
        text += '\n' + offer if offer else ''
    if len(text) > 1000:                                         # Telegram's picture text limit is 1024
        return None
    env = {} if guardrails._TEST_DATABASE is not None and env is None else env
    reserved = public_channel.claim(channel, hashlib.sha256(('plan:' + item['ref']).encode()).hexdigest(), day, db_path, env=env)
    if reserved == 'duplicate':
        _mark(item['n'], 'duplicate', '', db_path)
    if reserved != 'reserved':
        return None
    _mark(item['n'], 'reserved', day, db_path)
    log(item['kind'] == 'product', db_path, now)                  # counted even when the delivery stays unclear
    try:
        with tempfile.TemporaryDirectory() as folder:
            ok = bool(send(channel, images(item, folder, products_dir, db_path), text))
    except Exception:
        ok = False
    _mark(item['n'], 'sent' if ok else 'uncertain', day, db_path)
    return item['n'] if ok else None
