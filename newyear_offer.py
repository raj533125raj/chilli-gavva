"""T5-I-1: ONE New Year code for the whole shop, 26 December to 10 January, only after the owner's yes.

The store itself starts and ends the code (its own start and end time), so nothing has to be switched off by hand. Public words
name the code and the last day only: no percent, no earlier price, no "last chance". /newyear stop deletes the code.
"""
import datetime as dt

import gumroad_autolist as auto
import store_write
import shop_plug

KEY = 'newyear_offer'
PERCENTS = (10, 15, 20, 25)
UTC = dt.timezone.utc


def _utc(now=None):
    now = now or dt.datetime.now(UTC)
    return (now if now.tzinfo else now.replace(tzinfo=UTC)).astimezone(UTC)


def window(now=None):
    """(code, start, end) of the running or next season. U6-G-1: the store ends the code when 10 January is over everywhere
    (12:00 UTC on the 11th); at 00:00 UTC a buyer in America would have lost it on the afternoon of the promised last day."""
    now = _utc(now)
    first = now.year - 1 if now < dt.datetime(now.year, 1, 11, 12, tzinfo=UTC) else now.year
    return f'NEWYEAR{first + 1}', dt.datetime(first, 12, 26, tzinfo=UTC), dt.datetime(first + 1, 1, 11, 12, tzinfo=UTC)


def state(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def _put(row, db_path=None, **more):
    row = dict(row, **more)
    auto.put(KEY, row, db_path)
    return row


def say_yes(percent, db_path=None, now=None):
    percent = int(percent)
    if percent not in PERCENTS:
        raise ValueError('unknown percent')
    name, start, _end = window(now)
    row = state(db_path)
    if row.get('name') == name and row.get('state') in ('sending', 'ready'):
        return False                                  # one code: a different percent needs /newyear stop first
    _put({}, db_path, name=name, percent=percent, state='yes', start=start.isoformat(), end=_end.isoformat())
    return True


def say_no(db_path=None, now=None):
    """An answer too: this season he is not asked again (31 Dec: "no" was said, and the card asked every morning)."""
    if state(db_path).get('state') in ('sending', 'ready', 'stop'):
        return stop(db_path)
    _put({}, db_path, name=window(now)[0], state='no')


def stop(db_path=None):
    row = state(db_path)
    if row:
        _put(row, db_path, state='stop' if row.get('state') in ('sending', 'ready', 'stop') else 'off')


def _good(code, row, start, end):
    from gumroad_offers import moment
    try:
        return bool(code.get('id') and code.get('percent_off') == row['percent'] and code.get('universal') in (True, 'true')
                    and moment(code.get('valid_at')) == start and moment(code.get('expires_at')) == end)
    except (AttributeError, TypeError, ValueError):
        return False


def run(db_path=None, now=None, client=None):
    """Create, check or delete the one code. Returns the new state ('' = nothing to do)."""
    row = state(db_path)
    name, start, end = window(now)
    if row.get('state') not in ('yes', 'sending', 'stop') or not store_write.repairs.allowed(db_path):
        return ''
    if row['state'] != 'stop' and row.get('name') != name:
        return _put(row, db_path, state='off')['state']      # last year's yes never starts this year's offer
    client = client or store_write.client_for(db_path)
    targets = store_write.targets(db_path, now)
    if client is None or not targets:
        return ''
    pid = row.get('product_id') or targets[0][1]

    def find():
        return next((c for c in client.list_offer_codes(pid) if isinstance(c, dict)
                     and str(c.get('name') or c.get('code') or '').upper() == row['name']), None)
    try:
        code = find()
        if row['state'] == 'stop':
            if code:
                client.delete_offer_code(pid, code['id'])
                if find():
                    return 'stop'
            return _put(row, db_path, state='off')['state']
        if code is None and row['state'] == 'sending':
            return _put(row, db_path, state='unclear')['state']   # sent once, never seen: the owner looks, no second try
        if code is None:
            _put(row, db_path, state='sending', product_id=pid)
            shop_plug.do(client, 'make_code', pid, {
                'name': name, 'offer_type': 'percent', 'amount_off': row['percent'], 'universal': 'true',
                'valid_at': start.isoformat(), 'expires_at': end.isoformat()})
            code = find()
        if _good(code, row, start, end):
            return _put(row, db_path, state='ready', product_id=pid, offer_id=code['id'])['state']
        if code and state(db_path).get('state') == 'sending':     # ours, but the store did not keep the dates: take it back
            client.delete_offer_code(pid, code['id'])
        return _put(row, db_path, state='unclear', product_id=pid)['state']
    except store_write.ERRORS:
        return state(db_path).get('state', '')


def active(db_path=None, now=None):
    """The code while buyers can really use it, else ''. Our own words stop when the 11th begins, a little before the code does."""
    row = state(db_path)
    name, start, end = window(now)
    return name if row.get('state') == 'ready' and row.get('name') == name and start <= _utc(now) < end - dt.timedelta(hours=12) else ''


def mention(db_path=None, now=None):
    code = active(db_path, now)
    return f'New Year offer: use code {code} on the product page until 10 January.' if code else ''


def card_text(db_path=None, now=None):
    name, start, end = window(now)
    row = state(db_path)
    kind = row.get('state') if row.get('name') == name else ''
    if kind in ('yes', 'sending'):
        return f"New Year offer: {row['percent']}% yes vachindi ✅ Code {name} next robot run lo pedatanu.\nNext: /newyear stop (vaddu ante)"
    if kind == 'ready':
        when = 'ippudu nadustondi' if active(db_path, now) else '26 December ki modalavutundi'
        return (f"New Year offer: {row['percent']}%, code {name} ready ✅ ({when}).\n10 January tarvata ade aagipotundi; site, channel, "
                'videos lo code untundi.\nNext: /newyear stop (vaddu ante)')
    if kind in ('stop', 'unclear'):
        return ('New Year offer: ' + ('aaputunnanu; code teesestanu.' if kind == 'stop' else f'code {name} confirm kaaledu; ekkada cheppanu.')
                + '\nNext: Gumroad → Checkout → Discounts chudandi')
    if kind == 'no':
        return 'New Year offer vaddu annaru ✅ Ee season malli adaganu.\nNext: /newyear yes 10 (manasu marithe)'
    return ('New Year offer (26 December – 10 January), shop antha okate code. Mee yes lekunda emi pettanu.\n'
            + ', '.join(f'/newyear yes {p}' for p in PERCENTS) + ' · /newyear no (vaddu)\n+ January lo buyers ki reason; - prathi sale lo konchem takkuva vastundi.\n'
            'Next: okkati pampandi (percent meere enchukondi)')


def _over(row, now=None):
    return row.get('state') == 'ready' and bool(row.get('end')) and _utc(now) >= dt.datetime.fromisoformat(row['end'])


def evening_line(db_path=None, now=None):
    row = state(db_path)
    if _over(row, now):                              # told once, so nobody keeps talking about a code that is gone
        return '' if row.get('told_end') else f"New Year offer aipoyindi; code {row['name']} ippudu pani cheyyadu"
    code = active(db_path, now)
    return f'New Year offer nadustondi (code {code})' if code and state(db_path).get('reported') != code else ''


def mark_reported(db_path=None, now=None):
    row = state(db_path)
    if row.get('state') == 'ready':
        _put(row, db_path, reported=row['name'], **({'told_end': True} if _over(row, now) else {}))
