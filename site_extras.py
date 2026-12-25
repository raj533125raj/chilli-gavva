"""Extra pages of the public site (job T4): free tools, free printables, topic pages, guides.

listed_site calls two steps:
  build(site, models, base, db_path, products)         -> links of every extra page (they go into sitemap.xml)
  after_render(site, models, base, db_path, products)  -> their links on the finished home page, the shop look
                                                          (only when /sitelook is on), sitemap dates and pictures

Every page is checked before it counts: a broken page is left out with its reason and all the others are published.
Nothing here needs Pillow or the network: publish.yml builds the site with plain Python.
"""
import hashlib
import html
import json
import logging
import re
import shutil
from pathlib import Path

import gumroad_autolist as auto
import selltest_site

LOG = logging.getLogger('site_extras')
ASSETS = Path(__file__).resolve().parent / 'site_assets'
SHOP_NAME = 'Chilli Gavva'
LEFT_OUT_KEY = 'site_extras_left_out'
# (module, its folder on the site). A module that does not exist yet is skipped.
PARTS = (('free_tools', 'tools'), ('free_printables', 'printables'), ('january_kit', 'january-kit'), ('calendar_pages', 'calendar-2027'),
         ('calendar_2028', 'calendar-2028'), ('topic_pages', ''),
         # 24 Dec jobs, each used as soon as its file exists: U2 custom work, U5 partners
         ('custom_page', 'made-for-you'), ('partner_page', 'partners'),
         # 24 Dec, second round: V1 apps, V2 templates and spreadsheet answers, V3 books, V4 India
         ('app_pages', 'apps'), ('planner_free', 'free-planners'), ('template_pages', 'templates'), ('answer_pages', 'spreadsheet-help'), ('which_pages', 'which'), ('es_pages', 'es'), ('book_pages', 'books'),
         ('india_pages', 'india'))
# Topic -> (menu name, words that put a product, tool or guide there). Most specific first.
TOPICS = {
    'job-search': ('Job search', ('resume', 'job', 'cover letter', 'interview', 'career')),
    'debt-payoff': ('Debt payoff', ('debt', 'snowball', 'avalanche', 'payoff')),
    'small-business': ('Small business', ('invoice', 'freelance', 'client', 'small business', 'small shop', 'inventory',
                                          'order', 'saas', 'revenue', 'vendor')),
    'students': ('Students', ('student', 'college', 'textbook', 'study', 'school', 'semester', 'assignment', 'teacher')),
    'planners-2027': ('Planners', ('planner 2027', '2027', 'habit', 'routine', 'weekly planner', 'daily planner', 'adhd',
                                   'calendar', 'chore', 'cleaning', 'planning habit', 'weekly focus')),
    'budget': ('Money', ('budget', 'expense', 'saving', 'sinking', 'subscription', 'bill', 'money', 'spending',
                         'cost', 'renewal')),
}


class PageProblem(ValueError):
    """One extra page may not go out: (its folder, the reason)."""

    def __init__(self, slug, reason):
        super().__init__(slug + ': ' + reason)
        self.slug, self.reason = slug, reason


def e(value):
    return html.escape(str(value), quote=True)


def topic_of(text):
    """The first topic whose words are in the text (whole words), or ''."""
    text = ' ' + re.sub(r'[^a-z0-9]+', ' ', str(text).lower()) + ' '
    for slug, (_name, words) in TOPICS.items():
        if any(re.search(r'\b' + re.escape(w) + r'(?:s|er|ers|ing)?\b', text) for w in words):
            return slug
    return ''


def model_topic(model):
    return topic_of(model.get('title', '')) or topic_of(str(model.get('format', '')).replace('_', ' '))


def pick_product(models, words, topic=''):
    """The ONE product that fits: a title with one of the words (in the given order), else the topic's first one."""
    for word in words:
        rx = re.compile(r'\b' + re.escape(word.lower()))
        for model in models:
            if rx.search(str(model.get('title', '')).lower()):
                return model
    return next((m for m in models if topic and model_topic(m) == topic), None)


def shop_link(model, medium, campaign):
    """The product's Gumroad link with this page's tag (the full pack, never the sample)."""
    import utm
    url = str(model.get('full_link') or model.get('link') or '')
    if not url:
        return model['url']
    return utm.tag(url.split('?')[0], 'site', campaign, medium=medium)


