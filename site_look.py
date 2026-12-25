"""The shop look of the public site (job T4), switched by the owner: /sitelook on|off, default OFF.

One small inline style for every page, a header with the shop name and a menu, a footer. apply() runs after all pages
are written, so the page makers of the other jobs stay as they are: it changes the finished files only.
OFF = the pages stay exactly as they were made.
"""
import hashlib
import html
import re
import shutil
from pathlib import Path

import gumroad_autolist as auto
import selltest_site

KEY = 'site_look_on'
CARD_MAX = 120 * 1024      # a card picture is never heavier than this
SIZES = {'card': (640, 360), 'hero': (960, 540)}
HOME_TITLE = 'Chilli Gavva: Budget Sheets, Planners and Free Tools'
HOME_TEXT = 'Spreadsheets and printables for money, job search, study and small business. Free tools and pages to try first.'
HOME_H1 = 'Simple sheets and printables for money, work and planning'
MENU = (('budget', 'Money'), ('job-search', 'Job search'), ('small-business', 'Small business'), ('students', 'Students'),
        ('planners-2027', 'Planners'), ('templates', 'Free templates'), ('tools', 'Free tools'), ('printables', 'Free printables'), ('apps', 'Free apps'), ('guides', 'Guides'))

# Styles the extra pages need in both looks (forms, results, tables, print).
PARTS_CSS = '''.sheet{display:grid;gap:1.6rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));margin:1rem 0}.sheet>img{width:100%;height:auto;max-width:480px;box-shadow:0 6px 24px #1d2b2a22}.sheet .acts{display:flex;flex-wrap:wrap;gap:.7rem}.sheet a.second{background:#fff;color:#175749;border:1px solid #175749}.crumbs{font-size:.9rem;margin:.4rem 0 1rem}.tool-box,.result,.one-pack{background:#fff;border:1px solid #dfe5df;border-radius:14px;padding:1rem;margin:1rem 0}.fields{display:grid;gap:.9rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr))}.tool-box label,.tool-box legend{display:block;font-weight:600}.tool-box input,.tool-box select,.tool-box textarea{font:inherit;width:100%;box-sizing:border-box;margin-top:.3rem;padding:.6rem;border:1px solid #7d8c86;border-radius:8px;background:#fff;color:#1d2b2a;min-height:44px;font-weight:400}.tool-box input[type=checkbox]{width:22px;min-height:22px;margin:0 .5rem 0 0;vertical-align:middle}.tool-box textarea{min-height:9rem}.tool-box fieldset{border:0;padding:0;margin:0 0 1rem;min-width:0}.days label{display:inline-flex;align-items:center;margin:.3rem 1rem .3rem 0;font-weight:400}.scroll{overflow-x:auto}.tool-box table,.result table{border-collapse:collapse;width:100%}.tool-box th,.result th{text-align:left;font-size:.9rem}.tool-box td{padding:.15rem .25rem .15rem 0;min-width:88px}.result td,.result th{border:1px solid #cfd8d2;padding:.45rem .55rem}button,.button{display:inline-flex;align-items:center;box-sizing:border-box;font:inherit;font-weight:600;min-height:44px;cursor:pointer;border-radius:8px;border:0;background:#175749;color:#fff;padding:.6rem 1.1rem}.acts{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0 0}button.second{background:#fff;color:#175749;border:1px solid #175749}.big{font-size:1.7rem;font-weight:700;margin:.1rem 0}.result p{margin:.4rem 0}.pre{white-space:pre-wrap}.pack-row{display:grid;gap:1rem;grid-template-columns:minmax(0,300px) minmax(0,1fr);border:0;padding:0}.pack-row img{aspect-ratio:16/9;width:100%}.pack-row h3{margin:.1rem 0}@media(max-width:560px){.pack-row{grid-template-columns:1fr}}:focus-visible{outline:3px solid #b4531f;outline-offset:2px}.cards article[hidden],.shelf[hidden]{display:none}.formula{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef4f0;border-radius:10px;padding:.8rem 1rem;font:15px/1.5 ui-monospace,Menlo,Consolas,monospace;margin:.6rem 0}.grid table{width:auto;min-width:min(100%,420px)}.grid th{background:#e6eae7;text-align:center;color:#43524e;font-weight:600}.grid td{white-space:nowrap}.grid td b{white-space:normal}@media(max-width:560px){.grid{padding:.4rem}.grid td,.grid th{padding:.35rem .24rem;font-size:.84rem}}.slide{display:none}@media(max-width:480px){.slide{display:block;font-size:.88rem;margin:-.5rem 0 .8rem}}.grid td.f{background:#fff6dc}.grid td.n{text-align:right;font-variant-numeric:tabular-nums}.copy{display:flex;align-items:center;gap:.8rem;margin:.4rem 0}[data-copy][hidden]{display:none}.sheet .shot{border:1px solid #dfe5df;border-radius:8px;width:100%;height:auto;align-self:start}.lead{font-size:1.1rem;margin-top:0}.cal td{height:4.2rem;vertical-align:top;width:14.28%}@media print{header,footer,nav,.tool-box,.one-pack,.no-print,.faq,.acts,.about-tool,.next,.sticky{display:none!important}.result{border:0;padding:0}body{background:#fff}h1{font-size:1.4rem}}'''

