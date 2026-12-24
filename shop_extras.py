"""U6-J: two things the store offers that we did not use. Both OFF until the owner says /extras.

facts  a small table on each product page (Format, Tabs, Pages, Paper), counted in product.zip and nothing else. Rows the owner
       wrote by hand stay; ours can be taken away again. Guarded like every page write: 3 products a day, read back.
auto   the New Year code the owner already said yes to is taken off the price by itself while it runs, so nobody has to type it.
       No new discount, no new percent: it only works while newyear_offer has its own live code.
Read at https://gumroad.com/api on 24 December 2026 (PUT /products/:id additional_details; PUT /offer_codes/:id auto_apply).
"""
from urllib.parse import quote

import gumroad_autolist as auto
import store_write

FACTS, AUTO, LABEL = 'extras_facts', 'extras_auto', 'New Year'
NAMES = ('Format', 'Tabs', 'Pages', 'Paper')


def facts(folder):
    """[{name, value}] a buyer can check in the files."""
    import file_facts
    import price_advice
    read, inside = file_facts.read(folder), price_advice.evidence(folder)
    kinds = {str(n).rsplit('.', 1)[-1].lower() for n in read['buyer_files']}
    formats = [word for kind, word in (('xlsx', 'Excel (.xlsx)'), ('docx', 'Word (.docx)'), ('pdf', 'PDF')) if kind in kinds]
    rows = [('Format', ', '.join(formats)), ('Tabs', str(inside['tabs']) if inside['tabs'] > 1 else ''),
            ('Pages', str(inside['pages']) if inside['pages'] > 1 and not inside['tabs'] else ''),
            ('Paper', ' and '.join(s for s in ('A4', 'Letter') if any(s in (v or []) for v in (read.get('paper') or {}).values()))
             if isinstance(read.get('paper'), dict) else '')]
    return [dict(name=n, value=v) for n, v in rows if v]


def _clean(rows):
    return [dict(name=str(r.get('name')), value=str(r.get('value') or '')) for r in rows or [] if isinstance(r, dict)]


def write_facts(db_path=None, now=None, client=None, products_dir=None):
    """Returns the pack numbers whose table was put (or taken away) now."""
    import price_advice
    wish = auto.get(FACTS, '', db_path)
    if wish not in ('on', 'off') or client is None or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return []
    ours, done = dict(auto.get('extras_rows', {}, db_path) or {}), []
    for aid, pid, _title in store_write.targets(db_path, now):
        key = str(aid)
        if wish == 'off' and key not in ours:
            continue
        folder = price_advice._folder(aid, db_path, products_dir) if wish == 'on' else None
        new = facts(folder) if folder else []
        if wish == 'on' and (not new or ours.get(key) == new):
            continue
        product = client.get_product(pid)
        if 'additional_details' not in product:              # the store does not show the field: not checked, so not written
            auto.put('extras_problem', 'facts', db_path)
            break
        old = _clean(product['additional_details'])
        by_hand = [r for r in old if r not in _clean(ours.get(key))]
        want = by_hand + [r for r in new if r['name'].lower() not in {h['name'].lower() for h in by_hand}]
        ours[key] = new                                      # remembered before sending: a lost answer can still be taken back
        auto.put('extras_rows', ours, db_path)
        result = store_write.change(client, product, {'additional_details': want},
                                    lambda p: _clean(p.get('additional_details')) == want, None, db_path, now)
        if result not in ('done', 'same'):
            if result in ('full', 'off'):
                ours[key] = [r for r in old if r not in by_hand]
                auto.put('extras_rows', {k: v for k, v in ours.items() if v}, db_path)
            break
        if wish == 'off':
            ours.pop(key)
            auto.put('extras_rows', ours, db_path)
        if result == 'done':
            done.append(aid)
    if done:
        auto.put('extras_news', len(done) + int(auto.get('extras_news', 0, db_path) or 0), db_path)
    return done