def product_card(model, medium, campaign, heading):
    """One product: picture and name open our product page, the button opens the shop."""
    if model is None:
        return ''
    link = shop_link(model, medium, campaign)
    return ('<section class="one-pack"><h2>' + e(heading) + '</h2><article class="pack-row"><a href="' + e(model['url'])
            + '"><img src="' + e(model['url'] + 'cover.png') + '" width="320" height="180" loading="lazy" alt="'
            + e(model['title'] + ' cover') + '"></a><div><h3><a href="' + e(model['url']) + '">' + e(model['title'])
            + '</a></h3><p>' + e(first_line(model)) + '</p><p><a class="button" rel="noopener" href="' + e(link)
            + '">See the full pack</a></p></div></article></section>')


def first_line(model, limit=150):
    """Whole sentences only: the product's own first sentence when it fits, else a plain fact line. Never cut."""
    text = ' '.join(str(model.get('description') or '').split())
    first = re.split(r'(?<=[.!?])\s+', text)[0] if text else ''
    if first and len(first) <= limit and not first.lower().startswith(model['title'].lower() + ':'):
        return first
    return file_line(model) + '. Look at the real pages before you choose.'


def file_line(model):
    """'1 spreadsheet and 2 documents' from the real file list."""
    kinds = (('spreadsheet', ('.xlsx', '.csv')), ('document', ('.docx',)), ('printable PDF', ('.pdf',)))
    parts = []
    for name, ends in kinds:
        count = sum(1 for f in model.get('files') or [] if str(f).lower().endswith(ends))
        if count:
            parts.append(f'{count} {name}' + ('s' if count > 1 else ''))
    return (' and '.join([', '.join(parts[:-1]), parts[-1]]) if len(parts) > 1 else ''.join(parts)) or 'Digital files'


def ld(data):
    import site_seo
    return site_seo._ld(data)


