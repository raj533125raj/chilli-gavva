"""CUC-1 / CUC-2: imported how-to articles (site_articles/*.md, gated by tools/import_cowork_articles.py) as
owner-approved pages on the public site.

  queue      at most QUEUE_PER_DAY new articles a day go to /list as kind 'site_article' (an owner decision;
             the 24-hour auto-approve rule only decides product drafts, so an article is never auto-approved).
  links      a product link is kept ONLY when it points to a product the robot listed AND the public store check
             does not report it hidden; it then points to the robot's own product page. Broken or hidden links
             become plain text, and a section that pitched a product with no verified link is removed.
  claims     the section that names the verified product passes the CC-BIG-9 claim check against that pack's
             real files (unbacked sentences removed whole and logged in claim_removals).
  page       title, meta description, the article, 3 FAQ answers taken from the article's own sentences, and a
             related product card (real cover + the listing's true first sentence). No verified product = the
             article is held (not published).
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLES_DIR = ROOT / 'site_articles'
KIND = 'site_article'
QUEUE_PER_DAY = 3
LINK_RX = re.compile(r'\[([^\]]+)\]\(((?:https?://|product:)[^)\s]+)\)')
PERMALINK_RX = re.compile(r'(?:https://[a-z0-9-]+\.gumroad\.com/l/|product:)([A-Za-z0-9_-]+)')


def _e(value):
    return html.escape(str(value), quote=True)


def parse(text):
    title, meta, body = '', '', []
    for line in str(text).splitlines():
        if not title and line.startswith('# '):
            title = line[2:].strip()
            continue
        match = re.match(r'\*\*Meta description:\*\*\s*(.+)', line.strip())
        if match and not meta:
            meta = match.group(1).strip()
            continue
        body.append(line)
    return {'title': title, 'meta': meta, 'body': '\n'.join(body).strip()}


def load(folder=None):
    """[{'slug', 'title', 'meta', 'body'}] of the committed (already gated) articles, sorted by slug."""
    folder = Path(folder or ARTICLES_DIR)
    out = []
    for path in sorted(folder.glob('*.md')):
        if not re.fullmatch(r'[a-z0-9-]{3,70}', path.stem):
            continue
        out.append(dict(parse(path.read_text(encoding='utf-8')), slug=path.stem))
    return out


# ---- owner approval queue -------------------------------------------------------------------------
def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS site_article_queue (slug TEXT PRIMARY KEY, approval_id INTEGER NOT NULL, '
                 'day TEXT NOT NULL)')


def queue(db_path=None, now=None, folder=None):
    """Put up to QUEUE_PER_DAY not-yet-queued articles into /list (one time per article). Returns approval ids."""
    import gumroad_autolist as auto
    import guardrails
    day = auto.local_day(now)
    with guardrails.connect(db_path) as conn:
        _schema(conn)
        done = {r[0] for r in conn.execute('SELECT slug FROM site_article_queue')}
        today = conn.execute('SELECT COUNT(*) FROM site_article_queue WHERE day=?', (day,)).fetchone()[0]
    ids = []
    for article in load(folder):
        if article['slug'] in done or today + len(ids) >= QUEUE_PER_DAY:
            continue
        payload = 'ARTICLE ' + article['slug'] + '\n\n# ' + article['title'] + '\n\n' + article['meta'] + '\n\n' + article['body']
        aid = guardrails.request_approval(KIND, 'Article: ' + article['title'][:70], payload, db_path=db_path)
        with guardrails.connect(db_path) as conn:
            _schema(conn)
            conn.execute('INSERT OR IGNORE INTO site_article_queue VALUES(?,?,?)', (article['slug'], aid, day))
        ids.append(aid)
    return ids


def approved_slugs(db_path=None):
    import guardrails
    with guardrails.connect(db_path) as conn:
        _schema(conn)
        return {slug for slug, in conn.execute(
            "SELECT q.slug FROM site_article_queue q JOIN approvals a ON a.id=q.approval_id "
            "WHERE a.status='approved' AND a.kind=?", (KIND,))}


# ---- verified product links -------------------------------------------------------------------------
def _hidden_product_ids(db_path=None):
    import gumroad_autolist as auto
    saved = auto.get('public_store_check', {}, db_path) or {}
    return {str(h.get('id')) for h in saved.get('hidden', []) if isinstance(h, dict)}


def verified_products(models, db_path=None):
    """{gumroad permalink code -> model} for listed products that the public store page does not hide."""
    import gumroad_autolist as auto
    import tg_listed
    hidden = _hidden_product_ids(db_path)
    receipts = auto.records(db_path)
    out = {}
    for model in models:
        aid = model['pack_id']
        row = receipts.get(aid) or {}
        if str(row.get('product_id') or '') in hidden:
            continue
        listed = tg_listed.get_listed(aid, db_path) or {}
        for url in (listed.get('url'), row.get('url'), model.get('full_link')):
            match = PERMALINK_RX.match(str(url or ''))
            if match:
                out[match.group(1)] = model
    return out


def _sections(body):
    """[(heading or '', text)] split at '## ' headings."""
    parts, heading, lines = [], '', []
    for line in body.splitlines():
        if line.startswith('## '):
            parts.append((heading, '\n'.join(lines).strip()))
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    parts.append((heading, '\n'.join(lines).strip()))
    return [(h, t) for h, t in parts if h or t]


def resolve(article, models, db_path=None, products_dir=None):
    """(sections, product model or None, removed [(text, reason)]) with only verified links left."""
    import cowork_gate
    verified = verified_products(models, db_path)
    removed, out, product = [], [], None
    for heading, text in _sections(article['body']):
        links = LINK_RX.findall(text)
        good = []
        for label, url in links:
            match = PERMALINK_RX.match(url)
            model = verified.get(match.group(1)) if match else None
            if model is None:
                removed.append((url, 'link not live or hidden'))
            else:
                good.append((label, url, model))
        if links and not good:
            removed.append((heading, 'product section without a verified product'))
            continue
        for label, url, model in good:
            text = text.replace('[' + label + '](' + url + ')', '[' + label + '](' + model['url'] + ')')
            product = product or model
        kept = {model['url'] for _label, _url, model in good}
        text = LINK_RX.sub(lambda m: m.group(0) if m.group(2) in kept else m.group(1), text)   # broken / hidden: text only
        if good:
            facts = _facts(good[0][2], products_dir)
            if facts is None:
                removed.append((heading, 'pack files not readable'))
                continue
            text, gone = cowork_gate.clean(text, facts)
            removed += gone
        else:
            text, gone = cowork_gate.clean(text)
            removed += gone
        if text:
            out.append((heading, text))
    return out, product, removed


def _facts(model, products_dir=None):
    import file_facts
    import selltest
    import zipfile
    root = model.get('image_root') or selltest.products_root(products_dir) / 'upload' / model.get('folder', '')
    try:
        return file_facts.read(Path(root) / file_facts.DELIVERY_ZIP)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None


# ---- page ------------------------------------------------------------------------------------------
def _inline(text):
    """Escaped text with **bold** and verified [links](url)."""
    out, last = [], 0
    for m in LINK_RX.finditer(text):
        out.append(_e(text[last:m.start()]))
        out.append('<a href="' + _e(m.group(2)) + '">' + _e(m.group(1)) + '</a>')
        last = m.end()
    out.append(_e(text[last:]))
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', ''.join(out))


def _block_html(text):
    parts = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        if all(re.match(r'[-*]\s', l) for l in lines):
            parts.append('<ul>' + ''.join('<li>' + _inline(l[2:]) + '</li>' for l in lines) + '</ul>')
        elif all(re.match(r'\d+[.)]\s', l) for l in lines):
            parts.append('<ol>' + ''.join('<li>' + _inline(re.sub(r'^\d+[.)]\s', '', l)) + '</li>' for l in lines) + '</ol>')
        else:
            parts.append('<p>' + _inline(' '.join(lines)) + '</p>')
    return ''.join(parts)


def _plain(text):
    return re.sub(r'\*\*|__', '', LINK_RX.sub(lambda m: m.group(1), text))


def faq(sections):
    """3 questions answered with the article's own (gated) sentences."""
    import cowork_gate
    steps = [(h, t) for h, t in sections if re.match(r'(?i)step\s*\d', h)]
    lines = [s for _h, t in sections for s in cowork_gate.sentences(_plain(t)) if not re.match(r'[-*\d]', s)]
    out = []
    if steps:
        first = cowork_gate.sentences(_plain(steps[0][1]))
        if first:
            out.append(('Where do I start?', re.sub(r'(?i)^step\s*\d+\s*:\s*', '', steps[0][0]) + '. ' + first[0]))
    often = next((s for s in lines if re.search(r'(?i)\bonce a (?:week|month)|\bevery (?:week|month|day)\b|\bweekly\b|\bmonthly\b', s)), '')
    if often:
        out.append(('How often should I update it?', often))
    mistakes = next((t for h, t in sections if re.search(r'(?i)mistake', h)), '')
    bullets = [re.sub(r'^[-*]\s*', '', l.strip()) for l in mistakes.splitlines() if re.match(r'\s*[-*]\s', l)]
    if bullets:
        out.append(('What mistakes should I avoid?', ' '.join(b.rstrip('.') + '.' for b in bullets[:2])))
    rest = [s for s in lines if s not in {a for _q, a in out}]
    while len(out) < 3 and rest:
        out.append(('What is the main idea?' if not any(q.startswith('What is the main') for q, _ in out)
                    else 'Anything else to keep in mind?', rest.pop(0)))
    return out[:3]


