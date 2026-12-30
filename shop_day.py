"""Y6-B: one book, one truth. Once a day the robot reads all its products from the shop (GET only) and compares them with its own book.

  * What the shop shows is true: the robot's own belief (state, name, link, price, codes) is corrected at once.
  * What the robot may repair stays with the guarded daily repairs (listing_repairs, file_upgrade, refund_choice: 3 products a day).
  * What only a person can have changed is kept as it is and told ONCE. '/shopday back 3' puts the robot's earlier version back through
    the same guarded queue.

A product counts as 'same' when nothing is open on it any more; money_watch keeps that number as gate G2.
"""
import contextlib
import datetime as dt
import hashlib
import json
import time
import zlib

import gumroad_autolist as auto
import listing_audit as audit
import listing_repairs as repairs
from gumroad_api import APIError

KEY, ASKS, WISHES = 'shop_day', 'shop_day_asks', 'shop_day_back'
SECONDS = 40                     # per robot run; a bigger shop goes on in the next run of the same day
MASS = 3                         # more products gone at once than this AND than a third: nothing is believed, the owner is asked
TRIES = 3
WORDS = {'name': 'peru', 'words': 'page matalu', 'price': 'price', 'tags': 'search words', 'category': 'category', 'files': 'file',
         'refund': 'refund rule', 'nofile': 'shop lo FILE ledu', 'gone': 'shop lo ledu', 'off': 'shop lo OFF', 'on': 'shop lo malli ON', 'code': 'offer code',
         'twin': 'ade peru tho inkokati', 'pictures': 'pictures', 'claims': 'page lo unnadi file lo ledu', 'hidden': 'shop page lo kanipinchatledu',
         'fixed': 'files tho kalavani maata sari chesanu',
         'many': 'chala products okesari levu'}
BACK = ('name', 'words', 'price', 'tags', 'files', 'nofile', 'gone', 'off')      # what '/shopday back N' can undo


@contextlib.contextmanager
def _connect(db_path=None):
    with auto.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS shop_book (product_id TEXT PRIMARY KEY, day TEXT, seen TEXT, words BLOB)')
        yield conn


def _hash(text):
    return hashlib.sha256(str(text or '').encode()).hexdigest()[:16]


def _tags(value):
    return sorted({' '.join(str(tag).split()).casefold() for tag in value or []})


def _on(product):
    return product.get('published') in (True, 'true') and not product.get('deleted')


def link(product):
    return str(product.get('short_url') or product.get('url') or '').split('?')[0].rstrip('/')


def picture(product, codes=None):
    """What the book keeps about one product, as the shop shows it."""
    policy = product.get('refund_policy')
    return {'name': str(product.get('name') or ''), 'words': _hash(product.get('description')), 'price': [product.get('price'), product.get('currency')],
            'tags': _tags(product.get('tags')), 'category': str(product.get('taxonomy_id') or product.get('category') or ''),
            'files': [[f.get('name'), f.get('size')] for f in product.get('files') or [] if isinstance(f, dict)],
            'pictures': len(audit.image_urls(product)), 'refund': policy.get('refund_period') if isinstance(policy, dict) else None,
            'link': link(product), 'codes': codes}


def book(db_path=None):
    with _connect(db_path) as conn:
        return {pid: (day, json.loads(seen), words) for pid, day, seen, words in conn.execute('SELECT product_id,day,seen,words FROM shop_book')}


def _write_book(product, seen, day, db_path):
    with _connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO shop_book VALUES(?,?,?,?)', (str(product['id']), day, json.dumps(seen),
                                                                         zlib.compress(str(product.get('description') or '').encode())))