def write_auto(db_path=None, now=None, client=None):
    """Switch 'taken off by itself' on or off for our own New Year code. '' | 'on' | 'off' | 'other' | 'unclear'."""
    import newyear_offer
    wish, row = auto.get(AUTO, '', db_path), newyear_offer.state(db_path)
    if wish not in ('on', 'off') or client is None or not store_write.repairs.allowed(db_path):
        return ''
    if row.get('state') != 'ready' or not row.get('offer_id') or row.get('name') != newyear_offer.window(now)[0]:
        return ''
    day = auto.local_day(now)
    codes = [c for c in client.list_offer_codes(row['product_id']) if isinstance(c, dict)]
    mine = next((c for c in codes if c.get('id') == row['offer_id']), None)
    if mine is None:
        return 'unclear'
    is_on = lambda c: c.get('auto_apply') in (True, 'true')
    if is_on(mine) == (wish == 'on'):
        auto.put('extras_auto_state', wish, db_path)
        return wish
    if wish == 'on' and any(is_on(c) for c in codes if c is not mine):
        auto.put('extras_auto_state', 'other', db_path)       # the owner's own sale is never replaced
        return 'other'
    if auto.get('extras_auto_day', '', db_path) == day + wish:
        return 'unclear'                                      # one try a day
    auto.put('extras_auto_day', day + wish, db_path)
    auto.put('extras_auto_state', 'unclear', db_path)
    client._request('PUT', '/offer_codes/' + quote(str(row['offer_id']), safe=''),
                    {'auto_apply': 'true', 'sale_label': LABEL} if wish == 'on' else {'auto_apply': 'false'}, retry=False)
    mine = next((c for c in client.list_offer_codes(row['product_id']) if isinstance(c, dict) and c.get('id') == row['offer_id']), {})
    state = wish if is_on(mine) == (wish == 'on') else 'unclear'
    auto.put('extras_auto_state', state, db_path)
    return state


def run(db_path=None, now=None, client=None, products_dir=None):
    if not (auto.get(FACTS, '', db_path) or auto.get(AUTO, '', db_path)):
        return []
    client = client or store_write.client_for(db_path)
    for work in (lambda: write_auto(db_path, now, client), lambda: write_facts(db_path, now, client, products_dir)):
        try:
            work()
        except store_write.ERRORS:
            continue                                         # the store is away: tomorrow again
    return []


def set_switch(which, word, db_path=None):
    auto.put({'facts': FACTS, 'auto': AUTO}[which], word, db_path)


def card_text(db_path=None, now=None):
    import newyear_offer
    facts_on, auto_on = (auto.get(k, '', db_path) == 'on' for k in (FACTS, AUTO))
    tables, state = len(auto.get('extras_rows', {}, db_path) or {}), auto.get('extras_auto_state', '', db_path)
    first = f'1. Product page lo chinna table (tabs, pages, format): {"ON ✅, " + str(tables) + " products" if facts_on else "OFF"}'
    if auto.get('extras_problem', '', db_path) and facts_on and not tables:
        first += ' (store ee field chupinchaledu)'
    second = f'2. New Year code type cheyakunda ade taggutundi: {"ON" if auto_on else "OFF"}'
    if auto_on:
        second += {'on': ' ✅', 'other': ' (mee inko sale nadustondi; marchaledu)', 'unclear': ' (confirm kaaledu)'}.get(state, ' (next run)')
        if newyear_offer.state(db_path).get('state') != 'ready':
            second += ' — mundu /newyear yes kavali'
    line = '/extras facts on · /extras auto on' if not (facts_on and auto_on) else 'Vaddu ante: /extras facts off · /extras auto off'
    return f'{first}\n{second}\n{line}\nNext: ' + ('/extras facts on' if not facts_on else '/extras auto on' if not auto_on else '/money')


def evening_line(db_path=None, now=None):
    count = int(auto.get('extras_news', 0, db_path) or 0)
    return f'Product pages: {count} ki facts table (/extras)' if count else ''


def mark_reported(db_path=None):
    auto.put('extras_news', 0, db_path)