LOOK_CSS = '''*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1d2b2a;background:#fbfaf6;overflow-wrap:break-word}a{color:#175749}img{max-width:100%;height:auto;display:block}h1,h2,h3{line-height:1.2;text-wrap:balance}h1{font-size:clamp(1.65rem,4.5vw,2.5rem);margin:.4rem 0 .8rem}h2{font-size:clamp(1.25rem,3vw,1.6rem);margin:0 0 .8rem}main,.bar,.foot{max-width:1120px;margin:0 auto;padding-left:16px;padding-right:16px}main{padding-top:.6rem;padding-bottom:3rem}main>section{margin:2.2rem 0}main>p,main>ul,main>ol,main>h2,main>h3,.about-tool,.faq,.text{max-width:44rem}main>h2{margin-top:2rem}li{margin:.35rem 0}.site-head{background:#fff;border-bottom:1px solid #e4e6df}.bar{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:60px}.brand{font-weight:800;font-size:1.2rem;color:#1d2b2a;text-decoration:none;white-space:nowrap}.brand:after{content:"";display:inline-block;width:.5rem;height:.5rem;border-radius:50%;background:#c4472b;margin-left:.2rem}.menu a{color:#1d2b2a;text-decoration:none;padding:.65rem .1rem;font-size:.97rem;display:inline-block}.menu a:hover,.menu a[aria-current]{color:#175749;text-decoration:underline;text-underline-offset:.3rem}.wide{display:flex;gap:1.15rem;flex-wrap:wrap}.small{display:none}.small summary{cursor:pointer;list-style:none;font-weight:600;border:1px solid #9fb0a8;border-radius:8px;padding:.5rem .9rem;min-height:44px;display:flex;align-items:center}.small summary::-webkit-details-marker{display:none}.small nav{position:absolute;z-index:5;right:12px;left:12px;background:#fff;border:1px solid #cfd8d2;border-radius:12px;box-shadow:0 10px 30px #1d2b2a2e;padding:.4rem 1rem;display:grid}.small nav a{padding:.7rem 0;border-bottom:1px solid #eceee8}.small nav a:last-child{border:0}@media(max-width:900px){.wide{display:none}.small{display:block}}.site-foot{background:#1d2b2a;color:#e8eee9;font-size:.95rem}.foot{padding-top:1.6rem;padding-bottom:2rem}.site-foot a{color:#fff;display:inline-block;padding:.35rem 0}.trust-links{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;font-size:inherit}.hero{background:#e6efe9;border-radius:20px;padding:clamp(1.2rem,4vw,2.6rem);margin:1rem 0 2rem!important}.hero h1{max-width:22ch;margin-top:0}.hero p{max-width:38rem;margin:.2rem 0 1.1rem}.hero .acts{margin:0}.button{text-decoration:none}.button:hover,button:hover{background:#0f4035}.button.second{background:#fff;color:#175749;border:1px solid #175749}.button.second:hover,button.second:hover{background:#eef4f0}.cards{display:grid;gap:1.2rem;grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr))}.cards article{background:#fff;border:1px solid #e4e6df;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}.cards article>a{text-decoration:none;color:inherit;display:block}.cards img{width:100%;aspect-ratio:16/9;object-fit:cover;background:#eef1ec}.tiles img{aspect-ratio:1200/630}.cards h2,.cards h3{font-size:1.06rem;margin:.8rem 1rem .3rem;line-height:1.3}.cards article>a:hover h2,.cards article>a:hover h3{color:#175749;text-decoration:underline}.cards p{margin:0 1rem .9rem;font-size:.95rem;color:#43524e}.cards .button{margin:auto 1rem 1rem;align-self:flex-start;color:#fff}.cards p .button{margin:.2rem 0 0}.cards p:has(.button){margin-top:auto}#start-2027 .cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));margin-bottom:1.2rem}.row{display:flex;flex-wrap:wrap;gap:0 1.2rem;margin:0!important}.row>section{margin:0 0 2.2rem;flex:0 1 auto;min-width:0}.row .cards{grid-template-columns:repeat(var(--n),minmax(0,254px))}@media(max-width:640px){.row>section{flex:1 1 100%}.row .cards{grid-template-columns:1fr}}.hero{display:grid;gap:1.5rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));align-items:center}.chips{display:flex;flex-wrap:wrap;gap:.6rem}.chips a{background:#fff;color:#1d2b2a;text-decoration:none;font-weight:600;border-radius:999px;padding:.6rem 1.1rem;border:1px solid #c5d5cc}.chips a:hover{border-color:#175749;color:#175749}.shelf-head{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;flex-wrap:wrap}.product{display:grid;gap:clamp(1rem,3vw,2.4rem);grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);align-items:center;margin-top:.8rem!important}.product img{border-radius:14px;border:1px solid #e4e6df;width:100%;aspect-ratio:16/9;object-fit:cover}.product h1{font-size:clamp(1.45rem,3.4vw,2.1rem);margin:0 0 .6rem}.points{list-style:none;padding:0;margin:0 0 1rem}.points li{padding-left:1.5rem;position:relative;margin:.25rem 0}.points li:before{content:"";position:absolute;left:.1rem;top:.62em;width:.6rem;height:.6rem;border-radius:3px;background:#175749}.product .button{font-size:1.08rem;padding:.75rem 1.5rem}.note{font-size:.93rem;color:#43524e;margin:.6rem 0 0}.gallery{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}.gallery img{border:1px solid #e4e6df;border-radius:12px;width:100%}.steps{counter-reset:s;list-style:none;padding:0;display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));max-width:none}.steps li{counter-increment:s;background:#fff;border:1px solid #e4e6df;border-radius:14px;padding:1rem;margin:0}.steps li:before{content:counter(s);display:block;font-weight:800;color:#c4472b;font-size:1.3rem}.two{display:grid;gap:2rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr))}.faq h3{font-size:1.05rem;margin:1.1rem 0 .2rem}.faq p{margin:0}.links{columns:2 300px;padding-left:1.1rem}@media(max-width:760px){.product{grid-template-columns:1fr;gap:.9rem}main{padding-top:.2rem}.crumbs{display:none}}@media print{.site-head,.site-foot{display:none!important}}'''
STYLE = LOOK_CSS + PARTS_CSS


