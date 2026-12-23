"""Q2-A-1: store health of every live product, from its PUBLIC product page (no login, read-only).

Once a day, right after public_store.run read the profile page, each live product's own public page is read with
the same plain GET (robots.txt respected, no cookies) and checked for real buyer-facing problems:
  page   the page did not open, or Gumroad's page data is missing / says not published while the API says live
  cover  no cover picture on the product page (the buyer sees an empty box)
  sample a free sample of this product is live but the paid page does not link it
  year   the title or summary names a past year (or this year in December, when buyers look at next year)
  title  the same title as another live product (buyers cannot tell them apart)
Hidden-from-store-page products are NOT repeated here: public_store / owner_todo already give them their rows.
/todo gets ONE row per problem type (all products of that type merged, so at most 5 rows), never one per product.
Nothing is written to the store.
"""
import datetime as dt
import hashlib
import html
import json
import re

STATE_KEY = 'store_health'
MAX_PAGES = 30
ORDER = ('page', 'cover', 'sample', 'title', 'year')
WORDS = {   # owner text (Tenglish), short
    'page': 'product page sariga open avvaledu',
    'cover': 'product page lo cover picture ledu',
    'sample': 'free sample live, kani paid page lo sample link ledu',
    'title': 'okate title rendu products ki',
    'year': 'title lo paatha year undi',
}
CLICKS = {   # exact Gumroad clicks (gumroad.com/products, help.gumroad.com) — the API cannot set these parts
    'page': 'Gumroad → Products → product open → Published unda chudandi; page link browser lo open cheyyandi',
    'cover': 'Gumroad → Products → product → Edit → Cover → Upload (cover.png from /files N) → Save changes',
    'sample': 'Gumroad → Products → product → Edit → Description chivara sample link paste → Save changes',
    'title': 'robot title queue lo petti fix chestundi (3/day); twaraga kavali ante /todo all lo title rows',
    'year': 'Gumroad → Products → product → Edit → Name lo year marchandi → Save changes',
}
DATA_PAGE_RX = re.compile(r'data-page="([^"]+)"')
YEAR_RX = re.compile(r'\b(20[2-3]\d)\b')


def page_facts(page):
    """The buyer-facing parts of one public product page (Gumroad's Inertia page data), or None when missing."""
    text = str(page or '').lstrip()
    match = None if text.startswith('{') else DATA_PAGE_RX.search(text)
    if not match and not text.startswith('{'):
        return None
    try:   # T5-K-1: the product's public .json address holds the same fields as the page data
        product = json.loads(html.unescape(match.group(1))).get('props', {}).get('product') or {} if match else json.loads(text)
    except (ValueError, AttributeError):
        return None
    if not isinstance(product, dict) or not product.get('name'):
        return None
    body = str(product.get('description_html') or '')
    return {'name': str(product['name']), 'summary': str(product.get('summary') or ''),
            'text': re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(body))).strip(),
            'links': [html.unescape(link) for link in re.findall(r'href="([^"]+)"', body)],
            'covers': len(product.get('covers') or []), 'published': product.get('is_published') is not False}


def old_year(text, now):
    """A year in the text that is already past (or this year in December)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    limit = now.year + (1 if now.month == 12 else 0)
    return sorted({y for y in YEAR_RX.findall(str(text or '')) if int(y) < limit})


def _code(url):
    found = re.search(r'/l/([A-Za-z0-9_-]+)', str(url or ''))
    return found.group(1) if found else ''


def problems(facts, now=None, sample_url='', twins=()):
    """Problem codes for one product (ORDER), from its page facts. facts None = the page itself is broken."""
    if facts is None or not facts['published']:
        return ['page']
    out = []
    if not facts['covers']:
        out.append('cover')
    if sample_url and _code(sample_url) and not any(_code(link) == _code(sample_url) for link in facts['links']):
        out.append('sample')
    if twins:
        out.append('title')
    if old_year(facts['name'] + ' ' + facts['summary'], now):
        out.append('year')
    return out


def check(rows, fetch, now=None, samples=None, aids=None):
    """rows: the API's live products (dicts with id, name, short_url). samples: {paid aid: sample url}.
    aids: {store link code: approval id}. Returns {'listed', 'checked', 'products': [{id, aid, name, problems}]}."""
    samples, aids = samples or {}, aids or {}
    names = {}
    for row in rows:
        names.setdefault(' '.join(str(row.get('name') or '').lower().split()), []).append(str(row.get('id')))
    products = []
    for row in rows[:MAX_PAGES]:
        url = str(row.get('short_url') or row.get('url') or '')
        try:
            facts = page_facts(fetch(__import__('robot_visits').json_url(url) or url)) if url.startswith('https://') else None
        except (OSError, ValueError):
            facts = None
        if facts is None and url.startswith('https://'):   # no data address: read the page itself
            try:
                facts = page_facts(fetch(url))
            except (OSError, ValueError):
                facts = None
        aid = next((aids[c] for c in (_code(url), str(row.get('custom_permalink') or ''), str(row.get('permalink') or ''))
                    if c in aids), None)
        twins = [i for i in names.get(' '.join(str(row.get('name') or '').lower().split()), []) if i != str(row.get('id'))]
        found = problems(facts, now, samples.get(aid, '') if aid is not None else '', twins)
        products.append({'id': str(row.get('id')), 'aid': aid, 'name': str((facts or {}).get('name') or row.get('name') or ''),
                         'problems': found})
    return {'listed': len(rows), 'checked': len(products), 'products': products}


def _aids(db_path):
    """{store link code: approval id} from the robot's own listed receipts (read-only)."""
    try:
        import tg_listed
        return {_code(r['url']): int(r['id']) for r in tg_listed.all_listed(db_path) if _code(r.get('url'))}
    except Exception:
        return {}


