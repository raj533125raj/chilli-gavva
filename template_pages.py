"""The pages of the free templates: /templates/<name>/ and the shelf /templates/ (job V2, paths C, D and I).

One page = the real filled sheet or letter as a picture, its download on the first phone screen, how to fill it in, what the formula
does, usual mistakes, three questions, one pack that goes further (with counted numbers) and other free things.
"""
import hashlib
import re
import zipfile
from functools import lru_cache
from pathlib import Path

import template_plan as plan

MAIN, SHORT_TITLE = 'templates', 60
GROUPS = (('letters', 'Letters and forms'), ('lists', 'Checklists to print'), ('money', 'Money'), ('work', 'Work and shop'), ('school', 'School'), ('home', 'Home'), ('events', 'Events and clubs'))
# A pack for a special group of people is offered only on a page that is about them.
NARROW = set('pet musician gear textbook college saas maintenance wedding freelancer teacher nurse student couple'.split())
SEARCH = '''(function(){var q=document.getElementById("find"),n=document.getElementById("found"),c=[].slice.call(document.querySelectorAll(".shelf article")),s=[].slice.call(document.querySelectorAll(".shelf"));function go(){var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean),k=0;c.forEach(function(a){var t=(a.textContent+" "+(a.getAttribute("data-w")||"")).toLowerCase(),ok=w.every(function(x){return t.indexOf(x)>-1});a.hidden=!ok;if(ok)k++});s.forEach(function(x){x.hidden=!x.querySelector("article:not([hidden])")});n.textContent=w.length?(k?k+(k==1?" thing fits":" things fit"):"Nothing fits. Try a shorter word, for example list or budget."):""}q.addEventListener("input",go);q.form.addEventListener("submit",function(e){e.preventDefault();go()})})();'''


def titled(name, *ends):
    """The longest title that still fits into a search result."""
    return next((name + x for x in ends if len(name + x) <= SHORT_TITLE), name)


# ---- the pack that goes further ----------------------------------------------------------------------------------
def pick_pack(models, words, topic):
    """The one pack that fits best: a word of the page in its title, never a pack made for other people when a general one exists."""
    import site_extras as sx
    best = None
    for n, model in enumerate(models):
        title = set(re.findall(r'[a-z0-9]+', model.get('title', '').lower()))
        stems = title | {t.rstrip('s') for t in title}
        hits = [i for i, w in enumerate(words) if set(w.lower().split()) <= stems]
        fits = topic and sx.model_topic(model) == topic
        if not hits and not fits:
            continue
        other = len((stems & NARROW) - {x for w in words for x in w.split()})
        rank = (other, 0 if hits and fits else 1 if hits else 2, hits[0] if hits else 9, n)
        if best is None or rank < best[0]:
            best = (rank, model)
    return best[1] if best else None


def count_book(data):
    """What can be counted in one .xlsx: tabs, cells with a formula, charts."""
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        tabs = [n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n)]
        formulas = sum(len(re.findall(rb'<f[ >]', z.read(n))) for n in tabs)
        return dict(tabs=len(tabs), formulas=formulas, charts=sum(bool(re.fullmatch(r'xl/charts/chart\d+\.xml', n)) for n in names))


@lru_cache(maxsize=64)
def _count_zip(path, _stamp):
    import file_facts
    out = dict(tabs=0, formulas=0, charts=0, files=0)
    with zipfile.ZipFile(path) as z:
        rows = {Path(n).name: n for n in z.namelist() if not n.endswith('/') and '__MACOSX' not in n and not Path(n).name.startswith('.')}
        out['files'] = sum(not re.match(r'(?i)(readme|licen[sc]e)', n) for n in rows)
        for name, member in rows.items():
            if name.lower().endswith('.xlsx') and not file_facts.companion(name, rows):
                for key, value in count_book(z.read(member)).items():
                    out[key] += value
    return out