def is_on(db_path=None):
    return auto.get(KEY, False, db_path) is True


def set_on(on, db_path=None):
    auto.put(KEY, bool(on), db_path)
    return is_on(db_path)


def e(value):
    return html.escape(str(value), quote=True)


# ---- small pictures -----------------------------------------------------------------------------------
def small_picture(source, target, size, products=None):
    """A light JPEG of a PNG (at most CARD_MAX). The finished file is kept in products/site-cards, so publish.yml,
    which has no Pillow, copies it from there. Returns True when target was written."""
    source, target = Path(source), Path(target)
    if not source.is_file():
        return False
    name = hashlib.sha256(source.read_bytes()).hexdigest()[:24] + f'-{size[0]}x{size[1]}.jpg'
    store = selltest_site.safe_path(products, 'site-cards') if products else None
    kept = store / name if store else None
    if kept and kept.is_file():
        shutil.copyfile(kept, target)
        return True
    if not selltest_site.landing_page.HAS_PILLOW:
        return False
    from PIL import Image, ImageOps
    try:
        with Image.open(source) as opened:
            image = ImageOps.pad(opened.convert('RGB'), size, Image.Resampling.LANCZOS, color='#eef1ec')
    except OSError:
        return False
    for quality in (86, 78, 68, 55, 40, 28):
        image.save(target, 'JPEG', quality=quality, optimize=True, progressive=True)
        if target.stat().st_size <= CARD_MAX:
            break
    if store:
        store.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, kept)
    return True


