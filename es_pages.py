"""Spanish editions of the best free sheets (job V2, endless list): /es/<slug>/, page and file in Spanish.

es_sheets.py holds the words. translate() puts them into the checked English sheet: names of columns, menus, examples and the words inside the formulas.
The numbers of both files are compared one by one in tests/test_v2_spanish.py. The shop pack at the end of a page is in English, and the page says so.
"""
import copy
import re

import free_sheets as fs
import template_plan as plan

MAIN = 'es'
ITEMS = []
COMMON = ('Jan=Ene|Feb=Feb|Mar=Mar|Apr=Abr|May=May|Jun=Jun|Jul=Jul|Aug=Ago|Sep=Sep|Oct=Oct|Nov=Nov|Dec=Dic|Monday=Lunes|Tuesday=Martes|Wednesday=Miércoles|Thursday=Jueves|Friday=Viernes|'
          'Saturday=Sábado|Sunday=Domingo|Mon=Lun|Tue=Mar|Wed=Mié|Thu=Jue|Fri=Vie|Sat=Sáb|Sun=Dom|Asha Vale=Lucía Vega|Noel Hart=Noel Prado|Mira Stone=Mira Solís|Theo Lane=Teo Lara|Rosa Field=Rosa Campos')


def P(line, intro, fill, how, mistakes, faq):
    return dict(line=line, intro=intro, fill=fill, how=how, mistakes=mistakes, faq=faq)


def X(source, slug, title, phrase, words, page):
    book = dict(row.split('=', 1) for row in (COMMON + '|' + words).split('|'))
    ITEMS.append(dict(source=source, slug=slug, title=title, phrase=phrase, words=book, page=page))


def load():
    if not ITEMS:
        import es_sheets  # noqa: F401  (fills ITEMS)
    return ITEMS


def get(slug):
    return next(i for i in load() if i['slug'] == slug)


# ---- the sheet -------------------------------------------------------------------------------------------------------------
class Missing(KeyError):
    pass


def _say(book, text, must=True):
    """One word or sentence; spaces at the end stay, because they keep two columns apart."""
    if not isinstance(text, str) or not re.search('[A-Za-z]', text):
        return text
    bare = text.strip()
    if bare in book:
        return text.replace(bare, book[bare])
    if must:
        raise Missing(text)
    return text


def _formula(book, formula):
    if not isinstance(formula, str):
        return formula

    def name(text):
        end = re.search(r'[\^-]*$', text)[0]
        text = text[:len(text) - len(end)] if end else text
        table, dot, column = text.rpartition('.')
        if text.strip() not in book and dot:
            return table + '.' + _say(book, column) + end
        if text.startswith('Total ') and text not in book:
            return 'Total ' + _say(book, text[6:]) + end
        return _say(book, text) + end

    def one(m):
        if m[1] is not None:
            return '"' + _say(book, m[1], False) + '"'
        for n, (a, b) in ((2, '[]'), (3, '{}'), (4, '@@')):
            if m[n] is not None:
                return a + (m[n] if m[n] == '#' else name(m[n])) + b
    return re.sub(r'"([^"]*)"|\[([^\[\]]+)\]|\{([^{}]+)\}|@([^@]+)@', one, formula)


