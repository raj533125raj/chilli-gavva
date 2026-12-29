"""Read-only buyer readiness audit of the official, detailed Gumroad catalog."""
import argparse
import contextlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from gumroad_api import APIError, Client, https_url

SECTIONS = {
    'contents': r'what you (?:get|receive)|inside (?:the|this) pack',
    'audience': r'who (?:it is|this is|it\x27s) for|who should use',
    'instructions': r'how (?:it works|to use)',
    'format': r'format|compatibility',
    'licence': r'licen[cs]e',
    'faq': r'\bfaq\b|frequently asked questions',
}
WEIGHTS = dict(cover=10, thumbnail=10, previews=15, tags=10, price=5, sample=10, title=10,
               **{key: 5 for key in SECTIONS})


class Description(HTMLParser):
    def __init__(self, value):
        super().__init__()
        self.words, self.links = [], []
        self.anchor = None
        self.feed(str(value or ''))

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            url = dict(attrs).get('href', '')
            if https_url(url):
                self.anchor = [url, '']

    def handle_endtag(self, tag):
        if tag == 'a' and self.anchor:
            self.links.append(self.anchor)
            self.anchor = None

    def handle_data(self, data):
        self.words.append(data)
        if self.anchor:
            self.anchor[1] += data


def clean_tags(value, limit=10):
    """Search tags the shop accepts: 2-20 letters (its own tag picker's limit; one longer tag and it refuses the whole
    update), no brand or money word, each once."""
    import keyword_bank
    if not isinstance(value, (tuple, list)):
        return []
    result = []
    for tag in value:
        if not isinstance(tag, str):
            continue
        tag = ' '.join(tag.split())
        if (2 <= len(tag) <= 20 and re.search('[a-zA-Z]', tag)
                and not keyword_bank.contains_brand_or_money(tag)
                and tag.casefold() not in {'digital', 'product', 'download', 'sale', 'best'}
                and tag.casefold() not in {t.casefold() for t in result}):
            result.append(tag)
    return result[:limit]


def image_urls(product):
    """Covers is the detailed product API array; videos do not count as previews."""
    result = []
    for item in product.get('covers') or []:
        if not isinstance(item, dict) or item.get('type') not in (None, 'image'):
            continue
        url = item.get('original_url') or item.get('url')
        if https_url(url) and url not in result:
            result.append(url)
    return result