def pictures(site, model, products=None):
    """{'card': url, 'hero': url, 'previews': [url]} of one product, light files when they can be made."""
    folder = selltest_site.safe_path(site, f"listed-{model['pack_id']}")
    out = {'previews': []}
    for name, size in SIZES.items():
        ok = small_picture(folder / 'cover.png', folder / (name + '.jpg'), size, products)
        out[name] = model['url'] + (name + '.jpg' if ok else 'cover.png')
    seen = set()
    for path in sorted(folder.glob('preview*.png'))[:3]:
        mark = hashlib.sha256(path.read_bytes()).digest()
        if mark in seen:   # some packs repeat a page: show it once
            continue
        seen.add(mark)
        small = folder / ('page-' + re.sub(r'\D', '', path.stem) + '.jpg')
        ok = small_picture(path, small, SIZES['hero'], products)
        out['previews'].append(model['url'] + (small.name if ok else path.name))
    return out


# ---- header, footer, any page ---------------------------------------------------------------------------
def header_html(site, base, here=''):
    links = [(base + '/' + slug + '/', name, slug) for slug, name in MENU if (Path(site) / slug / 'index.html').is_file()]
    menu = ''.join('<a href="' + e(u) + '"' + (' aria-current="page"' if slug == here else '') + '>' + e(n) + '</a>' for u, n, slug in links)
    return ('<header class="site-head"><div class="bar"><a class="brand" href="' + e(base + '/') + '">Chilli Gavva</a>'
            + ('<nav class="menu wide" aria-label="Shop">' + menu + '</nav><details class="menu small"><summary>Menu</summary>'
               '<nav aria-label="Shop menu">' + menu + '</nav></details>' if menu else '') + '</div></header>')


def footer_html(base, db_path=None):
    import site_trust
    profile = site_trust._gumroad_profile(db_path)
    return ('<footer class="site-foot"><div class="foot"><p><strong>Chilli Gavva</strong><br>Digital files for personal use. '
            'Nothing is shipped. The files are for record keeping and planning, not financial, tax or legal advice.</p>'
            + ('<p><a rel="noopener" href="' + e(profile) + '">Open the store</a></p>' if profile else '')
            + site_trust.footer_links_html(base, db_path).replace(' · ', '') + '</div></footer>')


def reskin(text, site, base, db_path=None, here=''):
    """The new style, header and footer on one finished page. Its title, text, schema and links stay."""
    text = re.sub(r'<style>.*?</style>', '', text, flags=re.S)
    text = text.replace('</head>', '<style>' + STYLE + '</style></head>', 1)
    head = header_html(site, base, here)
    if re.search(r'<body[^>]*><header>.*?</header>', text, re.S):
        text = re.sub(r'(<body[^>]*>)<header>.*?</header>', lambda m: m.group(1) + head, text, count=1, flags=re.S)
    else:
        text = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + head, text, count=1)
    start = text.rfind('<footer')
    if start >= 0:
        end = text.index('</footer>', start) + len('</footer>')
        text = text[:start] + footer_html(base, db_path) + text[end:]
    return text


