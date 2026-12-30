"""Use Gumroad's current category catalog and honest pack tags; check weekly."""
import datetime as dt
import re

from gumroad_api import APIError
import gumroad_autolist as auto
import listing_audit as audit


def words(value):
    return set(re.findall('[a-z]+', str(value).casefold()))


def categories(client):
    rows = client.list_categories()
    if not isinstance(rows,list) or any(not isinstance(row,dict) or not row.get('path') or type(row.get('id')) is not int for row in rows):
        raise APIError('Official categories chadavaledu')
    return rows


HINTS = ((r'social media|caption|content calendar', 'marketing social media templates'),
         (r'budget|subscription|debt|saving', 'personal finance spreadsheets productivity'),
         (r'resume|job application', 'career resume templates'),
         (r'planner|tracker|checklist|journal', 'productivity planners templates'),
         (r'invoice|inventory|business', 'business spreadsheets templates'))


def subject_words(pack):
    """(words of the pack's own product name, category hint words for it)."""
    import title_truth
    name = title_truth.product_name(pack.pack)
    hints = set()
    for rx, extra in HINTS:
        if re.search(rx, name, re.I):
            hints.update(words(extra))
    return words(name), hints


def wrong_category(product, pack, rows):
    """Q2-E-1: True when the live category is missing, not in the official list, or shares NO word with the
    pack's product name or its hints (conservative: a near fit stays). No fitting official category -> the caller
    asks the owner once, never a random one."""
    current = str(product.get('category') or '')
    ids = {str(r['id']) for r in rows}
    if not product.get('taxonomy_id') or not current or str(product.get('taxonomy_id')) not in ids:
        return True
    subject, hints = subject_words(pack)
    return not (words(current) & (subject | hints))


def category_fields(product, pack, rows):
    # A private, explicit category is authoritative only when the API confirms its ID.
    selected = next((r for r in rows if str(r['id']) == str(pack.taxonomy_id)), None)
    if selected is None:
        subject, hints = subject_words(pack)
        ranked = sorted(rows, key=lambda r: (-len(words(r['path']) & subject)*3-len(words(r['path']) & hints), r['path']))
        selected = next((r for r in ranked if words(r['path']) & (subject | hints)), None)
    if selected is None:
        return {}
    if str(product.get('taxonomy_id')) == str(selected['id']) and product.get('category') == selected['path']:
        return {}
    return {'taxonomy_id': selected['id']}


def creation_fields(pack, client, products_dir=None):
    """Give new listings, including free previews, an official category at creation."""
    from types import SimpleNamespace
    folder = pack.pack
    if pack.sample_parent:
        from pathlib import Path
        matches = list((Path(products_dir)/'upload').glob(f'{pack.sample_parent}-*'))
        if len(matches) != 1:
            return {}
        folder = matches[0]
    subject = SimpleNamespace(pack=folder,taxonomy_id=pack.taxonomy_id)
    return category_fields({},subject,categories(client))


def fields(product, pack, client, rows=None):
    result = category_fields(product, pack, categories(client) if rows is None else rows)
    # Checked pack tags already reflect its actual buyer files; retain useful existing tags too.
    tags = audit.clean_tags(list(pack.tags) + list(product.get('tags') or []))
    small = lambda values: {str(t).casefold() for t in values or ()}      # the shop keeps its own order
    if tags and small(tags) != small(product.get('tags')):
        result['tags'] = tags
    return result


def week(now=None):
    import post_planner
    iso = post_planner.owner_today(now).isocalendar()
    return f'{iso[0]}-{iso[1]:02d}'


def weekly_check(db_path=None, now=None, client=None):
    if client is None and not auto.configured_token():
        return None
    previous = auto.get('discover_check', {}, db_path)
    if previous.get('week') == week(now):
        return previous
    client = client or auto.Client(auto.configured_token())
    try:
        catalog = categories(client)
        valid = {str(r['id']):r['path'] for r in catalog}
        from gumroad_retitle import live_products
        live = [auto.read_page(client, str(p['id'])) for p in live_products(client)]
        live = [p for p in live if p.get('published') in (True,'true') and not p.get('deleted')]
        missing = [str(p['id']) for p in live if valid.get(str(p.get('taxonomy_id'))) != p.get('category')
                   or not audit.audit_product(p)['checks']['tags']]
        result = dict(week=week(now),total=len(live),ready=len(live)-len(missing),missing=missing)
        auto.put('discover_check',result,db_path)
        return result
    except (APIError, OSError, ValueError, TypeError, AttributeError):
        # Do not record a successful check when the API was unavailable.
        return None


def sunday_line(db_path=None, now=None):
    import post_planner
    if post_planner.owner_today(now).weekday() != 6:
        return ''
    checked = auto.get('discover_check',{},db_path)
    state = (f"Discover {checked['ready']}/{checked['total']} check ayyayi" if checked.get('week') == week(now)
             else 'Discover check kaaledu')
    try:   # CVF-1: the exact clicks when the profile plan changed (site home groups); else the plain check
        shop = __import__('shop_front').sunday_line(db_path, now)
    except Exception:
        shop = ''
    return state + '; ' + (shop + '.' if shop else 'Store kosam Gumroad > Settings > Profile > Bio, Sections check cheyandi.')
