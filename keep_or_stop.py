"""U6-H-1: once a week per product: opened -> checkout -> sold, without our own visits, and ONE action.

Too few real visits: 'early', with the number still needed. NEED = 100: after 100 real visits and no sale the true rate is
most likely under 3 in 100 (the "rule of three"), before that nobody can know. The robot changes nothing here by itself:
  picture  /pics N        line  /keep line N (our own first sentence, read back, /keep undo N)
  price    /prices        bundle  this pack goes first into the next kit        off  /unlist N
Views come from the store when it gives them, else from the numbers the owner pasted (/keep N views 40 checkouts 2).
run() is also the daily start of the other U6 parts; each has its own switch and shares the 3 product changes a day.
"""
import datetime as dt
import html
import math

import gumroad_autolist as auto

NEED, CHECKOUTS, DAYS = 100, 5, 90
LADDER = ('picture', 'line', 'price', 'bundle', 'off')
PARTS = (('price_writer', 'run'), ('second_pack', 'run'), ('shelf', 'run'), ('shop_extras', 'run'), ('shelf_rest', 'run'))
NEWS = ('price_writer', 'shelf', 'second_pack', 'shop_extras', 'shelf_rest')
BUNDLE_FIRST = 'keep_bundle_first'


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS keep_counts (day TEXT, aid INTEGER, views INTEGER, checkouts INTEGER, PRIMARY KEY(day,aid))')
    conn.execute('CREATE TABLE IF NOT EXISTS keep_weeks (week TEXT, aid INTEGER, day TEXT, title TEXT, opened INTEGER, checkouts INTEGER, '
                 'sold INTEGER, action TEXT, need INTEGER, PRIMARY KEY(week,aid))')
    conn.execute('CREATE TABLE IF NOT EXISTS keep_lines (aid INTEGER PRIMARY KEY, day TEXT, line TEXT, state TEXT)')
    return conn


def _day(now=None):
    return dt.date.fromisoformat(auto.local_day(now))


def week_of(now=None):
    year, week, _ = _day(now).isocalendar()
    return f'{year}-W{week:02d}'


def paste(aid, views, checkouts=None, db_path=None, now=None):
    """The owner's numbers of the last 30 days from the store's own statistics page (aid 0 = the whole shop)."""
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO keep_counts VALUES(?,?,?,?)', (auto.local_day(now), int(aid), int(views), checkouts))


def opened(aid, since, until, products, db_path=None):
    """(real visits at least, checkouts) between two days; None = not known. Our own page reads are taken away."""
    import robot_visits
    from marketing import pack_numbers
    with connect(db_path) as conn:
        pack_numbers.schema(conn)
        # the store gives a running total: the day before the window is the start when it is known
        known = [r[0] for r in conn.execute('SELECT views FROM pack_numbers WHERE aid=? AND day>=? AND day<=? AND views IS NOT NULL ORDER BY day',
                                            (aid, since, until))]
        pasted = conn.execute('SELECT views,checkouts,day FROM keep_counts WHERE aid=? AND day>? AND day<=? ORDER BY day DESC LIMIT 1',
                              (aid, since, until)).fetchone()
    views = max(0, known[-1] - known[0]) if len(known) > 1 else pasted[0] if pasted else None
    if views is not None:
        first, last = since, until
        if len(known) < 2:                                    # Y6-E: the pasted number is the shop's own 30 days up to that day
            import datetime as dt
            first, last = (dt.date.fromisoformat(pasted[2]) - dt.timedelta(days=29)).isoformat(), pasted[2]
        own = robot_visits.counts(first, last, db_path) or {'page': 0}
        views = max(0, views - math.ceil(own['page'] / max(1, products)))
    return views, pasted[1] if pasted else None


def sold(aid, since, until, db_path=None):
    import gumroad_sales
    return sum(int(r['sales'] or 0) for r in gumroad_sales.counts(db_path) if r['id'] == aid and since <= r['day'] <= until)


def last_action(aid, db_path=None):
    """(day, [actions already advised])."""
    with connect(db_path) as conn:
        rows = conn.execute("SELECT day,action FROM keep_weeks WHERE aid=? AND action NOT IN ('early','keep') ORDER BY day", (aid,)).fetchall()
    return (rows[-1][0] if rows else ''), [r[1] for r in rows]


def _next(aid, title, had, checkouts, db_path, prices):
    """The next step of the ladder that makes sense for this pack."""
    import gumroad_bundles
    import shelf
    pid = str((auto.records(db_path).get(aid) or {}).get('product_id') or '')
    bundled = {m for b in gumroad_bundles.rows(db_path) for m in b['members']} | {b['aid'] for b in gumroad_bundles.rows(db_path)}
    fits = {'picture': True, 'line': True, 'price': aid in prices, 'bundle': aid not in bundled, 'off': True}
    if (auto.get(shelf.PICTURES, {}, db_path) or {}).get(pid) is False:
        return 'picture'                                  # a grey box is always the first thing to repair
    order = ('price',) + tuple(a for a in LADDER if a != 'price') if (checkouts or 0) >= CHECKOUTS else LADDER
    return next((a for a in order if fits[a] and a not in had), 'off')