def set_head(text, title, description):
    """The same title and description in <title>, description, Open Graph and Twitter tags."""
    text = re.sub(r'<title>.*?</title>', lambda m: '<title>' + e(title) + '</title>', text, count=1, flags=re.S)
    for key, value in (('og:title', title), ('twitter:title', title), ('og:description', description),
                       ('twitter:description', description), ('description', description)):
        text = re.sub(r'(<meta (?:name|property)="' + re.escape(key) + r'" content=")[^"]*(")',
                      lambda m: m.group(1) + e(value) + m.group(2), text, count=1)
    return text


# ---- cards, shelves, home -------------------------------------------------------------------------------
def card(model, pics):
    from landing_page import pack_facts
    return ('<article><a href="' + e(model['url']) + '"><img src="' + e(pics['card']) + '" width="640" height="360" loading="lazy" alt="'
            + e(model['title'] + ' cover') + '"><h3>' + e(model['title']) + '</h3></a><p>' + e('. '.join(pack_facts(model)['lines'][:2]))
            + '.</p>' + ('<p><a href="' + e(model['sample_page']) + '">Free sample</a></p>' if model.get('sample_page') else '')
            + ('<p>' + e(model['launch']) + '</p>' if model.get('launch') else '') + '</article>')


def cards(models, pics):
    return '<section class="cards">' + ''.join(card(m, pics[m['pack_id']]) for m in models) + '</section>'


def shelves(models):
    """[(name, slug, [models])]: every product exactly once, in the order of the menu."""
    import site_extras
    groups = {}
    for model in models:
        topic = site_extras.model_topic(model)
        groups.setdefault('budget' if topic == 'debt-payoff' else topic, []).append(model)
    order = ['budget', 'job-search', 'small-business', 'students', 'planners-2027', '']
    return [(site_extras.TOPICS[s][0] if s else 'More packs', s, groups[s]) for s in order if s in groups]


def shelf_head(name, url='', more=''):
    return '<div class="shelf-head"><h2>' + e(name) + '</h2>' + ('<a href="' + e(url) + '">' + e(more) + '</a>' if url else '') + '</div>'


def free_shelf(site, base, shown=()):
    """Free things first: up to four templates, answers, printables and tools with their own pictures."""
    import json
    path = Path(site) / 'share_items.json'
    items = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else []
    out = ''
    for kind, name, folder in (('template', 'Free templates', 'templates'), ('answer', 'Spreadsheet help', 'spreadsheet-help'), ('printable', 'Free printables', 'printables'), ('tool', 'Free tools', 'tools')):
        rows = [i for i in items if i['kind'] == kind]
        first = [i for i in rows if i['link'] not in shown][:4]   # shown: already in the Start 2027 block
        if first:
            import site_extras
            out += ('<section id="free-' + folder + '">' + shelf_head(name, base + '/' + folder + '/', f'See all {len(rows)}')
                    + site_extras.tiles([(i['link'], i['title'], i['line'], i['picture']) for i in first]).replace('<h2>', '<h3>').replace('</h2>', '</h3>')
                    + '</section>')
    return out


def topic_chips(site, base):
    links = [(base + '/' + slug + '/', name) for slug, name in MENU
             if slug not in ('tools', 'apps', 'guides') and (Path(site) / slug / 'index.html').is_file()]
    return ('<nav class="chips" aria-label="Topics">' + ''.join('<a href="' + e(u) + '">' + e(n) + '</a>' for u, n in links) + '</nav>') if links else ''


