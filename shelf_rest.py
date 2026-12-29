"""Y6-C-3: when does a product rest, come back, leave? One rule for the whole shop. OFF until the owner says /golive rest on.

  rest    nobody opened it in 60 days (known numbers only), its season is over, or the year in its name is over
  back    its season begins, or it was made better while it rested; only on a day when no new pack needs the place
  leave   it rested twice, or half a year without a reason to come back: it stays off and is not looked at again. Nothing is ever deleted.

Never rests: a product sold in the last 180 days, a pack inside a live bundle, the full version of a live free sample (the link stands inside the sample's PDF), a bundle, a product younger than 60 days, one whose numbers are
not known, and never the last twelve products. One product a day, inside the shared three changes a day; coming back uses one of the two listings.
"""
import datetime as dt
import re

import gumroad_autolist as auto

SWITCH = 'shelf_rest_on'
QUIET, SOLD, LEAVE, LEAST = 60, 180, 183, 12
# words in the name, first day of rest, day it comes back (six weeks before buyers look for it)
SEASONS = ((r'christmas|advent|holiday gift|gift list', (1, 15), (8, 20)), (r'valentine', (2, 20), (12, 20)), (r'halloween', (11, 5), (8, 15)))


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def switch(on, db_path=None):
    auto.put(SWITCH, bool(on), db_path)


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS shelf_rest (aid INTEGER PRIMARY KEY, state TEXT, why TEXT, since TEXT, times INTEGER NOT NULL DEFAULT 0, '
                 'file TEXT, told INTEGER NOT NULL DEFAULT 0)')
    return conn


def rows(db_path=None):
    with connect(db_path) as conn:
        return {r[0]: dict(zip(('state', 'why', 'since', 'times', 'file', 'told'), r[1:]))
                for r in conn.execute('SELECT aid,state,why,since,times,file,told FROM shelf_rest')}


def out_of_season(title, day):
    """'year' (never comes back by itself), 'season', or ''."""
    years = [int(y) for y in re.findall(r'\b(20\d\d)\b', str(title))]
    if years and max(years) < day.year:
        return 'year'
    for words, first, back in SEASONS:
        if re.search(words, str(title), re.I):
            today = (day.month, day.day)
            return 'season' if (first <= today < back if first < back else today >= first or today < back) else ''
    return ''


def _file(aid, products_dir=None):
    import file_upgrade
    folder = file_upgrade._upload_folder(aid, products_dir)
    return file_upgrade.digest(folder / file_upgrade.FILE_NAME) if folder else ''


def _live(db_path=None, now=None):
    """[(aid, title, listed day)] of single paid packs, and the packs that a live bundle or a live free sample leads to."""
    import gumroad_bundles
    import gumroad_samples
    import selltest_auto
    import store_write
    import tg_listed
    records = auto.records(db_path)
    bundles = gumroad_bundles.rows(db_path)
    inside = {m for b in bundles if (records.get(b['aid']) or {}).get('state') == 'listed' for m in b['members']}
    inside |= {s['parent'] for s in gumroad_samples.rows(db_path) if (records.get(s['aid']) or {}).get('state') == 'listed'}
    since = {r['id']: selltest_auto.listed_day(r['listed_ts']) for r in tg_listed.all_listed(db_path)}
    single = [(aid, title, since[aid]) for aid, _pid, title in store_write.targets(db_path, now) if aid in since and aid not in {b['aid'] for b in bundles}]
    return sorted(single), inside


def candidates(db_path=None, now=None):
    """[(aid, title, why)] that should rest today, the clearest reason first."""
    import keep_or_stop
    day = dt.date.fromisoformat(auto.local_day(now))
    single, inside = _live(db_path, now)
    out = []
    for aid, title, listed in single:
        if aid in inside or (day - listed).days < QUIET:
            continue
        if keep_or_stop.sold(aid, (day - dt.timedelta(days=SOLD)).isoformat(), day.isoformat(), db_path):
            continue
        why = out_of_season(title, day)
        if not why:
            seen, _checkouts = keep_or_stop.opened(aid, (day - dt.timedelta(days=QUIET)).isoformat(), day.isoformat(), len(single), db_path)
            why = 'quiet' if seen == 0 else ''
        if why:
            out.append((aid, title, why))
    return sorted(out, key=lambda r: (('year', 'season', 'quiet').index(r[2]), r[0]))


def _save(aid, state, why, day, db_path, times, file='', told=0):
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO shelf_rest VALUES(?,?,?,?,?,?,?)', (aid, state, why, day, times, file, told))


