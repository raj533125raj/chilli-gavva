"""The pages "Which one do I need?" (job V2, endless list): comparisons of two things, and short question tools that end at one answer.

Texts: which_compare.py (V) and which_ask.py (Q). Every page: the answer in two lines, then the table or the questions, the usual mistake, three questions,
links to free files that are online, and one pack. All answers of a question tool also stand on the page, so it works without a script.
"""
import json
from pathlib import Path

import template_plan as plan

MAIN = 'which'
COLORS = {'budget': '175749', 'small-business': '7A4B12', 'students': '3A4C8C', 'job-search': '6B3560', 'planners-2027': '1E5A7A'}
NAMES = {'budget': 'Money and spreadsheets', 'small-business': 'Small business', 'students': 'School and numbers', 'job-search': 'Job search', 'planners-2027': 'Planning'}
ITEMS = []


def V(slug, title, phrase, topic, words, a, b, first, second, rows, example, pick_a, pick_b, both, mistake, faq, links, check):
    """A comparison. rows = (point, a, b). example = (name, sentence, columns, rows). check = (text in the example, the number counted again)."""
    ITEMS.append(dict(kind='compare', slug=slug, title=title, phrase=phrase, topic=topic, words=words, a=a, b=b, first=first, second=second, rows=rows,
                      example=example, pick=(pick_a, pick_b), both=both, mistake=mistake, faq=faq, links=links, check=check))


def Q(slug, title, phrase, topic, words, first, second, tree, results, mistake, faq):
    """Questions with buttons. tree: name -> (question, ((answer, next name), ...)); results: name -> (what to take, why and how, links)."""
    ITEMS.append(dict(kind='ask', slug=slug, title=title, phrase=phrase, topic=topic, words=words, first=first, second=second, tree=tree, results=results,
                      mistake=mistake, faq=faq))


def load():
    if not ITEMS:
        import which_ask  # noqa: F401  (fills ITEMS)
        import which_compare  # noqa: F401
    return ITEMS


def get(slug):
    return next(i for i in load() if i['slug'] == slug)


def roads(item):
    """{result: [the answers that lead there]} for every way through the questions."""
    found = {}

    def walk(name, said):
        if name in item['results'] and name not in item['tree']:
            found.setdefault(name, []).append(said)
            return
        for answer, target in item['tree'][name][1]:
            walk(target, said + [answer])
    walk('start', [])
    return found


# ---- the page --------------------------------------------------------------------------------------------------------------
# The buttons of the first question are in the page; each click shows the next question or the answer that already stands below.
RUN = '''(function(){var d=JSON.parse(document.getElementById("ways").textContent),b=document.getElementById("ask"),q=document.getElementById("q"),o=document.getElementById("o"),r=document.getElementById("r"),p=[];
function go(n){p.push(n);show()}
function show(){var n=p[p.length-1],t=d[n];o.textContent="";r.textContent="";if(t){q.textContent=t[0];t[1].forEach(function(a){var x=document.createElement("button");x.type="button";x.className="second";x.textContent=a[0];x.addEventListener("click",function(){go(a[1])});o.appendChild(x)})}
else{q.textContent="Your answer";r.appendChild(document.getElementById("a-"+n).cloneNode(true));r.firstChild.removeAttribute("id")}
if(p.length>1){var y=document.createElement("button");y.type="button";y.textContent="One step back";y.addEventListener("click",function(){p.pop();show()});o.appendChild(y)}}
b.hidden=false;go("start")})()'''


def _links(ctx, names):
    """Only pages that this build has already written."""
    import site_extras as sx
    out = []
    for name in names:
        path = Path(ctx['site']) / name / 'index.html'
        here = name.split('/')[0] == MAIN
        if here and name in plan.online(ctx):
            title = get(name.split('/')[1])['title']
        elif not here and path.is_file():
            title = sx._page_title(path).split(': Free ')[0]
        else:
            continue
        out.append(f'<a href="{sx.e(ctx["base"])}/{name}/">{sx.e(title)}</a>')
    return out