def _names_the_files(title, folder, role):
    """S1-B-2: a bundle / free sample has no README.md title line; its name is checked by the word rule every new
    listing passes: each word is backed by the bundle's files, or by the full pack a sample previews."""
    import file_facts
    import listing_truth
    import zipfile
    title = str(title or '').strip()
    try:
        facts = listing_truth._paid_pack_facts(folder) if role == 'sample' else file_facts.read(folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None
    if not facts:
        return None
    if role == 'sample':
        found = re.fullmatch(r'(?i)free sample:\s*(.+?)\s*-\s*preview pdf', title)
        if not found:
            return False
        title = found.group(1)
        if re.search(r'(?i)\b(?:for|and|with|of|in|to|[a-z])$', title):   # "... Spreadsheet for F": cut in the middle
            return False
    return bool(title) and not listing_truth.wrong_words(title, facts)


def audit_product(product, pack=None, role='pack', members=0, sample_live=True):
    """One listing against the ready rules. `role` picks the rules that can be true for it (S1-B-2):
    pack: everything; the free-sample link only when a live sample of this pack exists.
    sample: free of charge + a link to the full version (a sample has no sample of itself).
    bundle: its cover + the real covers of its members; no sample."""
    import title_truth
    desc = Description(product.get('description'))
    text = html.unescape(' '.join(desc.words))
    images = image_urls(product)
    tags = product.get('tags')
    title_known = bool(pack and title_truth.product_name(pack) and title_truth.evidence(pack))
    checks = {
        'cover': bool(images),
        # The official thumbnail endpoint validates square, minimum 600 x 600 images.
        'thumbnail': https_url(product.get('thumbnail_url')),
        'previews': len(images) >= 4,
        'tags': isinstance(tags, list) and 1 <= len(tags) <= 10 and len(clean_tags(tags)) == len(tags),
        'price': type(product.get('price')) is int and product['price'] >= 0,
        'sample': any(re.search(r'(?i)free\s+sample|sample\s+(?:download|pack)', label) for url, label in desc.links),
        'title': title_known and bool(str(product.get('name') or '').strip())
                 and not title_truth.truth_reasons(product.get('name'), pack),
    }
    checks.update({key: bool(re.search(rx, text, re.I)) for key, rx in SECTIONS.items()})
    skipped = set()
    if role in ('sample', 'bundle'):
        named = _names_the_files(product.get('name'), pack, role) if pack else None
        title_known, checks['title'] = named is not None, bool(named)
    if role == 'sample':
        checks['price'] = type(product.get('price')) is int and product['price'] == 0
        checks['sample'] = any(re.search(r'(?i)full\s+version', text) for text in re.findall(
            r'(?is)full version:.{0,20}<a\s[^>]*href="https://[^"]+"', str(product.get('description') or '')))
    elif role == 'bundle':
        checks['previews'] = len(images) >= 1 + min(3, max(1, int(members or 0)))
        skipped.add('sample')
    elif not sample_live:
        skipped.add('sample')      # nothing to link to yet; when a sample goes live the check applies again
    gaps = sorted((key for key, ok in checks.items() if not ok), key=lambda k: -WEIGHTS[k])
    return dict(product_id=str(product.get('id') or ''), score=sum(WEIGHTS[k] for k, ok in checks.items() if ok),
                ready=all(ok for key, ok in checks.items() if key not in skipped), checks=checks, gaps=gaps[:3],
                missing=[key for key in sorted(checks, key=lambda k: -WEIGHTS[k]) if not checks[key] and key not in skipped],
                role=role,
                title_evidence='checked' if title_known else 'local buyer files unavailable')


def read_catalog(client, resolve_pack=lambda product: None):
    """GET-only, including pagination via Client.list_products; never guess missing details."""
    from gumroad_retitle import live_products
    rows = []
    for product in live_products(client):
        detail = client.get_product(str(product['id']))
        if detail.get('published') not in (True, 'true') or detail.get('deleted'):
            continue
        rows.append(audit_product(detail, resolve_pack(detail)))
    return rows


def local_pack(product, db_path, products_dir, aid=0):
    import gumroad_retitle
    aid = aid or gumroad_retitle.matching_aid(product, db_path)
    if aid is None:
        return None
    paths = list((Path(products_dir) / 'upload').glob(f'{aid}-*'))
    return paths[0] if len(paths) == 1 and not paths[0].is_symlink() else None


_LOOK = None      # {page: its folder} while ONE look at the whole shop is running (Y6-H-1)


@contextlib.contextmanager
def one_look():
    """Inside it the folder of a page is looked up once, not five times. Folders and numbers do not change during one look."""
    global _LOOK
    before, _LOOK = _LOOK, {}
    try:
        yield
    finally:
        _LOOK = before


def live_folder(product, db_path, products_dir):
    if _LOOK is None:
        return _live_folder(product, db_path, products_dir)
    key = (str(product.get('id')), str(product.get('short_url') or product.get('url')), str(db_path), str(products_dir))
    if key not in _LOOK:
        _LOOK[key] = _live_folder(product, db_path, products_dir)
    return _LOOK[key]


def _live_folder(product, db_path, products_dir):
    """S1-B-2: (folder, role, member count) of a live listing. Free samples and bundles are kept in their own
    folders, never in products/upload, so the old check could not find their files at all."""
    import gumroad_bundles
    import gumroad_retitle
    import gumroad_samples
    aid = gumroad_retitle.matching_aid(product, db_path)
    if aid is None:
        return local_pack(product, db_path, products_dir), 'pack', 0
    products = Path(products_dir)

    def one(where, number):
        paths = list((products / where).glob(f'{number}-*'))
        return paths[0] if len(paths) == 1 and not paths[0].is_symlink() else None
    parent = next((r['parent'] for r in gumroad_samples.rows(db_path) if r['aid'] == aid), None)
    if parent is not None:
        return one('lead-samples', parent), 'sample', 0
    bundle = next((r for r in gumroad_bundles.rows(db_path) if r['aid'] == aid), None)
    if bundle is not None:
        return one('bundles', aid) or one('upload', aid), 'bundle', len(bundle['members'])
    return local_pack(product, db_path, products_dir, aid), 'pack', 0


def audit_live(product, db_path, products_dir):
    """audit_product with the right files and the rules for this kind of listing."""
    import listing_repairs
    folder, role, members = live_folder(product, db_path, products_dir)
    linked = role != "pack" or folder is not None and bool(listing_repairs.sample_url(int(folder.name.split('-', 1)[0]), db_path))
    return audit_product(product, folder, role, members, linked)


def reason_counts(rows):
    """{reason: listings} for the listings that are not ready. 'files' = the robot has no files to check the name."""
    counts = {}
    for row in rows:
        for key in row['missing']:
            key = 'files' if key == 'title' and row['title_evidence'] != 'checked' else key
            counts[key] = counts.get(key, 0) + 1
    return counts


def main(argv=None):
    import gumroad_autolist as auto
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path)
    parser.add_argument('--products', type=Path)
    args = parser.parse_args(argv)
    token = auto.configured_token()
    if not token:
        print('Live audit unavailable: GUMROAD_ACCESS_TOKEN is not configured. No writes made.')
        return 2
    resolver = (lambda p: local_pack(p, args.db, args.products)) if args.db and args.products else lambda p: None
    try:
        print(json.dumps(read_catalog(Client(token), resolver), indent=2))
        return 0
    except (APIError, OSError, ValueError):
        print('Live audit unavailable: official API or buyer files could not be checked. No writes made.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
