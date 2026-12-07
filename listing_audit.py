"""Read-only buyer readiness audit of the official, detailed Gumroad catalog."""
import argparse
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


def clean_tags(value):
    import keyword_bank
    if not isinstance(value, (tuple, list)):
        return []
    result = []
    for tag in value:
        if not isinstance(tag, str):
            continue
        tag = ' '.join(tag.split())
        if (2 <= len(tag) <= 40 and re.search('[a-zA-Z]', tag)
                and not keyword_bank.contains_brand_or_money(tag)
                and tag.casefold() not in {'digital', 'product', 'download', 'sale', 'best'}
                and tag.casefold() not in {t.casefold() for t in result}):
            result.append(tag)
    return result[:10]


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


def audit_product(product, pack=None):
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
    gaps = sorted((key for key, ok in checks.items() if not ok), key=lambda k: -WEIGHTS[k])
    return dict(product_id=str(product.get('id') or ''), score=sum(WEIGHTS[k] for k, ok in checks.items() if ok),
                ready=all(checks.values()), checks=checks, gaps=gaps[:3],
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


def local_pack(product, db_path, products_dir):
    import gumroad_retitle
    aid = gumroad_retitle.matching_aid(product, db_path)
    if aid is None:
        return None
    paths = list((Path(products_dir) / 'upload').glob(f'{aid}-*'))
    return paths[0] if len(paths) == 1 and not paths[0].is_symlink() else None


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
