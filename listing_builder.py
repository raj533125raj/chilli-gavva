"""Turn a checked buyer pack and its private price profile into a Gumroad draft."""
from dataclasses import dataclass
import hashlib
import html
import io
import json
from pathlib import Path
import re
import sqlite3
import zipfile

import buyer_check
import gumroad_api
import keyword_bank
import listing_fields
import sell_ready
import store_kits

PROFILE = 'listing-profile.private.json'


_CLEAN = {}
_CLEAN_MAX = 256


def check_public_zip(path):
    """Check readable buyer data, including XML inside bundled workbooks/documents."""
    import secret_guard
    # Only a clean answer is kept, and only for exactly these bytes, this guard and the secrets of this moment (as a hash).
    digest=hashlib.blake2b(repr(secret_guard._env_secrets()).encode(),digest_size=20)
    digest.update(path.getvalue() if hasattr(path,'getvalue') else Path(path).read_bytes())
    key=(digest.digest(),secret_guard.scan_text)
    if key in _CLEAN:return
    remaining=[64*1024*1024]
    def inspect(source,depth=0):
        if depth>3:raise ValueError('Buyer ZIP nested files check limit')
        with zipfile.ZipFile(source) as archive:
            for info in archive.infolist():
                name=info.filename.lower()
                nested=name.endswith(secret_guard.ZIP_EXT)
                text=name.endswith(('.xml','.md','.csv','.txt','.json','.rels','.html','.htm','.css','.js'))
                if not nested and not text:continue
                remaining[0]-=info.file_size
                if remaining[0]<0:raise ValueError('Buyer ZIP private-data check limit')
                data=archive.read(info)
                if nested:inspect(io.BytesIO(data),depth+1)
                elif secret_guard.scan_text(data.decode('utf-8','ignore')):
                    raise ValueError('Buyer ZIP lo private data undi')
    inspect(path)
    if len(_CLEAN)>=_CLEAN_MAX:_CLEAN.pop(next(iter(_CLEAN)))
    _CLEAN[key]=True


def useful_tags(existing, private=()):
    if not isinstance(private,(list,tuple)):raise ValueError('Private tags list kavali')
    tags=[]
    for raw in list(private)+list(existing):
        if not isinstance(raw,str):continue
        tag=' '.join(raw.split())
        if not tag or len(tag)>20 or keyword_bank.contains_brand_or_money(tag):continue
        if tag.casefold() not in {t.casefold() for t in tags}:tags.append(tag)
        if len(tags)==5:break
    if not tags:raise ValueError('Useful clean search tags kavali')
    return tuple(tags)


@dataclass(frozen=True)
class Listing:
    aid: int
    pack: Path
    name: str
    description: str
    price: int
    currency: str
    tags: tuple
    zip_path: Path
    cover_path: Path
    kind: str
    summary: str
    cover_url: str = ''
    taxonomy_id: str = ''
    sample_parent: int = 0
    bundle_members: tuple = ()      # COB-1: a bundle of these listed single packs (gumroad_bundles)

    def create_args(self, file_url):
        args = dict(name=self.name, description=self.description, price=self.price, currency=self.currency,
                    tags=self.tags, file_url=file_url, permalink=f'pack-{self.aid}', summary=self.summary,
                    taxonomy_id=self.taxonomy_id or None, published=False)
        if self.sample_parent:
            args["customizable_price"] = True
        return args