def run(db_path=None, rows=(), fetch=None, now=None, visible=None):
    """Once a day (called by public_store.run with the rows + fetch it already has). Saves and returns the result."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if saved.get('day') == day or fetch is None:
        return saved or None
    try:
        import free_sample
        samples = free_sample.links(db_path)
    except Exception:
        samples = {}
    result = dict(check(list(rows), fetch, now, samples, _aids(db_path)), day=day)
    if visible is not None:
        result['visible'] = int(visible)
    auto.put(STATE_KEY, result, db_path)
    return result


def by_problem(saved):
    """{problem: [products]} in ORDER, only problems that exist."""
    out = {}
    for product in (saved or {}).get('products') or []:
        for code in product.get('problems') or []:
            out.setdefault(code, []).append(product)
    return {code: out[code] for code in ORDER if code in out}


def _label(product):
    return f"#{product['aid']}" if product.get('aid') is not None else _short_name(product.get('name'))


def _short_name(name, limit=28):
    name = ' '.join(str(name or '').split())
    return name if len(name) <= limit else name[:limit - 1].rsplit(' ', 1)[0] + '…'


def key(code, products):
    """The row key changes when the set of products changes: a 'done' row never comes back for the same set,
    but a NEW product with the same problem makes a new row."""
    ids = ','.join(sorted(str(p.get('id')) for p in products))
    return code + ':' + hashlib.sha256(ids.encode()).hexdigest()[:10]


def current_key(code, db_path=None):
    import gumroad_autolist as auto
    groups = by_problem(auto.get(STATE_KEY, {}, db_path) or {})
    return key(code, groups[code]) if code in groups else ''


def todo_rows(db_path=None):
    """owner_todo rows: ONE per problem type (merged), value below hidden/profile rows."""
    import gumroad_autolist as auto
    import owner_todo
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    out = []
    for rank, (code, products) in enumerate(by_problem(saved).items()):
        names = ', '.join(_label(p) for p in products[:8]) + (f' +{len(products) - 8}' if len(products) > 8 else '')
        out.append(owner_todo._item('health', key(code, products), 60 - rank,
                                    f'Store health: {len(products)} product(s) — {WORDS[code]} ({names})',
                                    CLICKS[code], f'Todo done health {code}', 'chesesanu ani mark chestanu',
                                    '/todo all', 'migata list chustaru', since=saved.get('day', '')))
    return out


STALE_DAYS = 7


def sunday_line(db_path=None, now=None):
    """Q2-G-1: 'Store: X visible / 25, Y need fix' ('' before the first check; an old check says so)."""
    import gumroad_autolist as auto
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if 'listed' not in saved:
        return ''
    if now is not None:
        try:
            age = (dt.date.fromisoformat(auto.local_day(now)) - dt.date.fromisoformat(str(saved.get('day')))).days
        except ValueError:
            age = STALE_DAYS + 1
        if age > STALE_DAYS:
            return f"Store: check paatha ({saved.get('day', '?')}) — repu public check malli chustundi"
    need = sum(1 for p in saved.get('products') or [] if p.get('problems'))
    visible = saved.get('visible')
    if visible is None:
        visible = (auto.get('public_store_check', {}, db_path) or {}).get('public')
    shown = f'{visible} visible' if visible is not None else 'visible ? (check inka ledu)'
    return f"Store: {shown} / {saved['listed']}, {need} need fix" + (' — /todo' if need else ' ✅')