def _table(cols, rows, first=True):
    import site_extras as sx
    return ('<div class="result scroll"><table><thead><tr>' + ''.join(f'<th scope="col">{sx.e(c)}</th>' for c in cols) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<th scope="row">{sx.e(c)}</th>' if first and not n else f'<td>{sx.e(c)}</td>' for n, c in enumerate(row)) + '</tr>' for row in rows) + '</tbody></table></div>')


def _compare(ctx, i):
    import site_extras as sx
    import template_pages as tp
    name, text, cols, rows = i['example']
    out = '<section class="about-tool"><h2>Side by side</h2>' + _table(('', i['a'], i['b']), i['rows']) + f'<h2>{sx.e(name)}</h2><p>{sx.e(text)}</p>' + _table(cols, rows, len(cols) > 2)
    for thing, pick in zip((i['a'], i['b']), i['pick']):
        out += f'<h2>When to use: {sx.e(thing)}</h2>' + tp._list('ul', pick)
    out += f'<h2>Both together</h2><p>{sx.e(i["both"])}</p>'
    links = _links(ctx, i['links'])
    return out + _mistake(i) + '</section>' + ('<section class="more text"><h2>Free help for this</h2><ul>' + ''.join(f'<li>{x}</li>' for x in links) + '</ul></section>' if links else '')


def _mistake(i):
    import site_extras as sx
    return f'<h2>The usual mistake</h2><p><strong>{sx.e(i["mistake"][0])}.</strong> {sx.e(i["mistake"][1])}</p>'


def _ask(ctx, i):
    import site_extras as sx
    ways = json.dumps({k: [q, [list(a) for a in answers]] for k, (q, answers) in i['tree'].items()}, ensure_ascii=False).replace('<', '\\u003c')
    out = ('<section class="tool-box" id="ask" hidden aria-live="polite"><h2 id="q"></h2><div id="r"></div><div class="acts" id="o"></div></section>'
           f'<script type="application/json" id="ways">{ways}</script><section class="about-tool"><h2>All answers on one page</h2>')
    way = roads(i)
    for name, (take, why, links) in i['results'].items():
        found = _links(ctx, links)
        out += (f'<div id="a-{name}"><h3>{sx.e(take)}</h3><p>{sx.e(why)}</p>' + ('<p>Free: ' + ' · '.join(found) + '</p>' if found else '')
                + '<p><small>For: ' + sx.e('; or '.join(', '.join(w) for w in way[name])) + '</small></p></div>')
    return out + _mistake(i) + '</section>'


def near(ctx, item, count=3):
    """Three other pages of this shelf that are online: the same topic first."""
    import hashlib
    from template_pages import _words
    online, mine = plan.online(ctx), _words(item['title'] + ' ' + ' '.join(item['words']))
    rows = [(-2 * len(mine & _words(o['title'] + ' ' + ' '.join(o['words']))) - 3 * (o['topic'] == item['topic']), hashlib.sha256((item['slug'] + o['slug']).encode()).hexdigest(), o['slug'])
            for o in load() if o is not item and MAIN + '/' + o['slug'] in online]
    return [get(r[2]) for r in sorted(rows)[:count]]


def page(ctx, item):
    import site_extras as sx
    import template_pages as tp
    base, slug = ctx['base'], item['slug']
    key = f'{MAIN}/{slug}'
    url = f'{base}/{key}/'
    share = sx.copy_asset(ctx, f'{key}.jpg', f'{key}/share.jpg')
    if not share:
        raise sx.PageProblem(key, 'picture missing')
    body = f'<p class="lead">{sx.e((item["first"] + " " + item["second"]).strip())}</p>' + (_compare if item['kind'] == 'compare' else _ask)(ctx, item)
    others = near(ctx, item)
    if others:
        body += '<section class="more text"><h2>Not sure about something else?</h2><ul>' + ''.join(f'<li><a href="{sx.e(base)}/{MAIN}/{o["slug"]}/">{sx.e(o["title"])}</a></li>' for o in others) + '</ul></section>'
    model = tp.pick_pack(ctx['models'], item['words'], item['topic'])
    if model:
        body += sx.product_card(model, 'guide', slug, 'When you want a finished set')
    body += sx.faq_html(item['faq'])
    title = tp.titled(item['title'], *((': Difference and Example', ': The Difference', '') if item['kind'] == 'compare' else (' A Short Quiz', '') if item['title'].endswith('?') else (': A Short Quiz', '')))
    about = next(d for d in ((item['first'] + ' ' + item['second']).strip(), item['first']) if len(d) <= 155)
    work = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': item['title'], 'url': url, 'description': about, 'image': share, 'isAccessibleForFree': True}
    sx.write_page(ctx, key, title, about, body, [('Which one do I need?', f'{base}/{MAIN}/'), (item['title'], url)], share, (work, sx.faq_schema(item['faq'])),
                  script=RUN if item['kind'] == 'ask' else '')
    return url


def shelf(ctx, items):
    import site_extras as sx
    base = ctx['base']
    about = 'Short questions that end at one answer, and two things side by side with an example: budgets, charts, formulas, invoices, planners.'
    body = '<p class="lead">Two names that sound alike, or ten files and only one evening? Each page gives the answer in its first two lines, and then shows it with an example.</p>'
    for kind, name in (('ask', 'Answer two or three questions'), ('compare', 'Two things side by side')):
        rows = [i for i in items if i['kind'] == kind]
        if rows:
            body += f'<section class="shelf text"><h2>{name}</h2><ul>' + ''.join(f'<li><a href="{sx.e(base)}/{MAIN}/{i["slug"]}/">{sx.e(i["title"])}</a><br><small>{sx.e(i["first"])}</small></li>' for i in rows) + '</ul></section>'
    listed = {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n, 'name': i['title'], 'url': f'{base}/{MAIN}/{i["slug"]}/'} for n, i in enumerate(items, 1)]}
    return sx.write_page(ctx, MAIN, 'Which One Do I Need? Short Quizzes and Comparisons', about, body, [('Which one do I need?', f'{base}/{MAIN}/')],
                         sx.copy_asset(ctx, f'{MAIN}/{items[0]["slug"]}.jpg', f'{MAIN}/share.jpg'), (listed,))


