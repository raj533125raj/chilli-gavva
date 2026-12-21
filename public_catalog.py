"""Small public catalog made exclusively from checked, listed product models."""
import html
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import selltest_site

STYLE = '''body{font:17px/1.6 system-ui,sans-serif;margin:auto;max-width:70rem;padding:1.2rem;color:#193330;background:#f7faf8}h1,h2{line-height:1.2}a{color:#175749}nav{display:flex;gap:1rem;flex-wrap:wrap}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:1.2rem}article{padding:1rem;background:white;border:1px solid #d5e5dc;border-radius:12px}img{max-width:100%;height:auto;aspect-ratio:1;object-fit:contain}.button{display:inline-block;background:#175749;color:white;padding:.6rem 1rem;border-radius:6px}p{overflow-wrap:anywhere}footer{margin-top:2rem;padding-top:1rem;border-top:1px solid #d5e5dc;font-size:.9rem;color:#445}.trust-links a{margin-right:.3rem}'''


def page(title, description, url, body, image='', kind='website', extra='', base=None, db_path=None):
    e = lambda value: html.escape(str(value), quote=True)
    if base is None:
        import selltest_site as _ss
        base = _ss.base_url(db_path)
    home = str(base).rstrip('/')
    trust = ''
    try:
        import site_trust
        trust = site_trust.footer_links_html(home, db_path)
    except Exception:
        trust = ''
    result = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1">'
              '<title>' + e(title) + '</title><meta name="description" content="' + e(description) + '">'
              '<link rel="canonical" href="' + e(url) + '">'
              '<meta property="og:type" content="' + e(kind) + '">'
              '<meta property="og:title" content="' + e(title) + '">'
              '<meta property="og:description" content="' + e(description) + '">'
              '<meta property="og:url" content="' + e(url) + '">'
              + ('<meta property="og:image" content="' + e(image) + '">' if image else '')
              + '<meta name="twitter:card" content="summary_large_image">'
              + '<meta name="twitter:title" content="'+e(title)+'">'
              + '<meta name="twitter:description" content="'+e(description)+'">'
              + ('<meta name="twitter:image" content="'+e(image)+'">' if image else '')
              + extra + '<style>' + STYLE + '</style></head><body><header><nav>'
              '<a href="' + e(home) + '">Product packs</a>'
              '</nav></header><main><h1>' + e(title) + '</h1>' + body
              + '</main><footer><p>Digital downloads for personal use. Review the previews before choosing.</p>'
              + trust + '</footer></body></html>')
    try:
        channel = __import__('public_channel').html_link(db_path)
        if channel and channel not in result:
            result = result.replace('</main>', channel + '</main>', 1)
    except Exception:
        pass
    selltest_site.public_check(result)
    return result