def own_writes(pid, since, db_path=None):
    """{field: values the robot itself wrote since that day}; None = some value the ledger does not name."""
    found = {}

    def add(field, value):
        found.setdefault(field, []).append(value)
    with repairs.connect(db_path) as conn:
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for key, state, text in conn.execute("SELECT key,state,expected FROM listing_repairs WHERE product_id=? AND day>=? AND state!='refused'", (pid, since)):
            add('pictures', None)
            if state == 'file' or key.startswith('file'):
                add('files', None)
                continue
            row = repairs.expected_of(text)
            if not row:                                                # an older row that names no values
                add('name', None)
                add('words', None)
            fields = row.get('fields') or {}
            if 'name' in fields:
                add('name', fields['name'])
            if 'description' in fields:
                add('words', _hash(fields['description']))
            if 'tags' in fields:
                add('tags', _tags(fields['tags']))
            if 'taxonomy_id' in fields or 'category' in fields:
                add('category', None)
            if ':price:' in key:
                add('price', [(row.get('before') or {}).get('price'), (row.get('before') or {}).get('currency')])
            if ':t5:' in key:
                add('refund', None)
        if 'listing_retitles' in have:
            for name, words in conn.execute('SELECT new_title,description FROM listing_retitles WHERE product_id=? AND day>=?', (pid, since)):
                add('name', name)
                add('words', _hash(words))
        if 'design_reviews' in have and conn.execute('SELECT 1 FROM design_reviews WHERE product_id=? AND applied_day>=?', (pid, since)).fetchone():
            add('pictures', None)
    return found


def _marks(db_path):
    """The last rename and truth repair at this moment; anything newer happened after this look."""
    out = []
    with repairs.connect(db_path) as conn:
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in ('listing_rename_receipts', 'listing_truth_fixes'):
            out.append((conn.execute(f'SELECT MAX(id) FROM {table}').fetchone()[0] or 0) if table in have else 0)
    return out


def replaced(pid, old, words, db_path=None):
    """True when the robot has already replaced something a person wrote since the last look (its files did not hold it)."""
    import listing_truth
    renames, fixes = old.get('marks') or (None, None)
    if fixes is None:
        return False
    with repairs.connect(db_path) as conn:
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        first = conn.execute('SELECT old_title FROM listing_rename_receipts WHERE product_id=? AND id>? ORDER BY id LIMIT 1',
                             (pid, renames)).fetchone() if 'listing_rename_receipts' in have else None
        fix = conn.execute('SELECT old_title,old_text FROM listing_truth_fixes WHERE product_id=? AND id>? ORDER BY id LIMIT 1',
                           (pid, fixes)).fetchone() if 'listing_truth_fixes' in have else None
    return bool(first and first[0] != old['name'] or
                fix and (fix[0] != old['name'] and not first or fix[1] != listing_truth._plain(words)[:4000]))


def changed_by_hand(before, now, own):
    """The fields that differ from the book and that the robot did not write itself."""
    out = []
    for field in ('name', 'words', 'price', 'tags', 'category', 'files', 'refund'):
        if now[field] == before.get(field) or (field == 'refund' and before.get(field) is None):
            continue
        if field in own and (None in own[field] or now[field] in own[field]):
            continue
        out.append(field)
    return out


# ---- the robot's own belief ---------------------------------------------------------------------------------------------------
def _believe_off(aid, db_path):
    """Not for sale any more: the same steps as the robot's own /unlist, without a call to the shop."""
    import gumroad_bundles
    import gumroad_samples
    import tg_listed
    tg_listed.remove_listed(aid, db_path)
    gumroad_samples.remove_link(aid, db_path)
    gumroad_bundles.remove_link(aid, db_path)
    with auto.connect(db_path) as conn:
        conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=? AND state='listed'", (aid,))


def _believe(aid, row, product, seen, before, db_path, products_dir, now):
    """Name, link and price in the robot's own records become what the shop shows."""
    import gumroad_bundles
    import price_writer
    if seen['name'] and row['title'] != seen['name']:
        with auto.connect(db_path) as conn:
            conn.execute('UPDATE gumroad_attempts SET title=? WHERE aid=?', (seen['name'], aid))
        if before is not None:
            gumroad_bundles.queue_member_change(aid, db_path, now)      # a bundle page names its parts
    old = str(row.get('url') or '').split('?')[0].rstrip('/')
    if seen['link'].startswith('https://') and old != seen['link']:
        _new_link(aid, old, seen['link'], db_path)
    if before is not None and seen['price'] != before['price'] and type(seen['price'][0]) is int:
        price_writer._remember(aid, seen['price'][0], db_path, products_dir)