def decide(db_path=None, now=None, products_dir=None):
    """This week's rows [{aid,title,opened,checkouts,sold,action,need}], saved once per week."""
    import price_advice
    import store_write
    week, today = week_of(now), _day(now)
    targets = store_write.targets(db_path, now)
    prices = {r['aid'] for r in price_advice.table(db_path, products_dir) if r['state'] == 'go'}
    out = []
    for aid, _pid, title in sorted(targets):
        done, had = last_action(aid, db_path)
        since = max((today - dt.timedelta(days=DAYS)).isoformat(), done)
        seen, checkouts = opened(aid, since, today.isoformat(), len(targets), db_path)
        count = sold(aid, (today - dt.timedelta(days=DAYS)).isoformat(), today.isoformat(), db_path)
        need = 0
        if count:
            action = 'keep'
        elif seen is None or seen < NEED and (checkouts or 0) < CHECKOUTS:
            action, need = 'early', NEED - (seen or 0)
        else:
            action = _next(aid, title, had, checkouts, db_path, prices)
        out.append(dict(aid=aid, title=title, opened=seen, checkouts=checkouts, sold=count, action=action, need=need))
    with connect(db_path) as conn:
        conn.executemany('INSERT OR IGNORE INTO keep_weeks VALUES(?,?,?,?,?,?,?,?,?)',
                         [(week, r['aid'], today.isoformat(), r['title'], r['opened'], r['checkouts'], r['sold'], r['action'], r['need']) for r in out])
    first = [r['aid'] for r in out if r['action'] == 'bundle']
    if first:
        auto.put(BUNDLE_FIRST, sorted(set(auto.get(BUNDLE_FIRST, [], db_path) or []) | set(first)), db_path)
    return out


def rows(db_path=None):
    """The newest week, the most useful row first."""
    with connect(db_path) as conn:
        week = conn.execute('SELECT MAX(week) FROM keep_weeks').fetchone()[0]
        found = [dict(zip(('aid', 'title', 'opened', 'checkouts', 'sold', 'action', 'need'), r)) for r in conn.execute(
            'SELECT aid,title,opened,checkouts,sold,action,need FROM keep_weeks WHERE week=?', (week,))]
    rank = {'early': 8, 'keep': 9}
    return sorted(found, key=lambda r: (rank.get(r['action'], 0), -(r['checkouts'] or 0), -(r['opened'] or 0), r['aid']))


def step(row):
    """(what to do in the owner's words, the command for it)."""
    aid = row['aid']
    return {'picture': ('vere picture pettali', f'/pics {aid}'), 'line': ('modati line marchali', f'/keep line {aid}'),
            'price': ('price marchala?', '/prices'), 'bundle': ('next bundle lo mundu pedatanu', '/keep'),
            'off': ('evaru konaledu; teeyala?', f'/unlist {aid}')}.get(row['action'], ('', '/keep'))


def _part(name):
    import importlib
    import importlib.util
    return importlib.import_module(name) if importlib.util.find_spec(name) else None


def run(db_path=None, now=None, client=None, products_dir=None):
    """Once per robot run. A problem in one part never stops the others. Returns the names of the parts that failed."""
    import store_write
    failed = []
    client = client or store_write.client_for(db_path)
    if client is not None and auto.get('shelf_day', '', db_path) != auto.local_day(now):
        try:
            import shelf
            shelf.refresh(client.list_products(), db_path)
            auto.put('shelf_day', auto.local_day(now), db_path)
        except store_write.ERRORS:
            failed.append('pictures')
    for name, function in PARTS:
        try:
            part = _part(name)
            if part:
                getattr(part, function)(db_path, now, client)
        except Exception as exc:
            failed.append(name)
            print(f'U6 part {name} skipped: {type(exc).__name__}', flush=True)
    for work in (lambda: write_line(db_path, now, client, products_dir),
                 lambda: _day(now).weekday() == 6 and _new_week(db_path, now) and decide(db_path, now, products_dir)):
        try:
            work()
        except Exception as exc:
            failed.append('week')
            print(f'U6 week skipped: {type(exc).__name__}', flush=True)
    return failed


def _new_week(db_path, now):
    with connect(db_path) as conn:
        return not conn.execute('SELECT 1 FROM keep_weeks WHERE week=? LIMIT 1', (week_of(now),)).fetchone()