def crumbs(base, trail):
    """(visible navigation, BreadcrumbList) for [(name, url)] ending at the page itself."""
    trail = [('Home', base + '/')] + list(trail)
    shown = ' › '.join('<a href="' + e(u) + '">' + e(n) + '</a>' for n, u in trail[:-1]) + ' › <span>' + e(trail[-1][0]) + '</span>'
    return ('<nav class="crumbs" aria-label="Breadcrumb">' + shown + '</nav>',
            {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': n, 'name': name, 'item': url} for n, (name, url) in enumerate(trail, 1)]})


def faq_html(pairs):
    return '<section class="faq"><h2>Questions</h2>' + ''.join(
        '<h3 class="faq-question">' + e(q) + '</h3><p>' + e(a) + '</p>' for q, a in pairs) + '</section>'


def write_page(ctx, slug, title, description, body, trail, image='', schemas=(), kind='website', script=''):
    """Write site/<slug>/index.html with title, description, canonical, breadcrumb, schema and share picture."""
    import public_catalog
    import site_look
    import site_seo
    if len(title) > 60 or len(description) > 155:
        raise PageProblem(slug, 'title or description too long')
    base = ctx['base']
    url = base + '/' + slug + '/'
    nav, crumb_schema = crumbs(base, trail)
    extra = ''.join(ld(s) for s in (crumb_schema,) + tuple(s for s in schemas if s))
    if image:
        extra += '<meta property="og:image:alt" content="' + e(title) + '">'
    extra += '<style>' + site_look.PARTS_CSS + '</style>'
    try:
        page = public_catalog.page(title, description, url, body, image, kind, extra, base=base, db_path=ctx['db'])
    except ValueError:
        raise PageProblem(slug, 'money or private data') from None
    page = page.replace('<main>', '<main>' + nav, 1)
    if script:
        page = page.replace('</body>', '<script>' + script + '</script></body>', 1)
    try:
        selltest_site.public_check(page)
    except ValueError:
        raise PageProblem(slug, 'money or private data') from None
    dest = selltest_site.safe_path(ctx['site'], slug)
    dest.mkdir(parents=True, exist_ok=True)
    selltest_site.safe_path(dest, 'index.html').write_text(page, encoding='utf-8')
    return url


def copy_asset(ctx, name, target):
    """Copy one committed asset (site_assets/<name>) into the site. Returns its public link, '' when missing."""
    source = ASSETS / name
    if not source.is_file():
        return ''
    dest = selltest_site.safe_path(ctx['site'], target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    if not dest.is_file() or dest.read_bytes() != data:
        dest.write_bytes(data)
    return ctx['base'] + '/' + target


# ---- the two steps ------------------------------------------------------------------------------------
def _part(name):
    import importlib
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
        return None


def owned_names():
    """Top-level names of the site that belong to the extra pages (site_builder keeps them when it cleans up)."""
    return {folder for _n, folder in PARTS if folder} | set(TOPICS) | {'guides', 'share_items.json', 'boards'}   # boards = pin_factory's feeds (U3)


def _clear(site):
    """Remove only our own folders, so a page that is no longer made never stays online."""
    for name in owned_names():
        path = selltest_site.safe_path(site, name)
        if path.is_dir():
            shutil.rmtree(path)
        elif path.is_file():
            path.unlink()


def build(site, models, base, db_path=None, products=None):
    site = Path(site)
    site.mkdir(parents=True, exist_ok=True)
    left_out = {}
    urls = []
    for _round in range(12):   # a broken page is left out, then the hubs are made again without it
        _clear(site)
        ctx = {'site': site, 'models': list(models), 'base': base.rstrip('/'), 'db': db_path, 'products': products,
               'skip': set(left_out), 'items': []}
        urls = []
        for name, folder in PARTS:
            if name in left_out:
                continue
            part = _part(name)
            if part is None:
                continue
            try:
                urls += part.build_pages(ctx)
            except PageProblem as exc:
                left_out[exc.slug] = exc.reason
                break
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                left_out[name] = type(exc).__name__ + ': ' + str(exc)[:120]
                break
        else:
            found = {}
            for url in urls:
                slug = url[len(ctx['base']) + 1:].strip('/')
                problems = page_problems(site, slug, ctx['base'], urls)
                if problems:
                    found[slug] = problems[0]
            if not found:
                break
            left_out.update(found)
    else:
        _clear(site)
        urls = []
    for name, reason in sorted(left_out.items()):
        LOG.warning('extra page left out: %s (%s)', name, reason)
    if left_out != (auto.get(LEFT_OUT_KEY, {}, db_path) or {}):
        auto.put(LEFT_OUT_KEY, left_out, db_path)
    if urls:
        _share_items(ctx, products)
    return urls


def _share_items(ctx, products):
    text = json.dumps(ctx['items'], indent=1, ensure_ascii=False) + '\n'
    selltest_site.public_check(text)
    selltest_site.safe_path(ctx['site'], 'share_items.json').write_text(text, encoding='utf-8')
    if products:
        selltest_site.safe_path(products, 'share_items.json').write_text(text, encoding='utf-8')


def page_problems(site, slug, base, urls=()):
    """Reasons an extra page must not go out (empty = good)."""
    path = Path(site) / slug / 'index.html'
    if not path.is_file():
        return ['page not written']
    text = path.read_text(encoding='utf-8')
    try:
        selltest_site.public_check(text)
    except ValueError:
        return ['money or private data']
    import site_finish
    return [p for p in (site_finish.script_problem(text),) if p]


# ---- new year --------------------------------------------------------------------------------------------
def new_year(site, models, base, db_path=None):
    """(free things [(url, title, line, picture)], 3 products, heading) that lead the home page today (page_calendar), else None."""
    import page_calendar
    today = page_calendar.front(auto.local_day(None))
    if not today:
        return None
    heading, pages, topics = today
    try:
        items = json.loads((Path(site) / 'share_items.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    urls = [base + '/' + page + '/' for page in pages]
    free = [(i['link'], i['title'].split(':')[0], i['line'], i['picture']) for u in urls for i in items if i['link'] == u][:3]
    packs = []
    for topic in topics:   # one per topic, the first that fits
        pack = next((m for m in models if model_topic(m) == topic), None)
        if pack is not None and len(packs) < 3:
            packs.append(pack)
    return (free, packs, heading) if free else None


def new_year_plain(site, models, base, db_path=None):
    """The block for the plain home page (shop look off)."""
    found = new_year(site, models, base, db_path)
    if not found:
        return ''
    rows = [(u, t) for u, t, _l, _p in found[0]] + [(m['url'], m['title']) for m in found[1]]
    return '<section id="start-2027"><h2>' + e(found[2]) + '</h2><ul>' + ''.join(
        '<li><a href="' + e(u) + '">' + e(t) + '</a></li>' for u, t in rows) + '</ul></section>'


def _links(site, folder, base, title_of):
    out = []
    for path in sorted((Path(site) / folder).glob('*/index.html')):
        out.append((base + '/' + folder + '/' + path.parent.name + '/', title_of(path)))
    return out


def _page_title(path):
    found = re.search(r'<title>(.*?)</title>', path.read_text(encoding='utf-8'), re.S)
    return html.unescape(found.group(1)).strip() if found else path.parent.name


def home_links(site, base):
    """The 'Free' block for the plain home page."""
    parts = []
    for folder, heading in (('templates', 'Free templates'), ('spreadsheet-help', 'Spreadsheet help'), ('tools', 'Free tools'), ('printables', 'Free printables'), ('free-planners', 'Free planners for January'), ('apps', 'Free apps')):
        rows = _links(site, folder, base, _page_title)
        if rows:
            parts.append('<h2><a href="' + e(base + '/' + folder + '/') + '">' + heading + '</a></h2><ul>' + ''.join(
                '<li><a href="' + e(u) + '">' + e(t) + '</a></li>' for u, t in rows) + '</ul>')
    topics = [(base + '/' + s + '/', name) for s, (name, _w) in TOPICS.items() if (Path(site) / s / 'index.html').is_file()]
    if topics:
        parts.append('<h2>Topics</h2><nav>' + ''.join('<a href="' + e(u) + '">' + e(n) + '</a>' for u, n in topics) + '</nav>')
    return '<section id="free-things">' + ''.join(parts) + '</section>' if parts else ''


def after_render(site, models, base, db_path=None, products=None):
    site, base = Path(site), base.rstrip('/')
    home = selltest_site.safe_path(site, 'index.html')
    text = home.read_text(encoding='utf-8')
    block = home_links(site, base)
    if block and 'id="free-things"' not in text:
        text = text.replace('</main>', block + '</main>', 1)
        text = re.sub(r'<main>', lambda m: '<main>' + new_year_plain(site, models, base, db_path), text, count=1)
        selltest_site.public_check(text)
        home.write_text(text, encoding='utf-8')
    link_guides(site, base)
    import template_links
    template_links.link_guides(site, base)
    import site_look
    if site_look.is_on(db_path):
        site_look.apply(site, models, base, db_path, products)
    try:   # U3-C-1: the six Pinterest feeds, only pins whose page is online by now
        import pin_factory
        pin_factory.build(site, models, base, db_path, products=products)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        LOG.warning('pin feeds skipped: %s: %s', type(exc).__name__, str(exc)[:120])
    try:   # U3-G: three ways on from every page
        import page_links
        page_links.apply(site, base)
        import es_pages
        es_pages.headings(site)
    except (OSError, ValueError, KeyError) as exc:
        LOG.warning('next links skipped: %s: %s', type(exc).__name__, str(exc)[:120])
    import site_finish
    site_finish.finish(site, base, db_path)
    return bool(block)


def link_guides(site, base):
    """'our free Debt payoff calculator' in a guide becomes a link to that tool or page, when it is online."""
    import free_printables
    import free_tools
    names = [('tools', t['slug'], t['short']) for t in free_tools.TOOLS] + [('printables', p['slug'], p['short']) for p in free_printables.PRINTABLES]
    linked = 0
    for path in sorted((Path(site) / 'blog').glob('*/index.html')):
        text = new = path.read_text(encoding='utf-8')
        for folder, slug, name in names:
            url = base + '/' + folder + '/' + slug + '/'
            if (Path(site) / folder / slug / 'index.html').is_file() and 'href="' + url + '"' not in new:
                start = new.find('<main>')
                head, body = new[:start], new[start:]
                body = re.sub(r'(<p>[^<]*[Oo]ur free )(' + re.escape(e(name)) + r')\b', lambda m: m.group(1) + '<a href="' + e(url) + '">' + m.group(2) + '</a>', body, count=1)
                new = head + body
        if new != text:
            path.write_text(new, encoding='utf-8')
            linked += 1
    return linked


# ---- shared pieces of the pages -----------------------------------------------------------------------
def faq_schema(pairs):
    import site_seo
    return site_seo.faq_ld(pairs)


def guides(ctx):
    """[(url, title)] of the guides and articles that are on the site now (made before the extra pages)."""
    if 'guides' not in ctx:
        ctx['guides'] = _links(ctx['site'], 'blog', ctx['base'], _page_title)
    return ctx['guides']


def pick_guide(ctx, words):
    for word in words:
        for url, title in guides(ctx):
            if word.lower() in title.lower():
                return url, title
    return None


def item_picture(ctx, url):
    return next((i['picture'] for i in ctx['items'] if i['link'] == url), '')


def tiles(rows):
    """Cards of free things: [(url, name, one line, picture)]."""
    return '<section class="cards tiles">' + ''.join(
        '<article><a href="' + e(url) + '">'
        + ('<img src="' + e(picture) + '" width="600" height="315" loading="lazy" alt="' + e(name) + '">' if picture else '')
        + '<h2>' + e(name) + '</h2></a><p>' + e(line) + '</p></article>' for url, name, line, picture in rows) + '</section>'