def _new_link(aid, old, new, db_path):
    import tg_listed
    good, _why = tg_listed.validate_url(new)
    if not good:
        return
    with tg_listed._connect(db_path) as conn:                          # the day of listing stays: codes and tests count from it
        conn.execute('UPDATE listed_packs SET store_url=? WHERE approval_id=?', (good, aid))
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.execute('UPDATE gumroad_attempts SET url=? WHERE aid=?', (good, aid))
        for table in ('gumroad_bundles', 'sell_test_sample_links'):
            if table in have and old:
                conn.execute(f'UPDATE {table} SET url=? WHERE url=?', (good, old))


# ---- offer codes ----------------------------------------------------------------------------------------------------------------
def _end(code):
    from gumroad_offers import moment
    try:
        return moment(code.get('expires_at')).isoformat()
    except (ValueError, TypeError, AttributeError):
        return ''


def _codes(client, pid, aid, db_path, now):
    """([[name, end]], what is wrong with them)."""
    import gumroad_offers
    import newyear_offer
    rows = [c for c in client.list_offer_codes(pid) if isinstance(c, dict)]
    shown = {str(c.get('name') or c.get('code') or '').upper(): _end(c) for c in rows}
    wrong = []
    with auto.connect(db_path) as conn:
        gumroad_offers.schema(conn)
        launch = conn.execute("SELECT name,expires FROM gumroad_launch_offers WHERE aid=? AND state='active'", (aid,)).fetchone()
        if launch and gumroad_offers.moment(launch[1]) <= now:
            conn.execute("UPDATE gumroad_launch_offers SET state='expired' WHERE aid=?", (aid,))
        elif launch and launch[0].upper() not in shown:                # buyers must not read about a code that is gone
            conn.execute("UPDATE gumroad_launch_offers SET state='expired' WHERE aid=?", (aid,))
            wrong.append('code')
    season = newyear_offer.state(db_path)
    if season.get('state') == 'ready' and season.get('product_id') == pid and str(season.get('name')).upper() not in shown \
            and gumroad_offers.moment(season['end']) > now:
        newyear_offer._put(season, db_path, state='off')
        wrong.append('code')
    late = launch and shown.get(launch[0].upper(), launch[1]) not in (launch[1], gumroad_offers.moment(launch[1]).isoformat())
    if late or any(not end for end in shown.values()):                 # a code that never ends, or was made longer by hand
        wrong.append('code')
    return sorted([name, end] for name, end in shown.items()), sorted(set(wrong))


def _reads_codes(aid, pid, day, db_path):
    """Every day where the robot has a code of its own, once a week elsewhere."""
    import newyear_offer
    with auto.connect(db_path) as conn:
        import gumroad_offers
        gumroad_offers.schema(conn)
        if conn.execute("SELECT 1 FROM gumroad_launch_offers WHERE aid=? AND state='active'", (aid,)).fetchone():
            return True
    if newyear_offer.state(db_path).get('product_id') == pid:
        return True
    return int(_hash(pid), 16) % 7 == dt.date.fromisoformat(day).weekday()


# ---- questions: each difference is told once ---------------------------------------------------------------------------------------
def asks(db_path=None):
    return auto.get(ASKS, [], db_path) or []


def _ask(aid, pid, what, mark, day, db_path, old=None):
    """mark: the new value, so the same change is never told twice and a later other change is."""
    rows = asks(db_path)
    mark = _hash(json.dumps(mark, sort_keys=True))
    if any(r['pid'] == pid and r['what'] == what and r['mark'] == mark for r in rows):
        return
    rows.append({'aid': aid, 'pid': pid, 'what': what, 'mark': mark, 'day': day, 'told': False, 'old': old})
    auto.put(ASKS, rows[-400:], db_path)