def pack_numbers(ctx, model):
    """Counted in the pack's own download, or None (then no comparison is shown)."""
    folder = str(model.get('folder') or '')
    if not ctx.get('products') or not folder:
        return None
    for place in ('upload/' + folder, folder):
        path = Path(ctx['products']) / place / 'product.zip'
        if path.is_file() and not path.is_symlink():
            try:
                found = _count_zip(str(path), path.stat().st_mtime_ns)
            except (OSError, ValueError, KeyError, zipfile.BadZipFile):
                return None
            return found if found['tabs'] else None
    return None


def comparison(ctx, free, model):
    """The small table "this free sheet | the full pack": only counted numbers, '' when the pack cannot be counted."""
    import site_extras as sx
    pack = pack_numbers(ctx, model) if model else None
    if not pack:
        return ''
    rows = [('Files in the download', free['files'], pack['files']), ('Tabs', free['tabs'], pack['tabs']),
            ('Cells with a formula', free['formulas'], pack['formulas']), ('Charts', free['charts'], pack['charts'])]
    return ('<div class="result scroll versus"><table><tr><th scope="col">Counted in the files</th><th scope="col">This free file</th><th scope="col">' + sx.e(model['title'])
            + '</th></tr>' + ''.join(f'<tr><td>{sx.e(a)}</td><td>{b:,}</td><td>{c:,}</td></tr>' for a, b, c in rows) + '</table></div>')


def medium(name):
    """The kind of free page in the shop link. Until utm.py knows 'template' and 'answer' (docs/V2-HANDOFF-utm.patch) the nearest known kind is used;
    the page's own name is in the link either way."""
    import utm
    return name if name in utm.SITE_MEDIUMS else {'template': 'printable', 'answer': 'guide'}[name]


def pack_block(ctx, model, slug, free, kind='template'):
    import site_extras as sx
    if model is None:
        return ''
    table = comparison(ctx, free, model)
    card = sx.product_card(model, medium(kind), slug, 'When you want a whole set')
    return card.replace('<article class="pack-row">', '<p>The free file is complete and stays free. The pack is for more: other tabs, more pages, ready to use together.</p>' + table
                        + '<article class="pack-row">', 1) if table else card


# ---- other free things ------------------------------------------------------------------------------------------------
def _words(text):
    return {re.sub(r's$', '', w) for w in re.findall(r'[a-z0-9]{3,}', text.lower())} - set('the and for with free template excel sheet your you that this what how one'.split())


def neighbours(ctx, page, words, group, count=3):
    """Three free pages that are online now: near in topic, and not the same three on every page."""
    online = plan.online(ctx)
    rows = []
    for other in everything():
        key = MAIN + '/' + other['slug']
        if key == page or key not in online:
            continue
        near = 2 * len(words & _words(other['title'] + ' ' + ' '.join(other['words']))) + (3 if other['group'] == group else 0)
        rows.append((-near, hashlib.sha256((page + key).encode()).hexdigest(), key, other['title'], other['page']['line']))
    return [(ctx['base'] + '/' + key + '/', title, line) for _n, _h, key, title, line in sorted(rows)[:count]]


def everything():
    """All sheets and letters with the same keys: slug, title, group, words, page."""
    import free_sheets
    docs = plan._part('free_docs')
    return list(free_sheets.load()) + (list(docs.load()) if docs else [])


# ---- one page ------------------------------------------------------------------------------------------------------------
def _list(kind, rows):
    import site_extras as sx
    return f'<{kind}>' + ''.join('<li>' + sx.e(r) + '</li>' for r in rows) + f'</{kind}>'


def _picture_size(name):
    """(width, height) of a committed JPEG, read from its own header: the page never jumps while it loads."""
    import site_extras as sx
    data = (sx.ASSETS / name).read_bytes()
    at = 2
    while at < len(data) - 9:
        if data[at] != 0xFF:
            break
        mark, size = data[at + 1], int.from_bytes(data[at + 2:at + 4], 'big')
        if mark in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[at + 7:at + 9], 'big'), int.from_bytes(data[at + 5:at + 7], 'big')
        at += 2 + size
    return 1200, 630


