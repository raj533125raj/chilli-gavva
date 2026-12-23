"""CUC-1 / CUC-2: imported how-to articles (site_articles/*.md, gated by tools/import_cowork_articles.py) as
owner-approved pages on the public site.

  queue      at most QUEUE_PER_DAY new articles a day go to /list as kind 'site_article' (an owner decision;
             the 24-hour auto-approve rule only decides product drafts, so an article is never auto-approved).
  plan       S1-F-1: ONE /todo question for all of them ("Yes = 3 a day"). After the owner's Yes the robot releases
             at most RELEASE_PER_DAY a day, only articles that pass the truth check with a live product; January
             topics go first in December and January. Without a Yes nothing is released.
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
RELEASE_PER_DAY = 3
RELEASE_MIN_WORDS = 100          # after the truth check; a page cut to a few lines is not published
PLAN_KEY = 'site_articles_plan'  # '' not asked yet / 'yes' / 'no' (owner's one answer)
STATE_KEY = 'site_articles_state'
JANUARY_RX = re.compile(r'january|new-year|start-the-year|new-term|semester|first-quarter|yearly')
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
        # P3-D-1: '**Meta description:** x', an empty bold line, or a plain 'Meta description: x' line
        match = re.fullmatch(r'\*{0,2}Meta description:\*{0,2}\s*(.*)', line.strip())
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
    if plan(db_path):
        return []   # S1-F-1: the owner answered once for all of them; no more single rows in /list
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


# ---- S1-F-1: one owner answer for all articles ------------------------------------------------------
def plan(db_path=None):
    import gumroad_autolist as auto
    return str(auto.get(PLAN_KEY, '', db_path) or '')


def set_plan(yes, db_path=None):
    import gumroad_autolist as auto
    auto.put(PLAN_KEY, 'yes' if yes else 'no', db_path)


def waiting(db_path=None, now=None, folder=None):
    """Articles that are not live and that the owner did not reject, best first: January topics first in December
    and January, then the file order."""
    import gumroad_autolist as auto
    import guardrails
    with guardrails.connect(db_path) as conn:
        _schema(conn)
        decided = {slug for slug, in conn.execute(
            "SELECT q.slug FROM site_article_queue q JOIN approvals a ON a.id=q.approval_id WHERE a.status!='pending'")}
    winter = auto.local_day(now)[5:7] in ('12', '01')
    rows = [a for a in load(folder) if a['slug'] not in decided]
    return sorted(rows, key=lambda a: not (winter and JANUARY_RX.search(a['slug'])))


def release(models, db_path=None, products_dir=None, now=None, folder=None):
    """After the owner's one Yes: approve up to RELEASE_PER_DAY articles today. Each must keep its text after the
    truth check and link to a live, visible product; the others wait. Returns the released slugs."""
    import gumroad_autolist as auto
    import guardrails
    day = auto.local_day(now)
    state = auto.get(STATE_KEY, {}, db_path) or {}
    today = list(state.get('released') or []) if state.get('day') == day else []
    ready, held, out = [], 0, []
    for article in waiting(db_path, now, folder) if models else []:
        sections, product, _removed = resolve(article, models, db_path, products_dir)
        words = sum(len(text.split()) for _h, text in sections)
        if product is None or words < RELEASE_MIN_WORDS:
            held += 1
            continue
        ready.append(article)
    if plan(db_path) == 'yes' and guardrails.automation_allowed(db_path):
        for article in ready[:max(0, RELEASE_PER_DAY - len(today))]:
            with guardrails.connect(db_path) as conn:
                _schema(conn)
                row = conn.execute('SELECT approval_id FROM site_article_queue WHERE slug=?', (article['slug'],)).fetchone()
            aid = row[0] if row else guardrails.request_approval(
                KIND, 'Article: ' + article['title'][:70], 'ARTICLE ' + article['slug'], db_path=db_path)
            if row is None:
                with guardrails.connect(db_path) as conn:
                    conn.execute('INSERT OR IGNORE INTO site_article_queue VALUES(?,?,?)', (article['slug'], aid, day))
            if guardrails.decide(aid, True, db_path, reason='owner yes: articles 3 a day'):
                out.append(article['slug'])
    auto.put(STATE_KEY, {'day': day, 'released': today + out, 'ready': len(ready) - len(out), 'held': held,
                         'titles': [a['title'] for a in ready if a['slug'] not in out][:12]}, db_path)
    return out


def todo_rows(db_path=None):
    """ONE /todo row while articles are ready and the owner has not answered yet."""
    import gumroad_autolist as auto
    import owner_todo
    state = auto.get(STATE_KEY, {}, db_path) or {}
    n = int(state.get('ready') or 0)
    if plan(db_path) or not n:
        return []
    titles = [owner_todo._short(t, 60) for t in state.get('titles') or []]
    more = f' ... inka {n - 4} (Todo articles)' if n > 4 else ''
    return [owner_todo._item('articles', 'plan', 65, f'Website: {n} articles ready; rooju 3 publish cheyyala?',
                             '; '.join(titles[:4]) + more, 'Todo yes articles',
                             'rooju 3, truth check ayyaka, nijamaina product link tho',
                             'Todo no articles', 'emi publish cheyyanu')]


def titles_text(db_path=None):
    """'Todo articles': the titles behind the one row."""
    import gumroad_autolist as auto
    state = auto.get(STATE_KEY, {}, db_path) or {}
    n, held = int(state.get('ready') or 0), int(state.get('held') or 0)
    if not n:
        return 'Ippudu ready articles levu.\nNext: /todo'
    tail = f'; {held} product live ayye varaku wait' if held else ''
    return (f'Articles ready: {n}{tail}.\n' + '; '.join(state.get('titles') or [])
            + '\nNext: ' + ('emi cheyyakkarledu; rooju 3 publish avutayi.' if plan(db_path) == 'yes' else 'Todo yes articles'))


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


def tidy(body):
    """P3-D-1: (text, removed). Markdown tables become bullet lines (header + separator rows dropped), and every
    sentence or bullet that still carries an owner '[CHECK' mark is removed whole: unconfirmed text is never public."""
    import cowork_gate
    removed, lines, header = [], [], False
    for raw in str(body).split('\n'):
        line = raw.strip()
        if re.fullmatch(r'\|.*\|', line):
            cells = [c.strip() for c in line.strip('|').split('|')]
            if all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c):
                continue
            if not header:
                header = True          # first row of a table = its header
                continue
            raw = '- ' + ' — '.join(c for c in cells if c)
        else:
            header = False
        if '[CHECK' not in raw:
            lines.append(raw)
            continue
        if re.match(r'\s*(?:[-*]|\d+[.)])\s', raw) or raw.lstrip().startswith('#'):
            removed.append((raw.strip(), 'owner check pending'))
            continue
        kept = []
        for sentence in cowork_gate.sentences(raw):
            (removed.append((sentence, 'owner check pending')) if '[CHECK' in sentence else kept.append(sentence))
        if kept:
            lines.append(' '.join(kept))
    return '\n'.join(lines), removed


def resolve(article, models, db_path=None, products_dir=None):
    """(sections, product model or None, removed [(text, reason)]) with only verified links left."""
    import cowork_gate
    verified = verified_products(models, db_path)
    body, removed = tidy(article['body'])
    out, product = [], None
    for heading, text in _sections(body):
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
    meta = article['meta']
    if not meta:   # P3-D-1: short pages have none; title + first sentence keeps every description unique
        import cowork_gate
        first = next(iter(cowork_gate.sentences(re.sub(r'[*_`#]+', '', _plain(sections[0][1])))), '')
        meta = article['title'] + (': ' + first if first else '')
        meta = meta if len(meta) <= 155 else meta[:152].rsplit(' ', 1)[0] + '...'
    return url, public_catalog.page(article['title'][:90], meta[:155], url, body, product['url'] + 'cover.png',
                                    kind='article', extra=extra, base=base, db_path=db_path)


INTERNAL_RX = re.compile(r'\[([^\]]+)\]\((?:\.\./)*(?:path-[a-z]/)?(?:[a-z-]+/)?([a-z0-9-]{3,70})\.md\)')


def internal_links(text, base, published):
    """P3-D-1: Cowork links to another Cowork file ('path-b/articles/<slug>.md') point to our own article page
    when that page is published now; otherwise only the link text stays (never a broken link)."""
    return INTERNAL_RX.sub(lambda m: ('[' + m.group(1) + '](' + base + '/blog/' + m.group(2) + '/)'
                                      if m.group(2) in published else m.group(1)), str(text))


def build(site_blog_root, models, base, db_path=None, products_dir=None, folder=None, by_product=None):
    """Write every approved article with a verified product. Returns [(slug, url, title)].
    Q3-E-1: by_product (a dict) is filled with {pack_id: [(article url, title)]} for EVERY product page the
    published article links to, so listed_site can link each product page back (add_guide_links)."""
    import claim_check
    import selltest_site
    approved = approved_slugs(db_path)
    built = []
    ready = []
    for article in load(folder):
        if article['slug'] not in approved or not models:
            continue
        sections, product, removed = resolve(article, models, db_path, products_dir)
        claim_check.record(db_path, 'article:' + article['slug'], [(s, r) for s, r in removed if s])
        if product is None or not sections:
            continue   # held: no live, visible product the robot can verify
        ready.append((article, sections, product))
    published = {article['slug'] for article, _s, _p in ready}
    for article, sections, product in ready:
        sections = [(h, internal_links(t, base, published)) for h, t in sections]
        url, html_page = page(article, sections, product, base, db_path)
        dest = selltest_site.safe_path(site_blog_root, article['slug'])
        dest.mkdir(parents=True, exist_ok=True)
        selltest_site.safe_path(dest, 'index.html').write_text(html_page, encoding='utf-8')
        built.append((article['slug'], url, article['title']))
        if by_product is not None:
            for model in models:
                if 'href="' + _e(model['url']) + '"' in html_page:
                    by_product.setdefault(model['pack_id'], []).append((url, article['title']))
    return built


GUIDES_CLASS = 'class="guides"'


def guides_html(items):
    """Q3-E-1: the 'Guides that use this pack' block for a product page (max 5 links, sorted by title)."""
    items = sorted(set(items), key=lambda item: item[1].lower())[:5]
    return ('<section ' + GUIDES_CLASS + '><h2>Guides that use this pack</h2><ul>'
            + ''.join('<li><a href="' + _e(url) + '">' + _e(title) + '</a></li>' for url, title in items)
            + '</ul></section>')


def add_guide_links(site, by_product):
    """Q3-E-1: every product page links back to each published article that links to it. Idempotent.
    Returns the product page slugs that got links."""
    import selltest_site
    changed = []
    for pack_id, items in sorted(by_product.items()):
        path = Path(site) / ('listed-' + str(pack_id)) / 'index.html'
        if not items or not path.is_file():
            continue
        page = path.read_text(encoding='utf-8')
        if GUIDES_CLASS in page:
            page = re.sub(r'<section ' + GUIDES_CLASS + r'>.*?</section>', '', page, count=1, flags=re.S)
        block = guides_html(items)
        page = page.replace('</main>', block + '</main>', 1) if '</main>' in page else page.replace('</body>', block + '</body>', 1)
        selltest_site.public_check(page)
        selltest_site.safe_path(path.parent, 'index.html').write_text(page, encoding='utf-8')
        changed.append(path.parent.name)
    return changed


# ---- P3-D-1: short Cowork pages (comparison pages, one-page mini-guides) ------------------------------
SHORT_MIN_WORDS = 120   # a one-page checklist / "which one" page; how-to articles keep their 300-word minimum


def short_page(text, hidden=frozenset()):
    """(article dict or None, report). The SAME truth gate as articles (cowork_gate on title, meta and every
    sentence); markdown checkboxes '- [ ] x' become plain bullets first (the box is layout, not words);
    store links become product:<code>; hidden product codes lose their link."""
    import importlib.util
    import cowork_gate
    spec = importlib.util.spec_from_file_location('import_cowork_articles', ROOT / 'tools' / 'import_cowork_articles.py')
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    text = re.sub(r'(?m)^(\s*)[-*]\s+\[[ xX]\]\s+', r'\1- ', str(text))
    article = parse(text)
    bad = cowork_gate.title_problems(article['title'])
    if not article['title'] or bad:
        return None, ['title: ' + (bad[0] if bad else 'missing')]
    meta, gone = cowork_gate.clean(article['meta'])
    report = ['meta: %s (%s)' % (s[:60], r) for s, r in gone]
    body, gone = cowork_gate.clean(article['body'])
    report += ['body: %s (%s)' % (s[:60], r) for s, r in gone]
    body = tool.neutral_links(body)
    for code in hidden:
        body = re.sub(r'\[([^\]]+)\]\(product:' + re.escape(code) + r'\)', r'\1', body)
    if len(re.findall(r"[A-Za-z']+", body)) < SHORT_MIN_WORDS:
        return None, report + ['too short after the gate']
    if 'product:' not in body:
        return None, report + ['no verifiable product link']
    meta = meta[:155].rsplit(' ', 1)[0] if len(meta) > 155 else meta
    return {'title': article['title'], 'meta': meta, 'body': body}, report


def import_short(sources, out_dir=None, hidden=frozenset()):
    """Gate and write short pages into site_articles/ (an existing name is never overwritten).
    Returns (imported slugs, report lines). Each page still waits in /list for the owner (queue())."""
    out = Path(out_dir or ARTICLES_DIR)
    out.mkdir(parents=True, exist_ok=True)
    imported, report = [], []
    for source in sources:
        for path in sorted(Path(source).glob('*.md')):
            if path.name.lower() == 'readme.md':
                continue
            slug = re.sub(r'[^a-z0-9-]+', '-', path.stem.lower()).strip('-')[:70]
            article, lines = short_page(path.read_text(encoding='utf-8'), hidden)
            report += [slug + ': removed ' + line for line in lines]
            target = out / (slug + '.md')
            if article is None or target.exists():
                report.append(slug + ': NOT imported' + (' (name exists)' if article else ''))
                continue
            target.write_text('# ' + article['title'] + '\n\n**Meta description:** ' + article['meta'] + '\n\n'
                              + article['body'] + '\n', encoding='utf-8')
            imported.append(slug)
    return imported, report


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == 'import-short':
        done, lines = import_short(sys.argv[2:])
        print('\n'.join(lines))
        print(f'Imported {len(done)} short page(s): ' + ', '.join(done))