def _forget(pid, what, db_path):
    rows = asks(db_path)
    if any(r['pid'] == pid and r['what'] == what for r in rows):
        auto.put(ASKS, [r for r in rows if (r['pid'], r['what']) != (pid, what)], db_path)


# ---- the daily look -------------------------------------------------------------------------------------------------------------------
def _open(product, aid, seen, before, today, db_path, products_dir):
    """What is still not right on this product and waits for the robot or the owner."""
    folder, role, members = audit.live_folder(product, db_path, products_dir)
    row = audit.audit_product(product, folder, role, members, False)
    out = []
    if not seen['files'] or any(not f[1] for f in seen['files']):
        out.append('files')
    if not row['checks']['cover'] or (before and seen['pictures'] < before['pictures']) or 'previews' in row['missing']:
        out.append('pictures')
    if not row['checks']['tags']:
        out.append('tags')
    if not seen['category']:
        out.append('category')
    if str(product['id']) in today['claims']:
        out.append('claims')
    if str(product['id']) in today['hidden']:
        out.append('hidden')
    if today['refund'] and seen['refund'] is not None and str(seen['refund']) != today['refund'] and role != 'sample':
        out.append('refund')
    return out


def _today(products, day, db_path):
    """Results other daily checks already have, and the names that are there twice."""
    import public_store
    import refund_choice
    truth = repairs.truth_progress(db_path)
    public = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    choice = refund_choice.state(db_path)
    names = {}
    for p in products:
        if _on(p):
            names.setdefault(' '.join(str(p.get('name') or '').casefold().split()), []).append(str(p.get('id')))
    unjudged = 'not judged'
    return {'claims': {r['id'] for r in truth.get('left') or [] if unjudged not in r['reason']} if truth.get('day') == day else set(),
            'hidden': {str(r.get('id')) for r in public.get('hidden') or []} if public.get('day') == day else set(),
            'refund': choice.get('want') if choice.get('done') and choice.get('how') == 'products' else '',
            'twins': {pid for ids in names.values() if len(ids) > 1 for pid in ids}}


def _missing(client, row, shown):
    """'gone' | 'off' | '' for a product the robot believes to be for sale but that is not in the list of live products."""
    listed = shown.get(str(row['product_id']))
    if listed is not None:
        return '' if _on(listed) else 'gone' if listed.get('deleted') else 'off'
    try:
        product = client.get_product(str(row['product_id']))
    except APIError as exc:
        return 'gone' if exc.status == 404 else ''                     # any other answer says nothing about the product
    return '' if _on(product) else 'gone' if product.get('deleted') else 'off'