def render(site, models, db_path=None, extra_urls=(), articles=()):
    def catalog_page(*args, **kwargs):
        result=page(*args, **kwargs)
        return result.replace('</main>', __import__('public_channel').html_link(db_path)+'</main>')
    site = Path(site)
    base = selltest_site.base_url(db_path)
    e = lambda value: html.escape(str(value), quote=True)
    groups = {}
    for model in models:
        niche = 'niche-' + re.sub(r'[^a-z0-9]+', '-', model['format'].lower()).strip('-')
        groups.setdefault(niche, []).append(model)
    def cards(items):
        return '<section class="cards">' + ''.join(
            '<article><a href="' + e(m['url']) + '"><img src="' + e(m['url'] + 'cover.png')
            + '" width="320" height="320" loading="lazy" alt="' + e(m['title']) + ' cover">'
            '<h2>' + e(m['title']) + '</h2></a><p>'
            + e(selltest_site.landing_page.make_meta_description(m['description'], m['title']))
            + '</p>'+('<p>'+e(m['launch'])+'</p>' if m.get('launch') else '')+'<a class="button" rel="noopener" href="' + e(m['link']) + '">'+('Get the free sample' if m['sample'] else 'View on Gumroad')+'</a></article>'
            for m in items) + '</section>'
    urls = [base + '/'] + [m['url'] for m in models]
    for slug, items in groups.items():
        title = items[0]['format'].replace('_', ' ').title() + ' packs'
        url = base + '/' + slug + '/'
        dest = selltest_site.safe_path(site, slug)
        dest.mkdir(exist_ok=True)
        (dest / 'index.html').write_text(catalog_page(title, 'Browse ' + title.lower() + ' and real previews.', url,
                                             cards(items), items[0]['url'] + 'cover.png', base=base, db_path=db_path))
        urls.append(url)
    for path in site.glob('niche-*'):
        if path.name not in groups:
            if path.is_symlink():raise ValueError('Public catalog symlink refused')
            if path.is_dir():shutil.rmtree(path)
            else:path.unlink()
    nav = '<nav>' + ''.join('<a href="' + e(base + '/' + slug + '/') + '">'
                           + e(items[0]['format'].replace('_', ' ').title()) + '</a>' for slug, items in groups.items()) + '</nav>'
    import google_verification
    verification = google_verification.metas(db_path)   # CUB-2: Google + Bing
    if verification:
        selltest_site.safe_path(site, 'google-site-verification.html').write_text(
            page('Site verification', 'Google site ownership verification.', base + '/google-site-verification.html', '', extra=verification))
    guides = [m for m in models if m.get('blog')]
    guide_html = ('<h2>How-to guides</h2><ul>' + ''.join('<li><a href="' + e(m['blog']) + '">How to use ' + e(m['title'])
                  + '</a></li>' for m in guides) + '</ul>') if guides else ''
    if articles:   # CUC-2: owner-approved how-to articles
        guide_html += '<h2>Articles</h2><ul>' + ''.join('<li><a href="' + e(url) + '">' + e(title) + '</a></li>'
                                                        for url, title in articles) + '</ul>'
    import shop_front   # CVF-1: free samples first, then bundles, then Budget / Planners / Freelancer / Job search
    import site_launch   # W6-G-1: owner-cleared home intro (empty until the import keeps the home section)
    import site_trust
    intro = site_launch.home_html(site_trust._gumroad_profile(db_path), None)
    body = intro + shop_front.home_body(models, cards, db_path) + ('<h2>By format</h2>' + nav if groups else '') + guide_html
    selltest_site.safe_path(site, 'index.html').write_text(catalog_page(
        'Digital product packs', 'Browse listed templates, planners and digital downloads.', base + '/', body,
        models[0]['url'] + 'cover.png' if models else '', extra=verification, base=base, db_path=db_path))
    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    profile = site_trust._gumroad_profile(db_path) or base+'/'
    selltest_site.safe_path(site, '404.html').write_text(catalog_page(
        'Page unavailable', 'This page is unavailable. Browse the current product packs.', base+'/404.html',
        '<p>The link may have changed. You can browse the current packs in our store.</p>'
        '<p><a class="button" href="'+e(profile)+'">Browse the store</a></p>', base=base, db_path=db_path))
    ET.register_namespace('', namespace)
    root = ET.Element('{' + namespace + '}urlset')
    urls += [u for u in extra_urls if u not in urls]
    for url in urls:
        entry = ET.SubElement(root, '{' + namespace + '}url')
        ET.SubElement(entry, '{' + namespace + '}loc').text = url
        if url.startswith(base+'/') and re.search(r'/(?:listed|sample)-\d+/$', url):
            import site_sharing
            rel = url[len(base)+1:]
            page_path = selltest_site.safe_path(site, rel)/'index.html'
            if page_path.is_file():
                ET.SubElement(entry, '{'+namespace+'}lastmod').text = site_sharing.lastmod(page_path)
    ET.ElementTree(root).write(selltest_site.safe_path(site, 'sitemap.xml'), encoding='utf-8', xml_declaration=True)
    selltest_site.safe_path(site, 'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: ' + base + '/sitemap.xml\n')
    return set(groups) | {'index.html', '404.html', 'sitemap.xml', 'robots.txt', 'google-site-verification.html'}


def product_meta(model):
    e = lambda value: html.escape(str(value), quote=True)
    return ('<meta property="og:type" content="product">'
            '<meta property="product:availability" content="in stock">'
            '<meta property="product:retailer_item_id" content="' + e(model['pack_id']) + '">')
