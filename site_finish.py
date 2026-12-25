"""Last step of the public site (job T4, paths H, I and K): search details on every page and the finished sitemap.

  finish(site, base, db)    title/description length, breadcrumb and share picture where a page has none, then the sitemap
  sitemap(site, base, db)   every address with the day its content last changed, and its pictures
  problems(site, base)      what is missing (used by site_seo.check_site): empty list = good
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import selltest_site

TITLE_MAX, TEXT_MAX = 60, 155
SITE_MAX = 200 * 1024 * 1024
DATES_KEY = 'site_page_dates'
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
IMAGE_NS = 'http://www.google.com/schemas/sitemap-image/1.1'
SHOP_PICTURE = 'share-shop.jpg'   # for the help pages, which have no picture of their own
MAX_PICTURES = 6
_scripts = {}


def e(value):
    return html.escape(str(value), quote=True)


def short(text, limit):
    """The text when it fits; else it ends at a sentence, a comma or a whole word, never with dots."""
    text = ' '.join(str(text).split())
    if len(text) <= limit:
        return text
    part = text[:limit + 1]
    for rx, least in ((r'.*[.!?](?=\s)', 0.5), (r'.*(?=,\s| [-–|:] )', 0.5), (r'.*(?=\s)', 0)):
        found = re.match(rx, part, re.S)
        if found and len(found.group(0)) >= limit * least and found.group(0).strip():
            out = found.group(0).strip().rstrip(',;:-–| ')
            return re.sub(r'\s+(?:and|or|with|for|the|a|an|of|to|in|by|from)$', '', out, flags=re.I)
    return text[:limit]


def _meta(text, name):
    found = re.search(r'<meta (?:name|property)="' + re.escape(name) + r'" content="([^"]*)"', text)
    return html.unescape(found.group(1)) if found else ''


def _title(text):
    found = re.search(r'<title>(.*?)</title>', text, re.S)
    return html.unescape(found.group(1)).strip() if found else ''


def finish_page(text, rel, base, picture=''):
    """One page (rel = its address inside the site) with every search detail."""
    title, about = _title(text), _meta(text, 'description')
    new_title, new_about = short(title, TITLE_MAX), short(about, TEXT_MAX)
    if title and new_title != title:
        text = re.sub(r'<title>.*?</title>', lambda m: '<title>' + e(new_title) + '</title>', text, count=1, flags=re.S)
        text = text.replace('property="og:title" content="' + e(title) + '"', 'property="og:title" content="' + e(new_title) + '"')
    if about and new_about != about:
        for name in ('name="description"', 'property="og:description"'):
            text = text.replace(name + ' content="' + e(about) + '"', name + ' content="' + e(new_about) + '"')
    extra = ''
    if rel and rel != '404.html' and 'BreadcrumbList' not in text:
        import site_extras
        extra += site_extras.ld(site_extras.crumbs(base, [(new_title, base + '/' + rel)])[1])
    if picture and not _meta(text, 'og:image'):
        extra += '<meta property="og:image" content="' + e(picture) + '"><meta property="og:image:alt" content="Chilli Gavva shop">'
    return text.replace('</head>', extra + '</head>', 1) if extra else text


def finish(site, base, db_path=None, today=None):
    site, base = Path(site), base.rstrip('/')
    import site_extras
    picture = site_extras.copy_asset({'site': site, 'base': base}, 'share/shop.jpg', SHOP_PICTURE)
    for path in sorted(site.rglob('*.html')):
        text = path.read_text(encoding='utf-8')
        # A page without a canonical link is an owner-approved text from site_builder: it stays exactly as approved.
        if 'rel="canonical"' not in text or path.name == 'google-site-verification.html':
            continue
        rel = path.relative_to(site).as_posix()
        new = finish_page(text, rel[:-len('index.html')] if rel.endswith('index.html') else rel, base, picture)
        if new != text:
            selltest_site.public_check(new)
            path.write_text(new, encoding='utf-8')
    return sitemap(site, base, db_path, today)


def _day(page, rel, known, today):
    """The day the page's words last changed. The digest leaves out the style and the "What next?" and "More free files" lists, so a new colour or neighbour is no new content."""
    text = re.sub(r'<style>.*?</style>|<section class="(?:next|more text)">.*?</section>', '', page.read_text(encoding='utf-8'), flags=re.S)
    mark = hashlib.sha256(text.encode()).hexdigest()[:16]
    old = known.get(rel)
    return [mark, old[1] if old and old[0] == mark else today]