def run(db_path=None, now=None, client=None, products_dir=None, seconds=SECONDS):
    """Compare the shop with the book, a part per robot run until the day is complete. Returns the open differences {pid: [codes]} or None."""
    import store_write
    now = now or dt.datetime.now(dt.timezone.utc)
    now = now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)
    day = auto.local_day(now)
    state = auto.get(KEY, {}, db_path) or {}
    client = client or store_write.client_for(db_path)
    if client is None:
        return None
    products_dir = auto.selltest.products_root(products_dir)
    repaired = _wishes(client, db_path, products_dir, now)
    if repaired and state.get('day') == day:                           # these are looked at once more today
        state = dict(state, seen=[pid for pid in state['seen'] if pid not in repaired], complete=False)
    if state.get('day') == day and state.get('complete'):
        return state.get('open')
    if state.get('day') != day:
        last = {**(state.get('last') or {}), **dict.fromkeys(state.get('seen') or [], state.get('day') or '')}      # Y6: a slow shop: the product not looked at for the longest time comes first
        state = {'day': day, 'last': last, 'seen': [], 'open': {}, 'total': 0, 'complete': False}
    until = time.monotonic() + seconds
    try:
        products = client.list_products()
    except APIError as exc:
        auto.put(KEY, dict(state, error=str(exc)[:80]), db_path)
        return None
    state.pop('error', None)
    if any(not isinstance(p, dict) or not p.get('id') for p in products):
        return None
    shown = {str(p['id']): p for p in products}
    records = auto.records(db_path)
    if not _missing_products(client, records, shown, state, day, db_path):
        auto.put(KEY, state, db_path)
        return None
    records, today, kept = auto.records(db_path), _today(products, day, db_path), book(db_path)
    by_pid = {str(r['product_id']): (aid, r) for aid, r in records.items() if r['product_id']}
    live = sorted((p for p in products if _on(p)), key=lambda p: (state.get('last') or {}).get(str(p['id']), ''))
    state['last'] = {pid: when for pid, when in (state.get('last') or {}).items() if pid in shown}
    for item in live:
        pid = str(item['id'])
        if pid in state['seen']:
            continue
        if time.monotonic() > until:
            auto.put(KEY, state, db_path)
            return None
        aid, row = by_pid.get(pid, (None, None))
        if aid is None:                                                # the owner's own product: only a stolen name matters
            if pid in today['twins'] and any(other in by_pid for other in _same_name(pid, products)):
                _ask(None, pid, 'twin', item.get('name'), day, db_path)
                state['open'][pid] = ['twin']
            state['seen'].append(pid)
            continue
        try:
            product = auto.read_page(client, pid)
            before = kept.get(pid)
            codes, wrong = before[1].get('codes') if before else None, []
            if _reads_codes(aid, pid, day, db_path):
                codes, wrong = _codes(client, pid, aid, db_path, now)
        except APIError:
            continue                                                   # not read: the next run tries again
        if not _on(product):
            continue
        state['open'].pop(pid, None)
        found = _one(product, aid, row, before, codes, wrong, day, today, db_path, products_dir, now)
        if found:
            state['open'][pid] = found
        state['seen'].append(pid)
    state['total'] = len(live)
    state['complete'] = {str(p['id']) for p in live} <= set(state['seen'])
    if state['complete']:
        import money_watch
        ids = {str(p['id']) for p in live}
        state['open'] = {pid: codes for pid, codes in state['open'].items() if pid in ids}
        if live:
            money_watch.save('G2', len(live) - len(state['open']), len(live), db_path, now)
    auto.put(KEY, state, db_path)
    return state['open'] if state['complete'] else None


def _same_name(pid, products):
    name = lambda p: ' '.join(str(p.get('name') or '').casefold().split())
    mine = next(name(p) for p in products if str(p['id']) == pid)
    return [str(p['id']) for p in products if _on(p) and str(p['id']) != pid and name(p) == mine]


def _missing_products(client, records, shown, state, day, db_path):
    """Correct what is not for sale any more. False = too much is missing at once to be believed."""
    listed = [(aid, r) for aid, r in records.items() if r['state'] == 'listed' and r['product_id']]
    away = [(aid, r) for aid, r in listed if not _on(shown.get(str(r['product_id'])) or {})]
    states = {aid: _missing(client, r, shown) for aid, r in away}
    away = [(aid, r) for aid, r in away if states[aid]]
    if len(away) > MASS and len(away) * 3 > len(listed) and auto.get(KEY + '_believe', '', db_path) != day:
        _ask(None, 'shop', 'many', sorted(aid for aid, _r in away), day, db_path)
        import money_watch
        money_watch.save('G2', len(listed) - len(away), len(listed), db_path)
        state['many'] = len(away)
        return False
    state.pop('many', None)
    for aid, row in away:
        _believe_off(aid, db_path)
        _ask(aid, str(row['product_id']), states[aid], day, day, db_path)
    for aid, row in records.items():
        if row['state'] == 'disabled' and row['product_id'] and _on(shown.get(str(row['product_id'])) or {}):
            product = shown[str(row['product_id'])]                    # turned on by hand: it is for sale, so the book says so
            if auto._record_live(dict(row, title=product.get('name') or row['title']), link(product), db_path, None, None):
                with auto.connect(db_path) as conn:
                    conn.execute("UPDATE gumroad_attempts SET state='listed',url=? WHERE aid=?", (link(product), aid))
                _ask(aid, str(row['product_id']), 'on', day, day, db_path)
    return True