def build(pack, db_path=None, products_dir=None):
    pack = Path(pack)
    if pack.is_symlink() or pack.parent.is_symlink() or pack.parent.parent.is_symlink():
        raise ValueError('Pack symlink vaddu')
    match = re.fullmatch(r'(\d+)-.+', pack.name)
    if not match:
        raise ValueError('Pack number ledu')
    aid = int(match[1])
    products = Path(products_dir) if products_dir else pack.parent.parent
    for name in ('product.zip', 'listing.txt', 'cover.png', PROFILE):
        if (pack/name).is_symlink() or not (pack/name).is_file():
            raise ValueError('Pack files leda private listing profile ledu')
    with zipfile.ZipFile(pack/'product.zip') as archive:
        if not archive.namelist() or archive.testzip() or any(Path(n).is_absolute() or '..' in Path(n).parts for n in archive.namelist()):
            raise ValueError('Buyer ZIP sari ledu')
        if any(Path(n).name == PROFILE or Path(n).name.endswith('.private.json') for n in archive.namelist()):
            raise ValueError('Private listing profile buyer ZIP lo undakudadu')
    profile = json.loads((pack/PROFILE).read_text())
    if not isinstance(profile,dict):raise ValueError('Private listing profile object kavali')
    price = profile.get('price_cents')
    currency = profile.get('currency', 'usd')
    if type(price) is not int or price < 0 or not isinstance(currency, str) or not re.fullmatch('[a-z]{3}', currency):
        raise ValueError('Private profile lo price_cents integer, currency kavali')
    import secret_guard
    if secret_guard.scan_text((pack/'listing.txt').read_text()):
        raise ValueError('Pack public text lo private data undi')
    check_public_zip(pack/'product.zip')
    evaluation = sell_ready.evaluate_pack(pack, products/'marketing')
    import truth_check
    truth = truth_check.check(str(sell_ready.truth_source(pack)))
    if evaluation.get('status') != 'SELLABLE' or truth.get('verdict') != 'ready':
        raise ValueError('SELLABLE mariyu truth ready kavali; /ready chudandi')
    info = store_kits.parse_listing_file(pack/'listing.txt')
    kind = store_kits.gumroad_product_type(pack, info)
    # Use the existing buyer-copy preparation, never invent new marketing claims.
    result = buyer_check.prepare(pack, kind, aid, db_path, products)
    checks = result['after']['checks']
    if not all(checks.get(key) is True for key in ('title','inside','problem','files','amounts')):
        raise ValueError('Buyer check pass kaaledu; /buyercheck chudandi')
    staged = Path(result['listing']).read_text()
    fields = listing_fields.parse_fields(staged)
    title = fields['title']
    import title_safety
    safe_title, issues = title_safety.sanitize_title(title)
    if issues and safe_title:
        title = safe_title
        issues = title_safety.title_issues(title)
    if issues or keyword_bank.contains_brand_or_money(title) or re.search(r'[™®©]', title):
        raise ValueError('Title safety fail: ' + '; '.join(issues or ['brand/trademark vaddu']))
    # COD-1: 5 candidates scored (keyword bank, BIG-14 rules, title_safety, buyer check); best = Title A.
    import title_tournament
    try:
        best = title_tournament.run(pack, kind, aid, title, db_path).get('A')
    except (OSError, ValueError, KeyError, sqlite3.Error):
        best = None
    import title_truth   # CSB-1: never list a title that names another product (live #57 / #32)
    if best and not title_safety.title_issues(best) and not keyword_bank.contains_brand_or_money(best) \
            and not re.search(r'[™®©]', best) and not title_truth.truth_reasons(best, pack):   # T1: else keep its own title
        title = best
    wrong = title_truth.truth_reasons(title, pack)
    if wrong:
        raise ValueError('Title pack lo unna files tho match kaaledu: ' + '; '.join(wrong))
    info = dict(store_kits.parse_listing_file(Path(result['listing'])), title=title)
    copy = store_kits.gumroad_copy(pack, info)
    description = listing_fields.buyer_description(fields['description'], staged)
    import listing_description
    removed = []
    description = listing_description.make(pack,copy,description,removed)
    if removed and db_path:
        import claim_check   # CTC-2: every removed claim is logged privately
        claim_check.record(db_path, f'pack-{aid}', removed)
    description = title_safety.sanitize_claim_text(description)
    import listing_lint   # CTB-2: a garbled sentence is never listed ("on and download", "Docs,,")
    garbled = listing_lint.garble_issues(title + '\n' + description)
    if garbled:
        raise ValueError('Listing text virigindi: ' + '; '.join(garbled[:2]))
    if sell_ready.check_money_text(title + '\n' + description):
        raise ValueError('Public copy lo amounts vaddu')
    description_html = '\n'.join('<p>' + html.escape(block).replace('\n','<br>') + '</p>'
                                 for block in description.split('\n\n') if block.strip())
    cover_url = profile.get('cover_url', '')
    if cover_url and not gumroad_api.https_url(cover_url):
        raise ValueError('Cover URL HTTPS kavali')
    taxonomy = profile.get('taxonomy_id', '')
    if not isinstance(taxonomy, (str, int)) or isinstance(taxonomy, bool):
        raise ValueError('Taxonomy sari ledu')
    tags=useful_tags(copy['tags'],profile.get('tags',()))
    if secret_guard.scan_text(title+'\n'+description+'\n'+', '.join(tags)):
        raise ValueError('Pack public text leda buyer ZIP lo private data undi')
    import listing_repairs   # the line under the title: the sentence only this pack can have, never "X — a resume template you can download"
    summary = listing_repairs.true_summary(pack) or copy['hook']
    return Listing(aid, pack, title, description_html, price, currency, tags,
                   pack/'product.zip', pack/'cover.png', kind, summary, cover_url, str(taxonomy))