def home_body(site, models, base, pics, db_path=None):
    import shop_front
    import utm
    import site_extras
    profile_link = '<a class="button second" href="#packs">See the packs</a>' if models else ''
    start = site_extras.new_year(site, models, base, db_path)   # T4-L: 26 Dec to 15 Jan
    top = start[1] if start else []
    free = free_shelf(site, base, {row[0] for row in start[0]} if start else ())
    out = ('<section class="hero"><div><h1>' + e(HOME_H1) + '</h1><p>Every pack shows its real pages before you choose. '
           'The tools and printables below are free, with no sign-up.</p><div class="acts">'
           + ('<a class="button" href="' + e(base + '/tools/') + '">Try the free tools</a>' if free else '') + profile_link + '</div></div>' + topic_chips(site, base) + '</section>')
    if start:
        out += ('<section id="start-2027">' + shelf_head(start[2]) + site_extras.tiles(start[0]).replace('<section class="cards tiles">', '<div class="cards tiles">').replace(
            '</section>', '</div>').replace('<h2>', '<h3>').replace('</h2>', '</h3>') + cards(top, pics).replace('<section', '<div').replace('</section>', '</div>') + '</section>')
    out += free
    found = shop_front.bundles(db_path)
    first, small = True, ''
    for name, slug, group in shelves([m for m in models if m not in top]):   # no product twice
        page = Path(site) / slug / 'index.html' if slug else None
        shelf = ('<section' + (' id="packs"' if first else '') + (f' style="--n:{len(group)}"' if len(group) < 3 else '') + '>'
                 + shelf_head(name, base + '/' + slug + '/' if page and page.is_file() else '', 'More')
                 + cards(group, pics) + '</section>')
        first = False
        if len(group) < 3:
            small += shelf
        else:
            out += shelf
    if small:
        out += '<section class="row">' + small + '</section>'
    if found:
        out += ('<section id="bundles">' + shelf_head('Bundles') + '<ul class="links">' + ''.join(
            '<li><a rel="noopener" href="' + e(utm.tag(url, 'site')) + '">' + e(title) + '</a></li>' for title, url in found) + '</ul></section>')
    guides = site_extras._links(site, 'blog', base, site_extras._page_title)
    if guides:
        hub = base + '/guides/' if (Path(site) / 'guides' / 'index.html').is_file() else ''
        out += ('<section id="guides">' + shelf_head('Guides', hub, f'See all {len(guides)}') + '<ul class="links">' + ''.join(
            '<li><a href="' + e(u) + '">' + e(t) + '</a></li>' for u, t in guides[:8]) + '</ul></section>')
    return out


# ---- product page ---------------------------------------------------------------------------------------
WHO = {
    'budget': ('People who want to write income, bills and spending in one place.', 'It does not connect to a bank and gives no money advice.'),
    'debt-payoff': ('People who want every debt, payment and balance in one list.', 'It does not promise a payoff date and gives no money advice.'),
    'job-search': ('People who are applying for jobs and want their papers and applications in order.', 'It does not promise an interview or a job.'),
    'small-business': ('Freelancers and small shops that keep their own records.', 'It is not accounting software and gives no tax advice.'),
    'students': ('Students who want to plan study time and school costs.', 'It does not replace the dates of your school.'),
    'planners-2027': ('People who like to plan on paper or in a PDF.', 'It does not send reminders.'),
    '': ('People who want a ready file instead of a blank page.', 'It is a file, not an app or a service.'),
}