def _one(product, aid, row, before, codes, wrong, day, today, db_path, products_dir, now):
    pid, seen = str(product['id']), picture(product, codes)
    old = before[1] if before else None
    if old is not None:
        for field in changed_by_hand(old, seen, own_writes(pid, before[0], db_path)):
            if field == 'files' and not seen['files']:
                continue                                               # an empty product is a fault, not a wish (_open below)
            keep = {'name': old['name'], 'price': old['price'], 'tags': old['tags'], 'files': old['files']}.get(field)
            if field == 'words':
                keep = zlib.decompress(before[2]).decode()
            _ask(aid, pid, field, seen[field], day, db_path, keep)
        if replaced(pid, old, zlib.decompress(before[2]).decode(), db_path):
            _ask(aid, pid, 'fixed', [seen['name'], seen['words'], day], day, db_path)
    for what in wrong:
        _ask(aid, pid, what, codes, day, db_path)
    _believe(aid, row, product, seen, old, db_path, products_dir, now)
    out = _open(product, aid, seen, old, today, db_path, products_dir)
    if pid in today['twins']:
        out.append('twin')
    if 'files' in out:                                                 # buyers would pay and get nothing: told again after every new loss
        _ask(aid, pid, 'nofile', 0, day, db_path)
        if _files_allowed(db_path):
            _wish(aid, pid, 'files', day, db_path)
    else:
        _forget(pid, 'nofile', db_path)
    if out and 'pictures' in out and old:
        seen['pictures'] = max(seen['pictures'], old['pictures'])      # stays open until the pictures are back
    _write_book(product, dict(seen, marks=_marks(db_path)), day, db_path)
    return out


# ---- the way back: only through the guarded queue ------------------------------------------------------------------------------------------
def _files_allowed(db_path):
    import file_upgrade
    return file_upgrade.enabled(db_path)


def _wish(aid, pid, what, day, db_path):
    rows = auto.get(WISHES, [], db_path) or []
    if not any(r['pid'] == pid and r['what'] == what for r in rows):
        rows.append({'aid': aid, 'pid': pid, 'what': what, 'day': day, 'tries': 0})
        auto.put(WISHES, rows, db_path)


def _wishes(client, db_path, products_dir, now):
    """At most the shared three products a day; what does not fit today waits. Returns the products that are right again."""
    import store_write
    rows = auto.get(WISHES, [], db_path) or []
    if not rows or not repairs.allowed(db_path) or store_write.waiting(db_path):
        return set()
    left, changed = [], set()
    for wish in rows:
        old = next((r['old'] for r in reversed(asks(db_path)) if r['pid'] == wish['pid'] and r['what'] == wish['what']), None)
        try:
            product = client.get_product(wish['pid'])
            if wish['what'] == 'files':
                done = _files_back(client, product, wish['aid'], db_path, products_dir, now)
            elif wish['what'] == 'codes':
                done = _codes_away(client, wish['pid'], wish['names'], db_path, now)
            else:
                field = {'words': 'description'}.get(wish['what'], wish['what'])
                same = (lambda p, f=field, v=old: _tags(p.get(f)) == _tags(v)) if field == 'tags' else (lambda p, f=field, v=old: p.get(f) == v)
                done = store_write.change(client, product, {field: old}, same, {field: old}, db_path, now) if old else 'no'
        except store_write.ERRORS:
            done = 'unclear'
        if done in ('done', 'same'):
            changed.add(wish['pid'])
        elif done in ('full', 'off'):
            left.append(wish)
        elif done == 'unclear' and wish['tries'] + 1 < TRIES:          # looked at again tomorrow; the ledger never sends the same twice a day
            left.append(dict(wish, tries=wish['tries'] + 1))
        if store_write.waiting(db_path):
            left += rows[rows.index(wish) + 1:]
            break
    auto.put(WISHES, left, db_path)
    return changed