def translate(item):
    """The English sheet with every word in Spanish. A word without a translation stops the work."""
    book = item['words']
    sheet = copy.deepcopy(fs.get(item['source']))
    say, formula = lambda t: _say(book, t), lambda f: _formula(book, f)
    sheet.update(slug=item['slug'], title=item['title'], hint=say(sheet['hint']), tab=say(sheet['tab']), lang='es')
    for block in sheet['blocks']:
        if block['type'] == 'fields':
            block['fields'] = [(say(n), k, formula(v) if isinstance(v, str) and v.startswith('=') else say(v) if k == 'text' else v, [say(x) for x in o] if o else o) for n, k, v, o in block['fields']]
        elif block['type'] == 'tiles':
            block['tiles'] = [(say(n), formula(f), k) for n, f, k in block['tiles']]
        elif block['type'] == 'note':
            block['text'] = say(block['text'])
        elif block['type'] == 'chart':
            block.update(title=say(block['title']), categories=formula(block['categories']), series=tuple((say(n), formula(f)) for n, f in block['series']))
        else:
            typed = [c for c in block['columns'] if not c['f'] and c['fix'] is None]
            block['sample'] = [tuple(v if c['kind'] in ('date', 'time', 'month', 'day') else say(v) for c, v in zip(typed, row)) for row in block['sample']]
            for n, c in enumerate(block['columns']):
                c.update(name=say(c['name']), f=formula(c['f']), first=formula(c['first']), opts=[say(x) for x in c['opts']] if c['opts'] else c['opts'],
                         fix=[say(x) for x in c['fix']] if c['fix'] is not None else None)
                texts = [row[typed.index(c)] for row in block['sample'] if c in typed and typed.index(c) < len(row)] + list(c['fix'] or ())
                need = max([len(w) * 1.05 + 2 for w in c['name'].split()] + ([len(str(t)) + 1.5 for t in texts if isinstance(t, str)] if not c['wrap'] else []), default=0)
                c['width'] = max(c['width'], round(min(need, 44), 1))
            names = [c['name'] for c in block['columns']]
            if len(set(names)) != len(names):
                raise Missing('two columns with one name: ' + str(names))
            block['title'] = say(block['title'])
            block['total'] = {say(k): formula(v) if v.startswith('=') else say(v) for k, v in block['total'].items()}
            block['rules'] = [(formula(rule), look, *(say(x) for x in where)) for rule, look, *where in block['rules']]
    return sheet


# ---- the page --------------------------------------------------------------------------------------------------------------
def spanish(ctx, key):
    """The page says itself that it is in Spanish, for readers and for screen readers."""
    import selltest_site
    path = selltest_site.safe_path(ctx['site'], key) / 'index.html'
    path.write_text(path.read_text(encoding='utf-8').replace('<html lang="en">', '<html lang="es">', 1), encoding='utf-8')


def page(ctx, item):
    import site_extras as sx
    import template_pages as tp
    base, slug, text = ctx['base'], item['slug'], item['page']
    key = f'{MAIN}/{slug}'
    url, english = f'{base}/{key}/', f'templates/{item["source"]}'
    file, picture, share = (sx.copy_asset(ctx, f'{key}/{n}', f'{key}/{n}') for n in (slug + '.xlsx', 'picture.jpg', 'share.jpg'))
    if not (file and picture and share):
        raise sx.PageProblem(key, 'file or picture missing')
    wide, high = tp._picture_size(f'{key}/picture.jpg')
    body = ('<div class="sheet"><div><p class="lead">' + sx.e(text['line']) + f'</p><p class="acts"><a class="button" href="{sx.e(file)}" download>Descargar el archivo de Excel</a></p>'
            '<p><small>Sin registro, sin macros, gratis para uso personal. Una hoja vacía y otra con un ejemplo.</small></p><p>' + sx.e(text['intro'])
            + f'</p></div><img class="shot" src="{sx.e(picture)}" width="{wide}" height="{high}" alt="{sx.e(item["title"])} con números de ejemplo"></div>'
            '<section class="about-tool"><h2>Cómo se rellena</h2>' + tp._list('ol', text['fill']) + '<h2>Qué calcula la hoja</h2><p>' + sx.e(text['how'])
            + '</p><p><small>Usa solo funciones que tienen Excel, LibreOffice y Google Sheets. Excel las muestra en tu idioma.</small></p><h2>Tres errores frecuentes</h2>' + tp._list('ul', text['mistakes']) + '</section>'
            + sx.faq_html(text['faq']))
    online = plan.online(ctx)
    rows = [i for i in load() if i is not item and f'{MAIN}/{i["slug"]}' in online]
    at = load().index(item)
    rows = sorted(rows, key=lambda i: (load().index(i) - at) % len(load()))[:3]
    if rows:
        body += '<section class="more text"><h2>Más hojas en español</h2><ul>' + ''.join(f'<li><a href="{sx.e(base)}/{MAIN}/{i["slug"]}/">{sx.e(i["title"])}</a>: {sx.e(i["page"]["line"])}</li>' for i in rows) + '</ul></section>'
    if english in online:
        body += f'<p>¿La necesitas en inglés? <a href="{sx.e(base)}/{english}/" hreflang="en">{sx.e(fs.get(item["source"])["title"])}</a></p>'
    source = fs.get(item['source'])
    model = tp.pick_pack(ctx['models'], source['words'], source['topic'] or 'budget')
    if model:
        body += sx.product_card(model, tp.medium('template'), slug, 'Un paquete completo, en inglés')
    title = tp.titled(item['title'], ': plantilla de Excel gratis', ': plantilla gratis', '')
    work = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': item['title'], 'url': url, 'description': text['line'], 'image': picture, 'inLanguage': 'es',
            'encodingFormat': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'isAccessibleForFree': True}
    sx.write_page(ctx, key, title, text['line'], body, [('Plantillas en español', f'{base}/{MAIN}/'), (item['title'], url)], share, (work, sx.faq_schema(text['faq'])))
    spanish(ctx, key)
    return url