def run(db_path=None, now=None, client=None, products_dir=None):
    """Once per robot run, at most one product a day. Returns (what, aid) or None."""
    import store_write
    if not is_on(db_path) or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return None
    day = auto.local_day(now)
    if auto.get('shelf_rest_day', '', db_path) == day:
        return None
    client = client or store_write.client_for(db_path)
    if client is None:
        return None
    today, kept, records = dt.date.fromisoformat(day), rows(db_path), auto.records(db_path)
    for aid, row in kept.items():                                      # leaving is only a note: nothing changes in the shop
        if row['state'] == 'rest' and (records.get(aid) or {}).get('state') == 'listed':
            _save(aid, 'back', 'owner', day, db_path, row['times'])    # the owner brought it back himself
        elif row['state'] == 'rest' and (today - dt.date.fromisoformat(row['since'])).days > LEAVE + (182 if row['why'] == 'season' else 0):
            _save(aid, 'left', row['why'], day, db_path, row['times'], row['file'] or '', told=row['told'])     # nothing new for the owner
    back = _come_back(rows(db_path), records, today, db_path, products_dir, now, client)
    if back:
        auto.put('shelf_rest_day', day, db_path)
        return 'back', back
    if len(records) and sum(r['state'] == 'listed' for r in records.values()) <= LEAST:
        return None
    for aid, _title, why in candidates(db_path, now):
        times = (kept.get(aid) or {}).get('times', 0)
        if kept.get(aid, {}).get('state') == 'back' and (today - dt.date.fromisoformat(kept[aid]['since'])).days < QUIET:
            continue                                                   # it came back: sixty days of peace first
        if not _off(aid, db_path, products_dir, now, client):
            return None
        _save(aid, 'left' if times >= 1 else 'rest', why, day, db_path, times + 1, _file(aid, products_dir))
        auto.put('shelf_rest_day', day, db_path)
        return 'rest', aid
    return None


def _off(aid, db_path, products_dir, now, client):
    import store_write
    pid, day = str(auto.records(db_path)[aid]['product_id']), auto.local_day(now)
    with store_write.repairs.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = store_write.repairs.used_products(conn, day)
        if pid not in used and len(used) >= store_write.DAILY:
            return False
        conn.execute('INSERT OR IGNORE INTO listing_repairs(key,product_id,day,state,expected,reported) VALUES(?,?,?,?,?,1)', (f'{pid}:rest:{day}', pid, day, 'done', '{}'))
    auto.change_listing(aid, False, db_path, products_dir, now, client)
    return auto.records(db_path)[aid]['state'] == 'disabled'


def _come_back(kept, records, today, db_path, products_dir, now, client):
    import listing_days
    resting = [(aid, r) for aid, r in sorted(kept.items()) if r['state'] == 'rest' and (records.get(aid) or {}).get('state') == 'disabled']
    if not resting or auto.listed_today(db_path, now) + listing_days.stock(db_path) >= listing_days.SLOTS:
        return None                                                    # a new pack needs the place more
    for aid, row in resting:
        title = records[aid]['title']
        better = bool(row['file']) and _file(aid, products_dir) not in ('', row['file'])
        if out_of_season(title, today) or not (row['why'] == 'season' or better):
            continue
        auto.change_listing(aid, True, db_path, products_dir, now, client)
        if auto.records(db_path)[aid]['state'] == 'listed':
            _save(aid, 'back', row['why'], today.isoformat(), db_path, row['times'])
            return aid
    return None


WHY = {'quiet': '60 rojulu evaru chudaledu', 'season': 'season aipoyindi', 'year': 'aa year aipoyindi', 'owner': 'meeru pettaru'}


def evening_line(db_path=None, now=None):
    new = [(aid, r) for aid, r in sorted(rows(db_path).items()) if not r['told'] and r['why'] != 'owner']
    if not new:
        return ''
    aid, row = new[0]
    words = 'malli shop lo undi' if row['state'] == 'back' else f"rest lo undi: {WHY[row['why']]}"
    return f"#{aid} {words}" + (f' (+{len(new) - 1})' if len(new) > 1 else '') + ('' if row['state'] == 'back' else f'; /relist {aid}')


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute('UPDATE shelf_rest SET told=1')


def card(db_path=None, now=None):
    kept = rows(db_path)
    resting = [f'#{aid}' for aid, r in sorted(kept.items()) if r['state'] in ('rest', 'left')]
    line = 'Rest rule ' + ('ON' if is_on(db_path) else 'OFF') + ': evaru chudani, season aipoyina product rest teesukuntundi (rojuki 1).'
    lines = [line, 'Delete eppudu cheyanu; bundle lo unnavi, ammudaina vi muttanu.']
    if resting:
        lines.append('Ippudu rest lo: ' + ', '.join(resting[:8]) + (f' +{len(resting) - 8}' if len(resting) > 8 else '') + '.')
    elif not is_on(db_path):
        lines.append(f'Ippudu ON chesthe {len(candidates(db_path, now))} products ki turn vastundi.')
    lines.append('Next: /golive rest ' + ('off' if is_on(db_path) else 'on'))
    return '\n'.join(lines)