def build_pages(ctx):
    online = plan.online(ctx)
    items = [i for i in load() if f'{MAIN}/{i["slug"]}' in online]
    if not items or MAIN in ctx['skip']:
        return []
    urls = [page(ctx, i) for i in items]
    return [shelf(ctx, items)] + urls


# ---- the picture -----------------------------------------------------------------------------------------------------------
def drawing(item, name=True):
    """The heart of the page as a picture: the table, or the first question with its answers."""
    import pin_factory
    color = '#' + COLORS[item['topic']]
    sheet = pin_factory.Sheet(1000, 1250 if name else 1000)
    if name:
        sheet.text(item['title'], 54, 'bold', color, gap=20)
        sheet.rule()
    if item['kind'] == 'compare':
        sheet.table(('', item['a'], item['b']), item['rows'], 36)
        sheet.y += 24
        sheet.text(item['first'], 36, 'semibold')
    else:
        question, answers = item['tree']['start']
        sheet.text(question, 46, 'semibold', gap=26)
        for answer, _target in answers:
            sheet.draw.rounded_rectangle((52, sheet.y, 948, sheet.y + 92), 18, outline=color, width=4)
            sheet.y += 22
            sheet.text(answer, 36, 'semibold', x=84, gap=44)
        sheet.text(item['first'], 36)
    return sheet.done()