# ---- the first line -----------------------------------------------------------------------------------------
def first_line(aid, db_path=None, products_dir=None):
    """One sentence of counted facts, or '' when the files are not here."""
    import price_advice
    folder = price_advice._folder(aid, db_path, products_dir)
    if not folder:
        return ''
    inside = price_advice.evidence(folder)
    if inside['tabs'] > 1:
        return f'Open one workbook with {inside["tabs"]} tabs, look at the filled example, then type your own first row.'
    return 'Print one page, fill it in today, and keep the rest for next week.' if inside['pages'] > 1 else ''


def ask_line(aid, undo=False, db_path=None, now=None, products_dir=None):
    """Save the owner's wish. Returns the sentence ('' = not possible)."""
    aid = int(aid)
    with connect(db_path) as conn:
        old = conn.execute('SELECT line,state FROM keep_lines WHERE aid=?', (aid,)).fetchone()
        if undo:
            if not old or old[1] not in ('yes', 'sent', 'live'):
                return ''
            conn.execute('UPDATE keep_lines SET state=? WHERE aid=?', ('off' if old[1] == 'yes' else 'undo', aid))
            return old[0]
    line = first_line(aid, db_path, products_dir) if (auto.records(db_path).get(aid) or {}).get('state') == 'listed' else ''
    if line and not (old and old[1] in ('yes', 'sent', 'live', 'undo')):
        with connect(db_path) as conn:
            conn.execute("INSERT OR REPLACE INTO keep_lines VALUES(?,?,?,'yes')", (aid, auto.local_day(now), line))
    return line


def write_line(db_path=None, now=None, client=None, products_dir=None):
    """Put or take away the first line the owner asked for (guarded, 3 products a day, read back)."""
    import listing_truth
    import price_advice
    import store_write
    with connect(db_path) as conn:
        todo = conn.execute("SELECT aid,line,state FROM keep_lines WHERE state IN ('yes','sent','undo')").fetchall()
    if not todo or client is None or not store_write.repairs.allowed(db_path) or store_write.waiting(db_path):
        return []
    done, records = [], auto.records(db_path)

    def state(aid, value):
        with connect(db_path) as conn:
            conn.execute('UPDATE keep_lines SET state=?,day=? WHERE aid=?', (value, auto.local_day(now), aid))
    for aid, line, was in todo:
        if (records.get(aid) or {}).get('state') != 'listed':
            continue
        product = client.get_product(records[aid]['product_id'])
        text, block = str(product.get('description') or ''), f'<p>{html.escape(line)}</p>\n'
        if was == 'sent':                                      # an unclear write: only look, never send again
            if text.startswith(block):
                state(aid, 'live')
            continue
        want = text.replace(block, '', 1) if was == 'undo' else text if text.startswith(block) else block + text
        folder = price_advice._folder(aid, db_path, products_dir) if was == 'yes' else None
        if was == 'yes' and set(listing_truth.gate(product.get('name'), want, folder)) - set(listing_truth.gate(product.get('name'), text, folder)):
            state(aid, 'refused')                              # the truth check says no: the page stays as it is
            continue
        if was == 'yes':
            state(aid, 'sent')
        result = store_write.change(client, product, {'description': want}, lambda p: str(p.get('description') or '') == want,
                                    {'description': want}, db_path, now)
        if result in ('done', 'same'):
            state(aid, 'off' if was == 'undo' else 'live')
            done.append(aid)
        elif result in ('full', 'off'):
            state(aid, was)
            break
        else:
            break
    return done


# ---- the evening card ----------------------------------------------------------------------------------------
def _week_line(db_path=None):
    found = rows(db_path)
    if not found or auto.get('keep_told', '', db_path) == _newest(db_path):
        return ''
    act = [r for r in found if r['action'] not in ('early', 'keep')]
    if act:
        return f"Vaaram decision: #{act[0]['aid']} {step(act[0])[0]} (/keep)"
    known = [r['opened'] for r in found if r['opened'] is not None]
    return (f"Vaaram decision: inka too early; product ki {NEED} visits kavali, ippudu max {max(known)}" if known
            else 'Vaaram decision: inka too early; visitor numbers levu') + ' (/keep)'


def _newest(db_path=None):
    with connect(db_path) as conn:
        return conn.execute('SELECT MAX(week) FROM keep_weeks').fetchone()[0] or ''


def evening_line(db_path=None, now=None):
    """'' or ONE short line: a change that was made comes before the weekly words; the rest waits for tomorrow."""
    for name in NEWS:
        try:
            part = _part(name)
            line = part.evening_line(db_path, now) if part else ''
        except Exception:
            continue
        if line:
            auto.put('keep_line_from', name, db_path)
            return line
    line = _week_line(db_path)
    auto.put('keep_line_from', 'week' if line else '', db_path)
    return line


def mark_reported(db_path=None):
    name = auto.get('keep_line_from', '', db_path)
    if name == 'week':
        auto.put('keep_told', _newest(db_path), db_path)
    elif name in NEWS and _part(name):
        _part(name).mark_reported(db_path)
    auto.put('keep_line_from', '', db_path)