def shelf(ctx, items):
    import site_extras as sx
    base = ctx['base']
    about = 'Plantillas de Excel en español, gratis y sin registro: facturas, gastos, inventario, horarios y bodas. Cada una con un ejemplo.'
    body = ('<p class="lead">Hojas sencillas en español, cada una para una sola cosa. Descargas el archivo, miras el ejemplo y rellenas la hoja vacía.</p><p>El resto de esta página web está en inglés.</p>'
            '<section class="shelf"><h2>Elige una hoja</h2><div class="cards tiles">'
            + ''.join(f'<article><a href="{sx.e(base)}/{MAIN}/{i["slug"]}/"><h3>{sx.e(i["title"])}</h3></a><p>{sx.e(i["page"]["line"])}</p></article>' for i in items) + '</div></section>')
    listed = {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n, 'name': i['title'], 'url': f'{base}/{MAIN}/{i["slug"]}/'} for n, i in enumerate(items, 1)]}
    url = sx.write_page(ctx, MAIN, 'Plantillas de Excel gratis en español', about, body, [('Plantillas en español', f'{base}/{MAIN}/')],
                        sx.copy_asset(ctx, f'{MAIN}/{items[0]["slug"]}/share.jpg', f'{MAIN}/share.jpg'), (listed,))
    spanish(ctx, MAIN)
    return url


def build_pages(ctx):
    online = plan.online(ctx)
    items = [i for i in load() if f'{MAIN}/{i["slug"]}' in online]
    if not items or MAIN in ctx['skip']:
        return []
    urls = [page(ctx, i) for i in items]
    return [shelf(ctx, items)] + urls


def pair_languages(site, base):
    """Both editions name each other in their head, so that a search engine shows the right one."""
    from pathlib import Path
    count = 0
    for i in load():
        two = [('en', f'templates/{i["source"]}'), ('es', f'{MAIN}/{i["slug"]}')]
        paths = [Path(site) / p / 'index.html' for _l, p in two]
        if all(p.is_file() for p in paths):
            tags = ''.join(f'<link rel="alternate" hreflang="{lang}" href="{base}/{p}/">' for lang, p in two)
            for path in paths:
                text = path.read_text(encoding='utf-8')
                if tags not in text:
                    path.write_text(text.replace('</head>', tags + '</head>', 1), encoding='utf-8')
                    count += 1
    return count


def headings(site):
    """The last step: headings that the shared pieces write in English."""
    from pathlib import Path
    for path in (Path(site) / MAIN).rglob('index.html'):
        text = new = path.read_text(encoding='utf-8')
        for one, two in (('>Questions</h2>', '>Preguntas</h2>'), ('>What next?</h2>', '>¿Y ahora qué?</h2>')):
            new = new.replace(one, two)
        if new != text:
            path.write_text(new, encoding='utf-8')