def page_pictures(text, base):
    """Pictures of this page that are on our site: the share picture first, no doubles."""
    found = [_meta(text, 'og:image')] + [html.unescape(s) for s in re.findall(r'<img [^>]*?src="([^"]+)"', text)]
    return [u for u in dict.fromkeys(found) if u.startswith(base + '/')][:MAX_PICTURES]


def sitemap(site, base, db_path=None, today=None):
    """Adds the day and the pictures to every address of the sitemap that is already there. Returns the number."""
    import gumroad_autolist as auto
    site, base = Path(site), base.rstrip('/')
    target = selltest_site.safe_path(site, 'sitemap.xml')
    if not target.is_file():
        return 0
    today = today or auto.local_day(None)
    known = auto.get(DATES_KEY, {}, db_path) or {}
    ET.register_namespace('', NS)
    ET.register_namespace('image', IMAGE_NS)
    root, days, seen = ET.parse(target).getroot(), {}, set()
    for entry in list(root):
        url = entry.findtext('{' + NS + '}loc') or ''
        rel = url[len(base) + 1:]
        page = site / rel / 'index.html' if not rel or rel.endswith('/') else site / rel
        if url in seen:
            root.remove(entry)
            continue
        seen.add(url)
        if not url.startswith(base + '/') or not page.is_file():
            continue
        days[rel] = _day(page, rel, known, today)
        for child in list(entry):
            if child.tag != '{' + NS + '}loc':
                entry.remove(child)
        ET.SubElement(entry, '{' + NS + '}lastmod').text = days[rel][1]
        for picture in page_pictures(page.read_text(encoding='utf-8'), base):
            if (site / picture[len(base) + 1:]).is_file():
                ET.SubElement(ET.SubElement(entry, '{' + IMAGE_NS + '}image'), '{' + IMAGE_NS + '}loc').text = picture
    ET.ElementTree(root).write(target, encoding='utf-8', xml_declaration=True)
    if days != known:
        auto.put(DATES_KEY, days, db_path)
    return len(days)


# ---- the check ------------------------------------------------------------------------------------------
def script_problem(text):
    """'' or the first error of a script in the page. Uses Node only when it is there."""
    node = shutil.which('node')
    if not node:
        return ''
    for kind, code in re.findall(r'<script([^>]*)>(.*?)</script>', text, re.S):
        if 'json' in kind or not code.strip():
            continue
        mark = hashlib.sha256(code.encode()).hexdigest()
        if mark not in _scripts:
            try:
                done = subprocess.run([node, '--check', '-'], input=code, capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                continue
            lines = [l for l in done.stderr.splitlines() if 'Error' in l]
            _scripts[mark] = '' if done.returncode == 0 else 'script error: ' + (lines[0] if lines else 'unknown')[:80]
        if _scripts[mark]:
            return _scripts[mark]
    return ''


def detail_problems(text, site, base):
    """Missing search details of one free page."""
    out = []
    if not 0 < len(_title(text)) <= TITLE_MAX:
        out.append('title missing or longer than 60')
    if not 0 < len(_meta(text, 'description')) <= TEXT_MAX:
        out.append('description missing or longer than 155')
    if 'BreadcrumbList' not in text:
        out.append('breadcrumb missing')
    if not re.search(r'"@type": ?"(?:FAQPage|ItemList|WebApplication|CreativeWork|CollectionPage)"', text):
        out.append('schema missing')
    picture = _meta(text, 'og:image')
    if not picture.startswith(base + '/') or not (Path(site) / picture[len(base) + 1:]).is_file():
        out.append('share picture missing')
    return out


def problems(site, base):
    import site_extras
    site, base = Path(site), base.rstrip('/')
    out, rows = [], {}
    target = site / 'sitemap.xml'
    if target.is_file():
        for entry in ET.parse(target).getroot():
            rows[entry.findtext('{' + NS + '}loc')] = entry
    for name in sorted(site_extras.owned_names()):
        for path in sorted((site / name).rglob('index.html')) if (site / name).is_dir() else ():
            rel = path.relative_to(site).as_posix()
            text = path.read_text(encoding='utf-8')
            found = detail_problems(text, site, base)
            broken = script_problem(text)
            row = rows.get(base + '/' + rel[:-len('index.html')])
            if broken:
                found.append(broken)
            if row is not None and not row.findtext('{' + NS + '}lastmod'):
                found.append('date missing in the sitemap')
            if row is not None and row.find('{' + IMAGE_NS + '}image') is None:
                found.append('picture missing in the sitemap')
            out += [rel + ': ' + f for f in found]
    size = sum(p.stat().st_size for p in site.rglob('*') if p.is_file())
    if size > SITE_MAX:
        out.append(f'site too large: {size // 1048576} MB of {SITE_MAX // 1048576} MB')
    return out