def card(model):
    """Related product card: the real cover from the product page and the listing's true first sentence."""
    import pin_ready
    line = pin_ready.first_sentence(model.get('description') or '', 160) or model['title']
    return ('<section class="cards"><article><a href="' + _e(model['url']) + '"><img src="' + _e(model['url'] + 'cover.png')
            + '" width="320" height="320" loading="lazy" alt="' + _e(model['title'] + ' cover') + '"><h2>'
            + _e(model['title']) + '</h2></a><p>' + _e(line) + '</p><a class="button" href="' + _e(model['url'])
            + '">See the real pages</a></article></section>')


def page(article, sections, product, base, db_path=None):
    """(url, html) of one article page."""
    import public_catalog
    url = base + '/blog/' + article['slug'] + '/'
    body = ''.join(('<h2>' + _e(h) + '</h2>' if h else '') + _block_html(t) for h, t in sections)
    questions = faq(sections)
    body += '<h2>FAQ</h2>' + ''.join('<h3>' + _e(q) + '</h3><p>' + _e(a) + '</p>' for q, a in questions)
    body += '<h2>Related product</h2>' + card(product)
    schema = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in questions]}
    extra = ('<script type="application/ld+json">' + json.dumps(schema).replace('<', '\\u003c').replace('>', '\\u003e')
             + '</script>')
    meta = article['meta'] or _plain(sections[0][1])[:155]
    return url, public_catalog.page(article['title'][:90], meta[:155], url, body, product['url'] + 'cover.png',
                                    kind='article', extra=extra, base=base, db_path=db_path)


def build(site_blog_root, models, base, db_path=None, products_dir=None, folder=None):
    """Write every approved article with a verified product. Returns [(slug, url, title)]."""
    import claim_check
    import selltest_site
    approved = approved_slugs(db_path)
    built = []
    for article in load(folder):
        if article['slug'] not in approved or not models:
            continue
        sections, product, removed = resolve(article, models, db_path, products_dir)
        claim_check.record(db_path, 'article:' + article['slug'], [(s, r) for s, r in removed if s])
        if product is None or not sections:
            continue   # held: no live, visible product the robot can verify
        url, html_page = page(article, sections, product, base, db_path)
        dest = selltest_site.safe_path(site_blog_root, article['slug'])
        dest.mkdir(parents=True, exist_ok=True)
        selltest_site.safe_path(dest, 'index.html').write_text(html_page, encoding='utf-8')
        built.append((article['slug'], url, article['title']))
    return built
