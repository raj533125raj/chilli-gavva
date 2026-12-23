"""T5-H-1: the owner picks ONE refund rule (none / 14 / 30 days); the shop and our site then say the same.

No choice = nothing changes. After the choice: the shop-wide rule when Gumroad says it is in effect; otherwise the days on
each paid product through store_write (3 products a day). Everything is read back before the robot says it is done.
"""
import gumroad_autolist as auto
import store_write

KEY = 'refund_choice'
CHOICES = {'none': 'Refund ledu', '14': '14 rojulu', '30': '30 rojulu'}
PUBLIC = {'none': 'This shop does not offer refunds. If a file does not open, please write to us through the store profile.', '14': 'Refunds can be requested within 14 days of purchase.',
          '30': 'Refunds can be requested within 30 days of purchase.'}


def state(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def choose(value, db_path=None, now=None):
    if value not in CHOICES:
        raise ValueError('unknown refund choice')
    old = state(db_path)
    if old.get('want') != value:
        auto.put(KEY, {'want': value, 'day': auto.local_day(now), 'done': False, 'before': old.get('want', '')}, db_path)


def forget(db_path=None):
    """Stop: nothing more is changed (what the store already shows stays there)."""
    auto.put(KEY, {}, db_path)


def public_text(db_path=None):
    """The sentence for our own refund page; '' until the shop itself shows the same rule."""
    row = state(db_path)
    return PUBLIC.get(row.get('want'), '') if row.get('done') else ''


def _period(product):
    policy = product.get('refund_policy')
    return str(policy.get('refund_period')) if isinstance(policy, dict) else None


def run(db_path=None, now=None, client=None):
    """Bring the store to the owner's choice. Returns 'none' | 'done' | 'part' | 'blocked'."""
    row = state(db_path)
    want = row.get('want')
    if want not in CHOICES or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return 'none'
    if row.get('done') and row.get('checked') == auto.local_day(now):
        return 'done'
    client = client or store_write.client_for(db_path)
    if client is None:
        return 'none'
    try:
        policy = client._request('GET', '/refund_policy').get('refund_policy')
        if isinstance(policy, dict) and policy.get('in_effect') is True:
            if str(policy.get('refund_period')) != want:
                client._request('PUT', '/refund_policy', {'refund_period': want})
                policy = client._request('GET', '/refund_policy').get('refund_policy') or {}
            good = str(policy.get('refund_period')) == want
            return _save(row, good, 'shop', 0, db_path, now)
        left = 0
        rows = store_write.targets(db_path, now)
        for _aid, pid, _title in rows:
            product = client.get_product(pid)
            if _period(product) is None:
                return _save(row, False, 'unknown', len(rows), db_path, now)
            result = store_write.change(client, product, {'refund_period': want}, lambda p: _period(p) == want, None, db_path, now)
            left += result not in ('done', 'same')
        return _save(row, bool(rows) and not left, 'products', left, db_path, now)
    except store_write.ERRORS:
        return _save(row, False, 'error', row.get('left', 0), db_path, now)


def _save(row, good, how, left, db_path, now):
    auto.put(KEY, dict(row, done=good, how=how, left=left, checked=auto.local_day(now)), db_path)
    return 'done' if good else 'part' if how == 'products' else 'blocked'


def card_text(db_path=None):
    row = state(db_path)
    if row.get('want') in CHOICES:
        how = {'products': f"inka {row.get('left', 0)} products (rojuki max 3)", 'unknown': 'store ee setting chupinchatledu',
               'error': 'store answer raaledu; repu malli', 'shop': 'store lo check kaaledu'}.get(row.get('how'), 'next robot run lo pedatanu')
        return (f"Refund rule: {CHOICES[row['want']]} — " + ('store lo undi ✅' if row.get('done') else how)
                + '\nMarchali ante: /refund no, /refund 14, /refund 30.\nNext: /refund')
    return ('Refund rule okkati enchukondi (ippudu product page lo rule ledu):\n'
            '/refund no: + refund requests takkuva, - kotha buyer ki nammakam takkuva\n'
            '/refund 14: + buyer ki dhairyam, - konta mandi files teesukoni adagochu\n'
            '/refund 30: + ekkuva nammakam, - ekkuva rojulu refund raavochu\n'
            'Next: okkati pampandi; pampakapothe emi maaradu')


def evening_line(db_path=None, now=None):
    row = state(db_path)
    return f"Refund rule store lo undi: {CHOICES[row['want']]} ✅" if row.get('done') and not row.get('reported') else ''


def mark_reported(db_path=None):
    row = state(db_path)
    if row.get('done'):
        auto.put(KEY, dict(row, reported=True), db_path)
