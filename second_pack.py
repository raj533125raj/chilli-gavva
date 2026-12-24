"""U6-D-2: a thank-you code for a SECOND pack. Only buyers see it: it stands in the receipt note and nowhere public.

The store itself keeps the limits: a start, an end and a largest number of uses. One code at a time, only after the owner's
yes (/second yes 15). The code has random letters, so nobody can guess it. /second stop deletes it.
"""
import datetime as dt
import secrets
from urllib.parse import quote

import gumroad_autolist as auto
import store_write

KEY, PERCENTS, USES, DAYS = 'second_pack', (10, 15, 20), 30, 60
LETTERS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
UTC = dt.timezone.utc


def _utc(now=None):
    now = now or dt.datetime.now(UTC)
    return (now if now.tzinfo else now.replace(tzinfo=UTC)).astimezone(UTC)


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
    if state(db_path).get('state') in ('yes', 'sending', 'ready', 'stop') and not ended(db_path, now):
        return False
    start = _utc(now).replace(hour=0, minute=0, second=0, microsecond=0)
    _put({}, db_path, name='THANKS' + ''.join(secrets.choice(LETTERS) for _ in range(6)), percent=percent, state='yes',
         start=start.isoformat(), end=(start + dt.timedelta(days=DAYS, hours=12)).isoformat())     # the last day is over everywhere
    return True


def ended(db_path=None, now=None):
    row = state(db_path)
    return bool(row.get('end')) and _utc(now) >= dt.datetime.fromisoformat(row['end'])


def stop(db_path=None):
    row = state(db_path)
    if row:
        _put(row, db_path, state='stop' if row.get('state') in ('sending', 'ready', 'stop') else 'off')


def _good(code, row):
    from gumroad_offers import moment
    try:
        return bool(code.get('id') and code.get('percent_off') == row['percent'] and code.get('universal') in (True, 'true')
                    and int(code.get('max_purchase_count') or 0) == USES
                    and moment(code.get('valid_at')) == dt.datetime.fromisoformat(row['start'])
                    and moment(code.get('expires_at')) == dt.datetime.fromisoformat(row['end']))
    except (AttributeError, TypeError, ValueError):
        return False


def run(db_path=None, now=None, client=None):
    """Create, check or delete the one code. Returns the new state ('' = nothing to do)."""
    row = state(db_path)
    if row.get('state') not in ('yes', 'sending', 'stop') or not store_write.repairs.allowed(db_path):
        return ''
    client, targets = client or store_write.client_for(db_path), store_write.targets(db_path, now)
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
            return _put(row, db_path, state='unclear')['state']      # sent once, never seen: no second try
        if code is None:
            _put(row, db_path, state='sending', product_id=pid)
            client._request('POST', '/products/' + quote(pid, safe='') + '/offer_codes', {
                'name': row['name'], 'offer_type': 'percent', 'amount_off': row['percent'], 'universal': 'true',
                'max_purchase_count': USES, 'valid_at': row['start'], 'expires_at': row['end']}, retry=False)
            code = find()
        if _good(code, row):
            return _put(row, db_path, state='ready', product_id=pid, offer_id=code['id'])['state']
        if code and state(db_path).get('state') == 'sending':        # the store did not keep the limits: take it back
            client.delete_offer_code(pid, code['id'])
        return _put(row, db_path, state='unclear', product_id=pid)['state']
    except store_write.ERRORS:
        return state(db_path).get('state', '')


def last_day(row):
    day = dt.datetime.fromisoformat(row['end']) - dt.timedelta(days=1)
    return f'{day.day} {day:%B %Y}'


def receipt_line(db_path=None, now=None):
    """One line for the receipt note while buyers can really use the code, else ''. The last day is always named."""
    row = state(db_path)
    if row.get('state') != 'ready' or ended(db_path, now):
        return ''
    return f"Thank-you code for a second pack: {row['name']} (until {last_day(row)})."


def card_text(db_path=None, now=None):
    import next_step
    import receipts
    row, on = state(db_path), next_step.is_on(db_path)
    first = 'Next pack line: ' + ('ON ✅ kotha files chivari page lo okka line untundi.' if on else 'OFF. ON ante guide chivari lo "next one is..." okka line.')
    kind = '' if ended(db_path, now) else row.get('state')
    if kind in ('yes', 'sending'):
        second, step = f"Thank-you code ({row['percent']}%): yes vachindi ✅ next robot run lo pedatanu.", '/second stop (vaddu ante)'
    elif kind == 'ready':
        where = 'receipt lo buyers ki matrame kanipistundi.' if receipts.is_on(db_path) else 'kani receipt words OFF: /receipt on kavali.'
        second, step = f"Thank-you code ({row['percent']}%, {USES} sarlu max) ready ✅ {last_day(row)} varaku; {where}", '/second stop (vaddu ante)'
    elif kind in ('stop', 'unclear'):
        second = 'Thank-you code: ' + ('teesestunnanu.' if kind == 'stop' else 'store confirm cheyyaledu; ekkada cheppanu.')
        step = 'Gumroad → Checkout → Discounts chudandi'
    else:
        second = 'Thank-you code: ledu. Konna vallaki matrame, rendo pack ki; ' + ', '.join(f'/second yes {p}' for p in PERCENTS)
        step = '/second on' if not on else 'percent okkati pampandi, leda emi vaddu'
    return first + '\n' + second + '\nNext: ' + step


def evening_line(db_path=None, now=None):
    row = state(db_path)
    return 'Second pack code ready ✅ (buyers ki matrame)' if row.get('state') == 'ready' and row.get('reported') != row['name'] else ''


def mark_reported(db_path=None):
    row = state(db_path)
    if row.get('state') == 'ready':
        _put(row, db_path, reported=row['name'])