def product_body(model, models, pics, base, old, db_path=None):
    """The whole <main> of a product page. `old` = the finished page: links other jobs added to it are kept."""
    import site_extras
    from landing_page import pack_facts
    facts, mine = pack_facts(model), pics[model['pack_id']]
    topic = site_extras.model_topic(model)
    buy = ('<a class="button" rel="noopener" href="' + e(model['link']) + '">' + ('Get the free sample' if model.get('sample') else 'Get it on Gumroad') + '</a>') if model.get('link') else ''
    full = ('<p class="note"><a rel="noopener" href="' + e(model['full_link']) + '">Full version on Gumroad</a></p>') if model.get('full_link') else ''
    out = ('<section class="product"><img src="' + e(mine['hero']) + '" width="960" height="540" fetchpriority="high" alt="' + e(model['title'] + ' cover')
           + '"><div><h1>' + e(model['title']) + '</h1><ul class="points">' + ''.join('<li>' + e(line) + '</li>' for line in facts['lines'])
           + '</ul>' + buy + full + ('<p class="note">' + e(model['launch']) + '</p>' if model.get('launch') else '') + '</div></section>')
    if mine['previews']:
        out += '<section><h2>Look inside</h2><div class="gallery">' + ''.join(
            '<img src="' + e(u) + '" width="960" height="540" loading="lazy" alt="' + e(f"{model['title']} real page {n}") + '">'
            for n, u in enumerate(mine['previews'], 1)) + '</div></section>'
    out += '<section class="two"><div><h2>What is inside</h2><ul>' + ''.join('<li>' + e(i) + '</li>' for i in facts['inside']) + '</ul></div>'
    out += '<div><h2>Who it is for</h2><p>' + e(WHO[topic][0]) + '</p><p>' + e(WHO[topic][1]) + '</p></div></section>'
    out += ('<section><h2>How it works</h2><ol class="steps"><li>Get the download on Gumroad and unzip it.</li><li>Open the read-me file first. It names every file.</li><li>'
            + e(facts['third_step']) + '</li></ol></section>')
    if facts['about']:
        out += '<section class="text"><h2>About this pack</h2>' + ''.join('<p>' + e(p) + '</p>' for p in facts['about']) + '</section>'
    if facts['how']:
        out += '<section class="text"><h2>First steps in the file</h2><ol>' + ''.join('<li>' + e(s) + '</li>' for s in facts['how']) + '</ol></section>'
    out += '<section class="faq"><h2>Questions</h2>' + ''.join(
        '<article class="faq-item"><h3 class="faq-question">' + e(q) + '</h3><p>' + e(a) + '</p></article>' for q, a in model['faq']) + '</section>'
    out += ''.join(re.findall(r'<section class="guides">.*?</section>', old, re.S))
    kept = [p for p in re.findall(r'<p><a href="[^"]+">[^<]*</a></p>', old) if '>Also in a bundle: ' in p or 'step-by-step guide)<' in p]
    if kept:
        out += '<section class="text">' + ''.join(kept) + '</section>'
    others = [m for m in models if m is not model and site_extras.model_topic(m) == topic]
    others += [m for m in models if m is not model and m not in others]
    if others:
        out += '<section>' + shelf_head('More packs') + cards(others[:2], pics) + '</section>'
    return out


def apply(site, models, base, db_path=None, products=None):
    """Give every page of the finished site the shop look. Returns the number of pages."""
    site, base = Path(site), base.rstrip('/')
    pics = {m['pack_id']: pictures(site, m, products) for m in models}
    by_slug = {f"listed-{m['pack_id']}": m for m in models}
    count = 0
    for path in sorted(site.rglob('*.html')):
        rel = path.relative_to(site)
        text = path.read_text(encoding='utf-8')
        if '<body' not in text or rel.name == 'google-site-verification.html':
            continue
        top = rel.parts[0]
        if top in by_slug and len(rel.parts) == 2:
            model = by_slug[top]
            crumb = re.search(r'<body[^>]*>(<nav aria-label="Site">.*?</nav>)', text, re.S)
            channel = __import__('public_channel').html_link(db_path)
            body = ('<body><main>' + (crumb.group(1).replace('<nav ', '<nav class="crumbs" ', 1) if crumb else '')
                    + product_body(model, models, pics, base, text, db_path) + (channel or '') + '</main><footer></footer></body></html>')
            text = text[:text.index('<body')] + body
        elif rel.as_posix() == 'index.html':
            channel = __import__('public_channel').html_link(db_path)
            text = set_head(text, HOME_TITLE, HOME_TEXT)
            text = re.sub(r'<main>.*</main>', lambda m: '<main>' + home_body(site, models, base, pics, db_path) + (channel or '') + '</main>', text, flags=re.S)
        elif top.startswith('niche-'):
            inside = [m for m in models if 'href="' + e(m['url']) + '"' in text]
            text = re.sub(r'<section class="cards">.*</section>', lambda m: cards(inside, pics), text, flags=re.S)
        else:   # pictures of products on every other page: the light card file
            for model in models:
                light = '<img src="' + e(pics[model['pack_id']]['card']) + '" width="640" height="360"'
                text = re.sub(r'<img src="' + re.escape(e(model['url'] + 'cover.png')) + r'" width="\d+" height="\d+"', lambda m: light, text)
        text = reskin(text, site, base, db_path, top if len(rel.parts) > 1 else '')
        selltest_site.public_check(text)
        path.write_text(text, encoding='utf-8')
        count += 1
    return count