def page(ctx, item):
    import site_extras as sx
    slug, text, base = item['slug'], item['page'], ctx['base']
    key, folder = MAIN + '/' + slug, f'{MAIN}/{slug}'
    url = f'{base}/{key}/'
    sheet = 'blocks' in item
    files = [(f'{slug}.xlsx', 'Download the Excel file')] if sheet else [(f'{slug}.docx', 'Download for Word'), (f'{slug}-A4.pdf', 'PDF, A4'), (f'{slug}-Letter.pdf', 'PDF, US Letter')]
    if item['group'] == 'lists':      # people come to print it
        files = [(f'{slug}-Letter.pdf', 'PDF to print, US Letter'), (f'{slug}-A4.pdf', 'PDF, A4'), (f'{slug}.docx', 'Word file to change')]
    links = [(sx.copy_asset(ctx, f'{folder}/{name}', f'{folder}/{name}'), label) for name, label in files]
    picture = sx.copy_asset(ctx, f'{folder}/picture.jpg', f'{folder}/picture.jpg')
    share = sx.copy_asset(ctx, f'{folder}/share.jpg', f'{folder}/share.jpg')
    card = sx.copy_asset(ctx, f'{folder}/card.jpg', f'{folder}/card.jpg')
    if not picture or not share or not card or not all(u for u, _l in links):
        raise sx.PageProblem(key, 'file or picture missing')
    wide, high = _picture_size(f'{folder}/picture.jpg')
    title = titled(item['title'], *((': Free Excel Template With an Example', ': Free Excel Template', ' for Excel, Free') if sheet else (': Free Printable PDF and Word', ': Free Printable PDF', ': Free to Print') if item['group'] == 'lists' else (': Free Word Template and PDF', ': Free Word Template', ' for Word, Free')))
    buttons = ''.join(f'<a class="button{" second" if n else ""}" href="{sx.e(u)}" download>{sx.e(label)}</a>' for n, (u, label) in enumerate(links))
    if sheet:
        import free_sheets
        facts = free_sheets.facts(item)
        ref, formula = free_sheets.shown_formula(item, text['how'][1])
        small = 'No sign-up, no macros, free for personal use. One empty tab and one filled example. It prints on one page.' if not item['long'] else \
            'No sign-up, no macros, free for personal use. One empty tab and one filled example.'
        middle = ('<h2>What the formula does</h2><p>' + sx.e(text['how'][0]) + '</p><p class="formula">' + sx.e(formula.replace('$', '')) + '</p><p><small>This is cell ' + sx.e(ref)
                  + ' of the example tab, written without the signs that hold a cell in place. It uses only functions that Excel, LibreOffice and Google Sheets all have.</small></p>')
        numbers = dict(files=1, **count_book((sx.ASSETS / folder / f'{slug}.xlsx').read_bytes()))
        assert numbers['formulas'] >= facts['formulas']
    else:
        small = 'No sign-up, free for personal use. A simple pattern, not legal advice.'
        middle = '<h2>What to change first</h2><p>' + sx.e(text['how'][0]) + '</p>'
        numbers = dict(files=len(files), tabs=0, formulas=0, charts=0)
    body = ('<div class="sheet"><div><p class="lead">' + sx.e(text['line']) + '</p><p class="acts">' + buttons + '</p><p><small>' + small + '</small></p><p>' + sx.e(text['intro'])
            + f'</p></div><img class="shot" src="{sx.e(picture)}" width="{wide}" height="{high}" alt="' + sx.e(item['title'] + (' with example numbers' if sheet else ', filled with an example')) + '"></div>'
            + '<section class="about-tool"><h2>How to fill it in</h2>' + _list('ol', text['fill']) + middle + '<h2>Three usual mistakes</h2>' + _list('ul', text['mistakes']) + '</section>'
            + pack_block(ctx, pick_pack(ctx['models'], item['words'], item['topic'] or 'budget'), slug, numbers) + sx.faq_html(text['faq']))
    near = neighbours(ctx, key, _words(item['title'] + ' ' + ' '.join(item['words'])), item['group'])
    if near:
        body += '<section class="more text"><h2>More free files</h2><ul>' + ''.join(f'<li><a href="{sx.e(u)}">{sx.e(t)}</a>: {sx.e(l)}</li>' for u, t, l in near) + '</ul></section>'
    about = next(d for d in (f'Free {item["title"].lower()} to download. {text["line"]}', text['line']) if len(d) <= 155)
    kind = 'application/vnd.openxmlformats-officedocument.' + ('spreadsheetml.sheet' if sheet else 'wordprocessingml.document')
    work = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': item['title'], 'url': url, 'description': about, 'image': picture,
            'encodingFormat': kind, 'isAccessibleForFree': True}
    sx.write_page(ctx, key, title, about, body, [('Free templates', f'{base}/{MAIN}/'), (item['title'], url)], share, (work, sx.faq_schema(text['faq'])))
    ctx['items'].append(dict(kind='template', slug=slug, title=item['title'], line=text['line'], topic=item['topic'], picture=share, link=url))
    return url