def endless(db_path=None):
    """{number: [code names]} of the codes that never end, as the last look saw them."""
    with _connect(db_path) as conn:
        rows = conn.execute('SELECT product_id,seen FROM shop_book').fetchall()
    by_pid = {str(r['product_id']): aid for aid, r in auto.records(db_path).items() if r['state'] == 'listed'}
    found = {by_pid[pid]: [name for name, end in json.loads(seen).get('codes') or [] if not end] for pid, seen in rows if pid in by_pid}
    return {aid: names for aid, names in sorted(found.items()) if names}


def end_codes(aid, db_path=None, now=None):
    """The owner said it twice (look, then end): these names go with the next run. Returns the names."""
    names, rows = endless(db_path).get(aid, []), auto.get(WISHES, [], db_path) or []
    pid = str((auto.records(db_path).get(aid) or {}).get('product_id'))
    if names and not any(r['pid'] == pid and r['what'] == 'codes' for r in rows):
        auto.put(WISHES, rows + [{'aid': aid, 'pid': pid, 'what': 'codes', 'names': names, 'day': auto.local_day(now), 'tries': 0}], db_path)
    return names


def _codes_away(client, pid, names, db_path, now):
    """Only a code the owner was shown, and only while it still has no last day."""
    def there():
        return [c for c in client.list_offer_codes(pid) if isinstance(c, dict) and str(c.get('name') or c.get('code') or '').upper() in names and not _end(c)]
    codes, day = there(), auto.local_day(now)
    if not codes:
        return 'same'
    with repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = repairs.used_products(conn, day)
        if pid not in used and len(used) >= 3:
            return 'full'
        conn.execute("INSERT OR IGNORE INTO listing_repairs(key,product_id,day,state,expected,reported) VALUES(?,?,?,'done','{}',1)", (f'codeend:{pid}:{day}', pid, day))
    for code in codes:
        client.delete_offer_code(pid, code['id'])
    return 'unclear' if there() else 'done'


def _files_back(client, product, aid, db_path, products_dir, now):
    """The very file buyers were promised (same digest as at the upload), and only while the shop has none or another one."""
    import file_upgrade
    folder, _role, _members = audit.live_folder(product, db_path, products_dir)
    archive = folder / file_upgrade.FILE_NAME if folder else None
    if archive is None or not archive.is_file() or archive.is_symlink():
        return 'no'
    digest, size = file_upgrade.digest(archive), archive.stat().st_size
    known = {auto.get(f'upload_digest_{aid}', '', db_path)} | {r['new_hash'] for r in file_upgrade.receipts(db_path) if r['aid'] == aid and r['state'] == 'done'}
    files = product.get('files') or []
    if digest not in known or len(files) > 1 or file_upgrade._is_owners(product):
        return 'no'
    if files and files[0].get('size') == size:
        return 'same'
    pid, day = str(product['id']), auto.local_day(now)
    with repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = repairs.used_products(conn, day)
        if pid not in used and len(used) >= file_upgrade.MAX_PER_DAY:
            return 'full'
        key = f'fileback:{pid}:{day}'
        if conn.execute('SELECT 1 FROM listing_repairs WHERE key=?', (key,)).fetchone():
            return 'unclear'
        conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected,reported) VALUES(?,?,?,'file','',1)", (key, pid, day))
    before = file_upgrade._untouched(product)
    after = client.replace_files(pid, archive, file_upgrade.FILE_NAME)
    if file_upgrade._untouched(after) != before:
        auto.put(file_upgrade.SWITCH, False, db_path)                  # more than the file changed: stop at once
        return 'no'
    return 'done'


