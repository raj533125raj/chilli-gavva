"""safety_adopt.py - the robot knows its own product again (Y5-J-1).

A run lists a product and then can not save: the shop has the product, the robot forgot it. The title check rightly refuses to list it twice, but its sales
were never counted or told. Here the robot writes the product into its own memory again. Nothing in the shop is changed, nothing is listed.

It is ours only when all of this is true: the robot's own link form (pack-<number>), exactly the title of the waiting pack, live, the only one, and no other
pack of the robot has it. Anything else stays held as before.
"""
import re

OWN_LINK = re.compile(r'pack-(\d{1,9})')


def _link(product):
    return str(product.get('short_url') or product.get('url') or '')


def _number(product):
    """The number in the robot's own link, or None for every product that somebody else made."""
    word = product.get('custom_permalink') or _link(product).split('?')[0].rstrip('/').rsplit('/', 1)[-1]
    found = OWN_LINK.fullmatch(str(word))
    return int(found[1]) if found else None


def find(pack, live, records):
    """The one live product that is this pack, or None."""
    same = [product for product in live if product.get('name') == pack.name]
    if len(same) != 1 or same[0].get('published') not in (True, 'true') or same[0].get('deleted'):
        return None
    product, number = same[0], _number(same[0])
    # A free sample gets a new number when its old one was forgotten too; a paid pack keeps its number.
    if number is None or not (number == pack.aid or getattr(pack, 'sample_parent', None)):
        return None
    pid = product.get('id')
    known = {str(row['product_id']) for row in records.values() if row['product_id']}
    if not isinstance(pid, str) or not pid or pid in known or pack.aid in records:
        return None
    return product


def again(pack, live, db_path=None, products_dir=None, now=None):
    """True when the pack was found in the shop and is back in the robot's memory."""
    import gumroad_autolist as auto
    import tg_listed
    if getattr(pack, 'bundle_members', None):
        return False
    product = find(pack, live or [], auto.records(db_path))
    if product is None:
        return False
    url, _reason = tg_listed.validate_url(_link(product))
    day = auto.local_day(now)
    if not url or not auto._record_live({'aid': pack.aid, 'title': pack.name}, url, db_path, products_dir, now):
        return False
    with auto.connect(db_path) as conn:
        conn.execute('INSERT OR IGNORE INTO gumroad_attempts(aid,tries,day,state,product_id,url,kind,title) VALUES(?,1,?,?,?,?,?,?)',
                     (pack.aid, day, 'listed', product['id'], url, pack.kind, pack.name))
        # It may have been listed today: it takes one of today's places, so the day never gets a third new product.
        conn.execute('INSERT INTO gumroad_daily SELECT ?,? WHERE NOT EXISTS (SELECT 1 FROM gumroad_daily WHERE day=? AND aid=?)', (day, pack.aid, day, pack.aid))
        auto.notice(conn, f'known-again:{pack.aid}', f'{pack.name}: shop lo mundu nunchi undi, robot marchipoyindi.\nIppudu malli gurtu pettukundi; sales count avutayi.\nNext: /autolist status')
        conn.execute('DELETE FROM gumroad_settings WHERE key=?', (f'truth_hold_{pack.aid}',))
        # The next sales check looks back 60 days again: what was sold in between is counted now.
        conn.execute("DELETE FROM gumroad_settings WHERE key='sales_deep_day'")
    return True


def draft(client, pack, db_path=None):
    """The robot's own forgotten draft of this pack with today's file in it, or None (then a new one is made).

    A run made the draft and died before it could save. A second draft would ask for the same address (pack-<number>), and the shop may refuse that.
    Taken up only when it is surely ours: own link form, exactly this title and price, not published, not known to the robot. Nothing is deleted."""
    import gumroad_autolist as auto
    if getattr(pack, 'bundle_members', None):
        return None
    known = {str(row['product_id']) for row in auto.records(db_path).values() if row['product_id']}
    try:
        rows = client.list_products()
    except (auto.APIError, AttributeError):
        return None
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict) or row.get('name') != pack.name or row.get('published') not in (False, 'false') or row.get('deleted'):
            continue
        number, pid = _number(row), row.get('id')
        if number is None or not (number == pack.aid or getattr(pack, 'sample_parent', None)) or not isinstance(pid, str) or not pid or pid in known:
            continue
        fields = pack.create_args('https://files.example.com/zip')
        if row.get('price') != fields['price']:
            continue
        try:
            client.update_product(pid, name=pack.name, description=fields['description'])
            return client.replace_files(pid, pack.zip_path, fields.get('display_name') or 'product.zip')
        except auto.APIError as exc:
            if exc.status in (400, 404, 422) or getattr(exc, 'refused', False):    # a clear no: a new draft, as before
                return None
            raise
    return None
