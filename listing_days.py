"""Y6-C: the way of a pack from idea to shop as ONE map, and the gate 'two listings on every day a good pack waited' (G3).

  run()      once per robot run: where is every pack, since when, why; and today's line of the day book. Reads the database, changes no pack.
  still()    packs that stand longer in one state than allowed, each with one plain sentence
  gate       a finished day is good when two products were listed, or when no good pack waited from one evening to the next
"""
import datetime as dt
import json

import gumroad_autolist as auto

WINDOW, SLOTS = 14, 2
# state: (days a pack may stay, who moves it on, what the owner reads). None = may stay for ever.
MAP = {
    'review': (3, 'robot', 'AI check kosam waiting'),
    'approval': (3, 'robot', '24 ganta rule leda mee yes kosam waiting'),
    'refused': (None, '', 'rule check lo vaddu ani vachindi'),
    'council': (3, 'robot', 'AI council answer kosam waiting'),
    'build': (3, 'robot', 'files tayaru avutunnayi'),
    'repair': (3, 'robot', 'files sari avutunnayi'),
    'held': (3, 'robot', 'files lo thappu undi, robot sari chestundi'),
    'parked': (None, '', 'chala sarlu kudaraledu, pakkana pettanu'),
    'title': (3, 'robot', 'ade peru shop lo undi, kotha peru kavali'),
    'words': (3, 'robot', 'page matalu files tho kalavaledu'),
    'ready': (21, 'robot', 'ready, shop ki turn kosam waiting'),
    'again': (3, 'robot', 'okasari kudaraledu, malli try'),
    'tried': (None, 'owner', '2 sarlu kudaraledu'),
    'unclear': (3, 'robot', 'shop answer clear ga raaledu'),
    'listed': (None, '', 'shop lo undi'),
    'off': (None, '', 'shop lo OFF'),
}
STEPS = {   # every allowed step; anything else on the map is a fault of the robot
    None: set(MAP), 'review': {'approval', 'refused', 'council', 'build'}, 'approval': {'refused', 'council', 'build', 'review', 'ready', 'listed', 'held', 'repair', 'title', 'words'},
    'refused': {'approval', 'build', 'council', 'review'}, 'council': {'build', 'repair', 'refused', 'held', 'ready', 'parked', 'title', 'words', 'approval', 'listed'},
    'build': {'council', 'repair', 'held', 'ready', 'refused', 'parked', 'title', 'words', 'listed', 'approval'},
    'repair': {'build', 'council', 'held', 'ready', 'parked', 'refused', 'title', 'words', 'listed', 'approval'},
    'held': {'ready', 'repair', 'build', 'council', 'parked', 'refused', 'title', 'words', 'listed'}, 'parked': {'ready', 'repair', 'build', 'council', 'held', 'refused', 'listed'},
    'title': {'ready', 'words', 'listed', 'held', 'repair', 'again', 'unclear', 'refused'}, 'words': {'ready', 'title', 'listed', 'held', 'repair', 'again', 'unclear', 'refused'},
    'ready': {'listed', 'title', 'words', 'again', 'unclear', 'held', 'repair', 'tried', 'refused', 'council'}, 'again': {'listed', 'tried', 'title', 'words', 'unclear', 'ready', 'held', 'repair'},
    'tried': {'listed', 'again', 'off'}, 'unclear': {'listed', 'again', 'tried', 'off'}, 'listed': {'off'}, 'off': {'listed', 'again', 'unclear'},
}