def back(aid, db_path=None, now=None):
    """The owner wants the robot's earlier version of this product again. Returns the words for the parts, or [] (nothing to undo)."""
    import price_writer
    day, done = auto.local_day(now), []
    rows = asks(db_path)
    latest = {}
    for row in rows:
        if row['aid'] == aid and row['what'] in BACK and not row.get('closed'):
            latest[row['what']] = row
    for what, row in latest.items():
        if what == 'gone':
            with auto.connect(db_path) as conn:                        # a new product of the same pack, with every check of a new listing
                conn.execute("UPDATE gumroad_attempts SET state='failed',tries=0,product_id=NULL,url=NULL WHERE aid=? AND state='disabled'", (aid,))
        elif what == 'price':
            now_price = next((json.loads(seen)['price'][0] for seen, in _seen_rows(row['pid'], db_path)), None)
            if now_price is None or not price_writer.say_yes({aid: [now_price, row['old'][0]]}, db_path, now):
                continue
        elif what != 'off':
            _wish(aid, row['pid'], 'files' if what == 'nofile' else what, day, db_path)
        row['closed'] = day
        done.append(what)
    auto.put(ASKS, rows, db_path)
    return done


def _seen_rows(pid, db_path):
    with _connect(db_path) as conn:
        return conn.execute('SELECT seen FROM shop_book WHERE product_id=?', (pid,)).fetchall()


def believe(db_path=None, now=None):
    """The owner says: yes, these products are really gone."""
    auto.put(KEY + '_believe', auto.local_day(now), db_path)


# ---- words -------------------------------------------------------------------------------------------------------------------------------------
def _names(rows, limit=5):
    parts = list(dict.fromkeys((f"#{r['aid']} " if r['aid'] is not None else '') + WORDS[r['what']] for r in rows))
    return ', '.join(parts[:limit]) + (f' +{len(parts) - limit}' if len(parts) > limit else '')


def evening_line(db_path=None, now=None):
    """What a person changed, told once and without amounts."""
    new = [r for r in asks(db_path) if not r['told']]
    return 'Shop lo marindi: ' + _names(new, 4) + ' (/shopday)' if new else ''


def mark_reported(db_path=None):
    rows = asks(db_path)
    if any(not r['told'] for r in rows):
        auto.put(ASKS, [dict(r, told=True) for r in rows], db_path)


def card(db_path=None, now=None):
    """/shopday: at most five lines."""
    state = auto.get(KEY, {}, db_path) or {}
    if not state:
        return 'Shop inka chudaledu; next robot run lo chustanu.\nNext: /shopday'
    if state.get('many'):
        return (f"Shop lo {state['many']} products okesari kanipinchatledu. Nenu emi marchaledu.\n"
                'Meere teesesara? Ayithe /shopday nijam pampandi.\nNext: /shopday nijam')
    problems = state.get('open') or {}
    if state.get('complete'):
        lines = [f"Shop, robot book ({state['day']}): {state['total'] - len(problems)}/{state['total']} sari."]
    else:
        lines = [f"Shop chustunnanu ({state['day']}): {len(state.get('seen') or [])} ayyayi" + ('; shop answer raaledu, malli chustanu.' if state.get('error') else '.')]
    by_pid = {str(r['product_id']): aid for aid, r in auto.records(db_path).items()}
    left = [{'aid': by_pid.get(pid), 'what': code} for pid, codes in sorted(problems.items()) for code in codes]
    if left:
        lines.append('Inka sari kaanivi: ' + _names(left) + '.')
    recent = [r for r in asks(db_path) if not r.get('closed') and r['what'] in BACK and r['aid'] is not None]
    if recent:
        lines.append('Mee chetha marinavi: ' + _names(recent[-5:]) + '. Alage unchutanu.')
        lines.append(f"Next: /shopday back {recent[-1]['aid']} (robot paatadi malli pettali ante)")
    else:
        never = endless(db_path)
        if never:
            lines.append('End date leni code: ' + ', '.join(f'#{aid}' for aid in list(never)[:5]) + '.')
        lines.append(f'Next: /shopday code {next(iter(never))}' if never else 'Next: /listed')
    return '\n'.join(lines)