# ---- the shelf -------------------------------------------------------------------------------------------------------------
def _tile(ctx, item):
    import site_extras as sx
    link, words = f"{ctx['base']}/{MAIN}/{item['slug']}/", ' '.join([item['phrase'], *item['words']])
    return (f'<article data-w="{sx.e(words)}"><a href="{sx.e(link)}"><img src="{sx.e(link + "card.jpg")}" width="480" height="252" loading="lazy" alt="{sx.e(item["title"])}"><h3>'
            + sx.e(item['title']) + '</h3></a><p>' + sx.e(item['page']['line']) + '</p></article>')


def shelf(ctx, items, online):
    import gumroad_autolist as auto
    import site_extras as sx
    base, today = ctx['base'], auto.local_day(None)
    letters = sum('blocks' not in i for i in items)
    fresh = sorted((i for i in items if plan.is_new(online[MAIN + '/' + i['slug']], today)), key=lambda i: online[MAIN + '/' + i['slug']], reverse=True)[:4]
    body = ('<p>Small, complete files for one job each. Every sheet comes with an empty tab and a filled example. No sign-up, free for personal use.</p>'
            '<form class="tool-box" role="search"><label for="find">What do you need?</label><input id="find" type="search" autocomplete="off" placeholder="for example: rent, guests, hours">'
            '<p id="found" aria-live="polite"></p></form>')
    if fresh and len(fresh) < len(items):
        body += '<section><h2>New this week</h2><ul>' + ''.join(f'<li><a href="{sx.e(base)}/{MAIN}/{i["slug"]}/">{sx.e(i["title"])}</a></li>' for i in fresh) + '</ul></section>'
    for group, name in GROUPS:
        rows = [i for i in items if i['group'] == group]
        if rows:
            body += f'<section class="shelf"><h2 id="{group}">{name}</h2><div class="cards tiles">' + ''.join(_tile(ctx, i) for i in rows) + '</div></section>'
    if (Path(ctx['site']) / 'printables' / 'index.html').is_file():
        body += f'<p>You only want paper? See the <a href="{sx.e(base)}/printables/">free printables</a>.</p>'
    listed = {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n, 'name': i['title'], 'url': f"{base}/{MAIN}/{i['slug']}/"} for n, i in enumerate(items, 1)]}
    title = 'Free Templates for Excel and Word' if letters else 'Free Excel Templates for Work, Home and School'
    about = f'{len(items)} free files with a filled example: money, work, school, home and events. For Excel' + (', Word' if letters else '') + ' and Google Sheets. No sign-up.'
    return sx.write_page(ctx, MAIN, title, about, body, [('Free templates', f'{base}/{MAIN}/')], sx.copy_asset(ctx, 'share/templates.jpg', f'{MAIN}/share.jpg'), (listed,), script=SEARCH)


def build_pages(ctx):
    online = plan.online(ctx)
    items = [i for i in everything() if MAIN + '/' + i['slug'] in online]
    if not items or MAIN in ctx['skip']:
        return []
    urls = [page(ctx, i) for i in items]
    return [shelf(ctx, items, online)] + urls
