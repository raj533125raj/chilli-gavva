"""P3-A-1: Pinterest WITHOUT a token — one RSS feed per board, published with the website.

Pinterest's own "Auto-publish" (Settings → Create Pins in bulk → Auto-publish → Connect RSS feed, business
account + claimed website, desktop only) reads an RSS 2.0 feed and turns every item image into a Pin on ONE
chosen board, oldest item first, within 24 h of a feed change, up to 200 Pins a day. Facts from
help.pinterest.com/en/business/article/auto-publish-pins-from-your-rss-feed (read 16 Dec):
  - RSS 2.x / 1.x only (no Atom), XML content type;
  - Pin image from <enclosure> / <media:content> (or <image>) of each <item>;
  - Pin title = <title>, Pin description = <description>;
  - every <item> link must be under the CLAIMED domain (so it links to our own product page, not Gumroad).

What this module does (nothing is posted by the robot; Pinterest pulls the feed only after the owner connects it):
  build(site, models, base, db_path)   site/pins/<board>.xml + site/pins/<pack>.png (1000x1500) for every
                                       VISIBLE product (listed, page built, not hidden on the store page).
  todo_rows(db_path)                   ONE /todo row with the exact Pinterest clicks, only after the website
                                       is LIVE and at least one feed exists (wired by docs/P3-HANDOFF-card.patch).
  owner_steps(db_path)                 the click list (Tenglish), feed URL per board.

Pin image: the owner-approved Pin design (pin_designs pin-A.png, /pics approved) when it exists; otherwise the
approved site cover placed unchanged on a plain 1000x1500 white canvas (no new text, no new design).
Q3-F-1: Pin design 2 (text-first, pin_text) is a second item per product ONLY when the owner approved it on /pics.
The ADHD board is never used for a feed (no condition claims): those packs go to the worksheets board.
"""
import datetime as dt
import hashlib
import html
import re
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlencode

FOLDER = 'pins'
ERROR_KEY = 'pin_rss_error'           # S1-G-1: why the last build wrote no feeds ('' = fine)
LIVE_KEY = 'pin_rss_live'             # S1-G-1: feed URLs a plain GET really read on the public site
STATE_KEY = 'pin_rss_feeds'          # {"feeds": [{board, slug, url, items}], "first": {pack_id: iso}}
PIN_W, PIN_H = 1000, 1500
TITLE_MAX, DESC_MAX = 100, 500
UTM = {'utm_source': 'pins', 'utm_medium': 'social', 'utm_campaign': 'rss'}
SKIP_BOARDS = {'adhd-productivity-tools'}
FALLBACK_BOARD = 'worksheets-organizers-clean'
MEDIA_NS = 'http://search.yahoo.com/mrss/'


def _themes():
    import pin_boards
    return {t['slug']: t for t in pin_boards.DEFAULT_BOARD_THEMES}


def board_for(title):
    """(slug, name, description) of the best keyword board for a product title (never the ADHD board)."""
    import pin_ready
    themes = _themes()
    name = pin_ready.pick_board({'title': title, 'tags': []})
    slug = next((s for s, t in themes.items() if t['name'] == name), FALLBACK_BOARD)
    if slug in SKIP_BOARDS or slug not in themes:
        slug = FALLBACK_BOARD
    theme = themes[slug]
    return slug, theme['name'], theme['description']


def pin_link(url):
    """Our own product page (claimed domain) with the pins source tag."""
    url = str(url).split('#')[0]
    return url + ('&' if '?' in url else '?') + urlencode(UTM)


def honest_text(model):
    """(title, description) cut to Pinterest limits; every sentence passes the Cowork truth gate, the pin
    money/brand check and the public page check. Raises ValueError when nothing safe is left."""
    import cowork_gate
    import pin_ready
    import selltest_site
    # Checks run on the RAW text: cleaning first would hide a money sign or brand ("$10" -> "10").
    title = pin_ready.cut(' '.join(str(model.get('title') or '').split()), TITLE_MAX)
    if not title or cowork_gate.title_problems(title) or pin_ready.text_problems(title, 'title', TITLE_MAX):
        raise ValueError('pin title not safe')
    kept, _gone = cowork_gate.clean(str(model.get('description') or ''))
    sentences = [s for s in cowork_gate.sentences(kept) if not pin_ready.text_problems(s, 'sentence', DESC_MAX)]
    desc = ' '.join(sentences[:3])
    tail = 'Digital download for personal use. See the real preview pages before you choose.'
    desc = pin_ready.cut((desc + ' ' + tail).strip(), DESC_MAX)
    for text in (title, desc):
        if pin_ready.text_problems(text, 'pin', DESC_MAX):
            raise ValueError('pin text not safe')
        selltest_site.public_check(text)
    return title, desc