def _tables(conn):
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def ways(db_path=None):
    """{pack: (state, reason)} of every product Draft, from the database alone."""
    import auto_approve
    import product_pipeline
    import tg_listed
    listed, out = set(tg_listed.listed_ids(db_path)), {}
    product_pipeline.connect(db_path).close()
    with auto.connect(db_path) as conn:
        have = _tables(conn)
        extra = {r[0] for table in ('gumroad_samples', 'gumroad_bundles') if table in have for r in conn.execute(f'SELECT aid FROM {table}')}
        drafts = conn.execute("SELECT id,kind,title,payload,status,reason,review FROM approvals WHERE kind='public_draft'").fetchall()
        builds = dict((r[0], (r[1], r[2])) for r in conn.execute('SELECT approval_id,status,note FROM product_builds')) if 'product_builds' in have else {}
        sent = {r[0]: (r[1], r[2]) for r in conn.execute('SELECT approval_id,status,reason FROM product_deliveries')}
        tries = {r[0]: (r[1], r[2]) for r in conn.execute('SELECT aid,state,tries FROM gumroad_attempts')}
        held = {}
        for key, value in conn.execute("SELECT key,value FROM gumroad_settings WHERE key LIKE 'truth_hold_%' OR key LIKE 'text_hold_%' OR key LIKE 'retitle_needed_%'"):
            aid = key.rsplit('_', 1)[-1]
            row = json.loads(value) if value else None
            if aid.isdigit() and row:
                held[int(aid)] = str((row.get('reasons') or [''])[0]) if isinstance(row, dict) else held.get(int(aid), 'same title as another listing')
    for aid, kind, title, payload, status, reason, review in drafts:
        if aid in extra or not auto_approve.is_product_draft({'kind': kind, 'title': title, 'payload': payload}):
            continue
        build, shelf, attempt = builds.get(aid, ('', '')), sent.get(aid, ('', '')), tries.get(aid)
        if aid in listed or attempt and attempt[0] == 'listed':
            found = ('listed', '')
        elif attempt and attempt[0] == 'disabled':
            found = ('off', '')
        elif attempt and attempt[0] in ('working', 'uncertain'):
            found = ('unclear', '')
        elif attempt and attempt[0] == 'failed' and attempt[1] >= 2:
            found = ('tried', '')
        elif status == 'pending':
            found = ('approval', '') if review else ('review', '')
        elif status != 'approved':
            found = ('refused', reason)
        elif shelf[0] == 'parked':
            found = ('parked', shelf[1])
        elif shelf[0] == 'waiting_ai':
            found = ('council', shelf[1])
        elif build[0] == 'needs_fix':
            found = ('held', build[1])
        elif shelf[0] in ('ready', 'prepared'):
            if aid in held:
                found = ('title' if 'title as another' in held[aid] or 'same title' in held[aid] else 'words', held[aid])
            else:
                found = ('again', '') if attempt else ('ready', '')
        elif shelf[0] == 'retry':
            found = ('repair', shelf[1])
        else:
            found = ('build', '')
        out[int(aid)] = (found[0], ' '.join(str(found[1] or '').split())[:160])
    return out


def _book(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS pack_way (aid INTEGER PRIMARY KEY, state TEXT, since TEXT, reason TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS listing_day_book (day TEXT PRIMARY KEY, ready TEXT, listed INTEGER, on_sale INTEGER)')


def run(db_path=None, now=None):
    """Write today's line and move every pack on the map. Returns the packs that stand still."""
    day, found = auto.local_day(now), ways(db_path)
    ready = sorted(aid for aid, (state, _why) in found.items() if state in ('ready', 'again'))
    with auto.connect(db_path) as conn:
        _book(conn)
        old = {aid: (state, since) for aid, state, since in conn.execute('SELECT aid,state,since FROM pack_way')}
        conn.executemany('INSERT OR REPLACE INTO pack_way VALUES(?,?,?,?)',
                         [(aid, state, old[aid][1] if aid in old and old[aid][0] == state else day, why) for aid, (state, why) in found.items()])
        listed = conn.execute('SELECT COUNT(*) FROM gumroad_success WHERE day=?', (day,)).fetchone()[0]
        conn.execute('INSERT OR REPLACE INTO listing_day_book VALUES(?,?,?,?)', (day, json.dumps(ready), listed, int(auto.enabled(db_path))))
        conn.execute('DELETE FROM listing_day_book WHERE day<?', ((dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat(),))
    good, total = measured(db_path, now)
    if total:
        import money_watch
        money_watch.save('G3', good, total, db_path, now)
    return still(db_path, now)


def measured(db_path=None, now=None):
    """(good days, finished days known) of the last fourteen. A day without a robot run or with Autolist OFF is not known."""
    today = dt.date.fromisoformat(auto.local_day(now))
    with auto.connect(db_path) as conn:
        _book(conn)
        rows = {r[0]: (set(json.loads(r[1])), r[2], r[3]) for r in conn.execute('SELECT day,ready,listed,on_sale FROM listing_day_book')}
    good = total = 0
    for back in range(1, WINDOW + 1):
        day, before = (today - dt.timedelta(days=back)).isoformat(), (today - dt.timedelta(days=back + 1)).isoformat()
        if day not in rows or before not in rows or not rows[day][2]:
            continue
        total += 1
        good += rows[day][1] >= SLOTS or not rows[before][0] & rows[day][0]
    return good, total


def still(db_path=None, now=None, more_than=None):
    """[(pack, state, days, reason)] that stay longer than the map allows, the longest first."""
    today, out = dt.date.fromisoformat(auto.local_day(now)), []
    with auto.connect(db_path) as conn:
        _book(conn)
        rows = conn.execute('SELECT aid,state,since,reason FROM pack_way').fetchall()
    for aid, state, since, reason in rows:
        limit, days = MAP[state][0], (today - dt.date.fromisoformat(since)).days
        if limit is not None and days > (limit if more_than is None else more_than):
            out.append((aid, state, days, reason))
    return sorted(out, key=lambda r: (-r[2], r[0]))


def stock(db_path=None):
    """Good packs that wait for their turn."""
    return sum(state in ('ready', 'again') for state, _why in ways(db_path).values())
