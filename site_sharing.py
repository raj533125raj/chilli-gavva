"""Share metadata and sitemap dates for the existing approved product artwork."""
import datetime as dt
import html
from html.parser import HTMLParser
from pathlib import Path
import re
import xml.etree.ElementTree as ET

NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


class Meta(HTMLParser):
    def __init__(self):
        super().__init__(); self.values = {}
    def handle_starttag(self, tag, attrs):
        if tag == 'meta':
            row = dict(attrs)
            self.values[row.get('property') or row.get('name')] = row.get('content', '')


def add(page, model):
    import landing_page
    url = model['url']
    description = landing_page.make_meta_description(model['description'], model['title'])
    values = {'og:title': model['title'], 'og:description': description,
              'og:url': url, 'og:image': url+'cover.png', 'twitter:card': 'summary_large_image',
              'twitter:title': model['title'], 'twitter:description': description,
              'twitter:image': url+'cover.png'}
    for key in values:
        page = re.sub(r'<meta\b(?=[^>]*(?:name|property)=["\']'+re.escape(key)+r'["\'])[^>]*>', '', page, flags=re.I)
    tags = ''.join('<meta '+('property' if key.startswith('og:') else 'name')+'="'+key+'" content="'
                   +html.escape(str(value), quote=True)+'">' for key, value in values.items())
    return page.replace('</head>', tags+'</head>', 1)


def page_problems(url, text):
    parser = Meta(); parser.feed(text)
    values = parser.values
    problems = [url+': '+key+' missing' for key in ('og:title', 'og:description', 'twitter:title', 'twitter:description')
                if not values.get(key)]
    for key, expected in (('og:url', url), ('og:image', url+'cover.png'),
                          ('twitter:image', url+'cover.png'), ('twitter:card', 'summary_large_image')):
        if values.get(key) != expected:
            problems.append(url+': '+key+' missing or wrong')
    return problems


def lastmod(page):
    return dt.datetime.fromtimestamp(Path(page).stat().st_mtime, dt.timezone.utc).isoformat(timespec='seconds')


def sitemap_problems(root):
    problems = []
    for row in root.findall(NS+'url'):
        url = row.findtext(NS+'loc') or ''
        if not re.search(r'/(?:listed|sample)-\d+/$', url):
            continue
        stamp = row.findtext(NS+'lastmod')
        try:
            dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))
        except ValueError:
            problems.append(url+': product lastmod missing or invalid')
    return problems


def local_problems(site, base):
    site = Path(site); problems = []
    if not (site/'404.html').is_file():
        problems.append('404.html missing')
    try:
        root = ET.parse(site/'sitemap.xml').getroot()
        locs = {r.text for r in root.iter(NS+'loc')}
        problems += sitemap_problems(root)
    except (OSError, ET.ParseError):
        locs = set()
    for folder in list(site.glob('listed-*'))+list(site.glob('sample-*')):
        page = folder/'index.html'
        if not page.is_file():
            continue
        text = page.read_text()
        if 'name="robots" content="noindex' in text:      # Y6: the small page of a product that rests stands in no sitemap
            continue
        url = base+'/'+folder.name+'/'
        if url not in locs:
            problems.append(url+': product missing from sitemap')
        problems += page_problems(url, text)
    return problems