def _approved_pins(db_path=None):
    """{pack_id: Path(pin-A.png)} for owner-approved Pin designs that passed their own check."""
    import json
    try:
        import pin_designs
        found = pin_designs._approved(db_path)
    except Exception:
        return {}
    out = {}
    for aid, _url, folder in found:
        meta = Path(folder) / 'premium' / pin_designs.FOLDER / 'pins.json'
        image = meta.parent / pin_designs.FILES[0]
        try:
            ok = json.loads(meta.read_text(encoding='utf-8')).get('check', {}).get('ok')
        except (OSError, ValueError):
            ok = False
        if ok and image.is_file():
            out[aid] = image
    return out


def _hidden(aid, db_path=None):
    try:
        import pin_designs
        return pin_designs._hidden(aid, db_path)
    except Exception:
        return False


def png_size(path):
    """(width, height) from the PNG header; ValueError when it is not a PNG. Needs no Pillow."""
    import struct
    head = Path(path).read_bytes()[:24]
    if head[:8] != b'\x89PNG\r\n\x1a\n' or len(head) < 24:
        raise ValueError('not a PNG')
    return struct.unpack('>II', head[16:24])


def make_image(dest, cover=None, approved=None, prepared=None):
    """Write the 1000x1500 PNG. Approved Pin design if it is exactly 1000x1500, else the cover on white.
    S1-G-1: the GitHub publish job has no Pillow. Then the ready 1000x1500 picture is copied (approved design, or the
    one the robot's own run prepared), else the real cover as it is. Before, no feed was written there at all."""
    try:
        from PIL import Image
    except ImportError:
        for source, name in ((approved, 'design'), (prepared, 'prepared')):
            if source is not None and Path(source).is_file() and png_size(source) == (PIN_W, PIN_H):
                Path(dest).write_bytes(Path(source).read_bytes())
                return name
        png_size(cover)
        Path(dest).write_bytes(Path(cover).read_bytes())
        return 'cover'
    if approved is not None:
        with Image.open(approved) as pic:
            if pic.size == (PIN_W, PIN_H):
                pic.convert('RGB').save(dest, 'PNG', optimize=True)
                return 'design'
    with Image.open(cover) as pic:
        pic = pic.convert('RGB')
        scale = min((PIN_W - 120) / pic.width, (PIN_H - 120) / pic.height)
        pic = pic.resize((max(1, int(pic.width * scale)), max(1, int(pic.height * scale))))
        canvas = Image.new('RGB', (PIN_W, PIN_H), 'white')
        canvas.paste(pic, ((PIN_W - pic.width) // 2, (PIN_H - pic.height) // 2))
        canvas.save(dest, 'PNG', optimize=True)
    return 'cover'


def feed_xml(board_name, board_desc, base, items):
    """RSS 2.0 with enclosure + media:content per item (oldest first is Pinterest's own order)."""
    e = lambda v: html.escape(str(v), quote=True)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:media="' + MEDIA_NS + '">', '<channel>',
           '<title>' + e(board_name) + '</title>', '<link>' + e(base + '/') + '</link>',
           '<description>' + e(board_desc) + '</description>', '<language>en</language>']
    for it in items:
        out += ['<item>', '<title>' + e(it['title']) + '</title>', '<link>' + e(it['link']) + '</link>',
                '<description>' + e(it['description']) + '</description>',
                '<guid isPermaLink="false">' + e(it['guid']) + '</guid>',
                '<pubDate>' + e(it['pubDate']) + '</pubDate>',
                '<enclosure url="' + e(it['image']) + '" length="' + str(int(it['length'])) + '" type="image/png"/>',
                '<media:content url="' + e(it['image']) + '" medium="image" type="image/png" width="'
                + str(it.get('w', PIN_W)) + '" height="' + str(it.get('h', PIN_H)) + '"/>', '</item>']
    out += ['</channel>', '</rss>', '']
    return '\n'.join(out)


def build(site, models, base, db_path=None, now=None, products_dir=None):
    """Write site/pins/. Returns [(board_slug, feed_url, item_count)]."""
    import gumroad_autolist as auto
    import selltest_site
    site = Path(site)
    root = selltest_site.safe_path(site, FOLDER)
    if root.is_symlink():
        raise ValueError('Pins folder symlink refused')
    state = auto.get(STATE_KEY, {}, db_path) or {}
    first = dict(state.get('first') or {})
    stamp = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    approved = _approved_pins(db_path)
    try:   # Q3-F-1: Pin design 2 (text-first) only after the owner approved that exact picture on /pics
        import pin_text
        text_pins = pin_text.approved_pins(db_path)
    except Exception:
        text_pins = {}
    visible = [m for m in models if m.get('pack_id') is not None and m.get('url') and not _hidden(m['pack_id'], db_path)]
    try:   # P3-G-1: checked Cowork pin texts, one new per product per day, as extra feed items
        import pin_queue
        queued = pin_queue.release(visible, db_path, now, products_dir)
    except (OSError, ValueError, KeyError):
        queued = {}
    boards, keep = {}, set()
    for model in models:
        aid = model.get('pack_id')
        if aid is None or not model.get('url') or _hidden(aid, db_path):
            continue
        cover = site / f'listed-{aid}' / 'cover.png'
        if not cover.is_file() and aid not in approved:
            continue
        try:
            title, desc = honest_text(model)
        except ValueError:
            continue
        root.mkdir(exist_ok=True)
        name = f'{int(aid)}.png'
        dest = selltest_site.safe_path(root, name)
        ready = Path(products_dir) / 'listed-site' / FOLDER / name if products_dir else None
        if ready is not None and ready.resolve() == dest.resolve():
            ready = None
        try:   # S1-G-1: one unreadable cover leaves out one product, never every feed
            make_image(dest, cover if cover.is_file() else None, approved.get(aid), ready)
            data = dest.read_bytes()
            width, height = png_size(dest)
        except (OSError, ValueError, TypeError):
            continue
        keep.add(name)
        first.setdefault(str(aid), stamp.isoformat(timespec='seconds'))
        slug, board, board_desc = board_for(model.get('title', ''))
        boards.setdefault(slug, (board, board_desc, []))[2].append({
            'title': title, 'description': desc, 'link': pin_link(model['url']),
            'guid': f'pack-{int(aid)}-{hashlib.sha256(data).hexdigest()[:12]}',
            'first': first[str(aid)], 'pubDate': format_datetime(dt.datetime.fromisoformat(first[str(aid)])),
            'image': base + '/' + FOLDER + '/' + name, 'length': len(data), 'w': width, 'h': height})
        if aid in text_pins:
            name_t = f'{int(aid)}-T.png'
            dest_t = selltest_site.safe_path(root, name_t)
            try:
                made = make_image(dest_t, cover if cover.is_file() else None, text_pins[aid])
            except (OSError, ValueError, AttributeError):
                made = ''
            if made == 'design':
                data_t = dest_t.read_bytes()
                keep.add(name_t)
                boards[slug][2].append({
                    'title': title, 'description': desc, 'link': pin_link(model['url']),
                    'guid': f'pack-{int(aid)}-T-{hashlib.sha256(data_t).hexdigest()[:12]}',
                    'first': first[str(aid)], 'pubDate': format_datetime(dt.datetime.fromisoformat(first[str(aid)])),
                    'image': base + '/' + FOLDER + '/' + name_t, 'length': len(data_t)})
            elif dest_t.is_file():
                dest_t.unlink()
        for (q_title, q_desc), q_day, q_i in queued.get(aid, []):
            try:
                selltest_site.public_check(q_title + ' ' + q_desc)
            except ValueError:
                continue
            stamp_q = dt.datetime.fromisoformat(q_day + 'T07:00:00+00:00')
            boards[slug][2].append({
                'title': q_title, 'description': q_desc, 'link': pin_link(model['url']),
                'guid': f'pack-{int(aid)}-q{int(q_i)}', 'first': stamp_q.isoformat(timespec='seconds'),
                'pubDate': format_datetime(stamp_q), 'image': base + '/' + FOLDER + '/' + name, 'length': len(data),
                'w': width, 'h': height})
    feeds = []
    for slug, (board, board_desc, items) in sorted(boards.items()):
        items.sort(key=lambda it: it['first'])
        text = feed_xml(board, board_desc, base, items)
        selltest_site.public_check(text)
        selltest_site.safe_path(root, slug + '.xml').write_text(text, encoding='utf-8')
        keep.add(slug + '.xml')
        feeds.append((slug, base + '/' + FOLDER + '/' + slug + '.xml', len(items)))
    if root.is_dir():
        for path in root.iterdir():
            if path.name not in keep:
                if path.is_symlink() or path.is_dir():
                    raise ValueError('Unexpected entry in pins folder')
                path.unlink()
        if not keep:
            root.rmdir()
    auto.put(STATE_KEY, {'feeds': [{'slug': s, 'board': _themes()[s]['name'], 'url': u, 'items': n}
                                   for s, u, n in feeds], 'first': first}, db_path)
    return feeds


def feeds(db_path=None):
    import gumroad_autolist as auto
    return list((auto.get(STATE_KEY, {}, db_path) or {}).get('feeds') or [])


def owner_feeds(db_path=None):
    """The feeds the owner connects: pin_factory's six boards (U3) when they are built, else the product feeds."""
    import pin_factory
    six = [dict(slug=r['board'], board=r['name'], url=r['url'], items=r['items']) for r in pin_factory.status(db_path).get('feeds') or []]
    return six or feeds(db_path)


def live_check(db_path=None, fetch=None):
    """S1-G-1: GET every feed of the last build on the public site. Saves and returns the URLs that really answer with
    an RSS feed that has items."""
    import gumroad_autolist as auto
    if fetch is None:
        import site_health
        fetch = site_health.http_get
    good = []
    for row in owner_feeds(db_path):
        try:
            code, body = fetch(row['url'])
        except (OSError, ValueError):
            continue
        if code == 200 and '<rss' in str(body) and '<item>' in str(body):
            good.append(row['url'])
    auto.put(LIVE_KEY, good, db_path)
    return good


def live_feeds(db_path=None):
    """The feeds the owner may connect: built, not empty, and read on the live site."""
    import gumroad_autolist as auto
    good = set(auto.get(LIVE_KEY, [], db_path) or [])
    return [f for f in owner_feeds(db_path) if int(f.get('items') or 0) > 0 and f.get('url') in good]


def live_problem(db_path=None):
    """The words for the site check when no feed is live ('' = fine, or there is no product page yet)."""
    import gumroad_autolist as auto
    if live_feeds(db_path):
        return ''
    built = owner_feeds(db_path)
    why = auto.get(ERROR_KEY, '', db_path)
    if not built and not why:
        import listed_site
        if not any(r.get('page') for r in auto.get(listed_site.PAGES_KEY, [], db_path) or []):
            return ''
    return '0 pin feeds' + (' live (' + str(len(built)) + ' built)' if built else ' (' + why + ')' if why else '')


def site_live(db_path=None):
    import gumroad_autolist as auto
    import site_seo
    row = auto.get(site_seo.RESULT_KEY, None, db_path)
    return isinstance(row, dict) and row.get('state') == 'live'


def owner_steps(db_path=None):
    """The exact Pinterest clicks (desktop), one feed URL per board. Tenglish, short."""
    lines = ['Pinterest RSS (token avasaram ledu) — desktop lo, okkasari:',
             '1. Pinterest business account lo login → pai kudi chevron ⌄ → Settings',
             '2. Claim → Websites → mana site URL claim cheyandi (HTML tag; leda /site verify tarvata)',
             '3. Settings → Create Pins in bulk → Auto-publish → Connect RSS feed',
             '4. Kinda feed URL paste → "Save Pins to" lo ade peru board select (lekapothe create) → Save']
    ready = live_feeds(db_path)
    for row in ready:
        lines.append(f"   {row['board']}: {row['url']}")
    if not ready:
        lines.append('   Feed link website lo inka open avvatledu; open ayyaka ikkada vastundi.')
    lines.append('24 gantallo Pins vastayi (roju max 200). Robot emi post cheyadu; feed matrame.')
    return '\n'.join(lines)


def todo_rows(db_path=None):
    """ONE /todo row (owner_todo _item shape) once the site is LIVE and a feed exists; [] otherwise."""
    rows = live_feeds(db_path)
    if not rows or not site_live(db_path):
        return []
    n = sum(int(r.get('items') or 0) for r in rows)
    return [dict(kind='pinsrss', key='connect', value=55,
                 what=f'Pinterest RSS: {len(rows)} board feed(s), {n} Pin(s) ready — meeru connect cheyyali',
                 why='token lekunda Pins vastayi; buyers Pinterest nunchi site ki vastaru',
                 yes='/pinterest rss', yes_does='exact clicks + feed URLs pampistanu',
                 no='Todo done pins rss', no_does='connect chesanu ani mark chestanu',
                 after='meeru nokkakunda emi maaradu', since='', auto=False)]


if __name__ == '__main__':
    print(owner_steps())
