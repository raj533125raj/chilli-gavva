"""Y6-D: nine doors to the outside, one way to open them.

Five doors post by themselves (Pinterest, buyer channel, YouTube, Instagram, memes); four only prepare, the owner sends with his own hand
(Facebook, partners, Amazon books, custom orders). The same habits for every door that posts:
  1 OFF until the owner opens it      2 the first day ONE thing, which he sees      3 then the daily limit
  4 a failure: rest until tomorrow; three one after another: the door closes itself                       5 what is missing is said once
Read by /golive doors and /golive door N. The four hand doors never send anything, so 1, 2 and 4 do not apply to them.
"""
import datetime as dt
import os
import sqlite3

import gumroad_autolist as auto

KEY, FAILS = 'switch_board', 3
# key: (name, posts by itself, a day, how to open, how to close, where the last thing can be taken back)
DOORS = {
    'pinterest': ('Pinterest', True, 5, '/golive door 1 on', '/golive door 1 off', 'Pinterest lo aa pin → Edit → Delete'),
    'channel': ('Buyer channel', True, 3, '/channel on', '/channel off', 'Channel lo aa post → Delete'),
    'youtube': ('YouTube', True, 1, '/youtube on', '/youtube off', 'YouTube Studio → video → Delete forever'),
    'instagram': ('Instagram', True, 1, '/instagram on', '/instagram off', 'Instagram lo aa post → Delete'),
    'facebook': ('Facebook', False, 1, '/week facebook', '', 'Facebook lo aa post → Delete'),
    'memes': ('Memes', True, 3, '/memes on', '/memes off', 'Meme channel lo aa post → Delete'),
    'partners': ('Partners', False, 5, '/partners', '', 'pampina message ki malli reply'),
    'books': ('Amazon books', False, None, '/books', '/books later', 'KDP Bookshelf → Unpublish'),
    'orders': ('Custom orders', False, None, '/orders', '', '/orders'),
}
SECRETS = {'pinterest': ('PINTEREST_ACCESS_TOKEN', 'PINTEREST_BOARD_ID'),
           'youtube': ('YOUTUBE_CLIENT_ID', 'YOUTUBE_CLIENT_SECRET', 'YOUTUBE_REFRESH_TOKEN'),
           'instagram': ('INSTAGRAM_ACCESS_TOKEN', 'INSTAGRAM_ACCOUNT_ID')}


def saved(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def _put(door, db_path=None, **fields):
    every = saved(db_path)
    every[door] = dict(every.get(door) or {}, **fields)
    auto.put(KEY, every, db_path)


def connect(db_path=None):
    conn = auto.guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS door_log (id INTEGER PRIMARY KEY, door TEXT, ref TEXT, day TEXT, result TEXT, why TEXT, UNIQUE(door,ref,day,result))')
    return conn


def note(door, ref, result, why='', db_path=None, now=None):
    """One try of a door: 'ok', 'fail', or 'on' (the owner opened it again: the count starts at nothing)."""
    with connect(db_path) as conn:
        conn.execute('INSERT OR IGNORE INTO door_log(door,ref,day,result,why) VALUES(?,?,?,?,?)',
                     (door, str(ref), auto.local_day(now), result, str(why)[:80]))


def tried_today(door, db_path=None, now=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM door_log WHERE door=? AND day=? AND result!='on'", (door, auto.local_day(now))).fetchone()[0]


# ---- what each door knows about itself -------------------------------------------------------------------------------------------------
def missing(door, db_path=None):
    """The ONE thing that is missing, in the owner's words, or ''."""
    if door in SECRETS:
        key = (saved(db_path).get(door) or {}).get('keys')
        return '' if key else 'GitHub Secrets lo key ledu' if key is False else 'key inka chudaledu'
    if door == 'channel':
        name = auto.get('connected_public_channel', '', db_path) or auto.get('public_channel', '', db_path)
        return '' if name else 'channel connect avvaledu'
    if door == 'memes':
        import meme_channel
        return '' if meme_channel.channel(db_path) else '/memechannel @name kavali'
    return ''


def is_on(door, db_path=None):
    if door == 'pinterest':
        import pinterest_api
        return pinterest_api.is_on(db_path) and not missing(door, db_path)
    if door == 'channel':
        return bool(auto.get('public_channel', '', db_path))
    if door == 'youtube':
        import youtube_upload
        return youtube_upload.is_on(db_path)
    if door == 'instagram':
        return auto.get('instagram_enabled', False, db_path) is True
    if door == 'memes':
        import meme_channel
        return meme_channel.is_on(db_path) and bool(meme_channel.channel(db_path))
    return False


def open_door(door, db_path=None):
    """'/golive door N on': the door's own switch, only where everything it needs is there. Returns True when it is ON now."""
    if missing(door, db_path) or not DOORS[door][1]:
        return False
    if door == 'pinterest':
        import pinterest_api
        pinterest_api.set_on(True, db_path)
    elif door == 'channel':
        auto.put('public_channel', auto.get('connected_public_channel', '', db_path) or auto.get('public_channel', '', db_path), db_path)
    elif door == 'youtube':
        import youtube_upload
        if youtube_upload.test_state(db_path).get('state') in ('locked', 'wait'):
            return False                                      # its own test video decides first
        youtube_upload.set_on(True, db_path)
    elif door == 'instagram':
        auto.put('instagram_enabled', True, db_path)
    elif door == 'memes':
        import meme_channel
        meme_channel.put('on', True, db_path)
    return is_on(door, db_path)


def close(door, db_path=None):
    """The door's own OFF switch, the same one the owner's command uses."""
    if door == 'pinterest':
        import pinterest_api
        pinterest_api.set_on(False, db_path)
    elif door == 'channel':
        auto.put('public_channel', '', db_path)
    elif door == 'youtube':
        import youtube_upload
        youtube_upload.set_on(False, db_path)
    elif door == 'instagram':
        auto.put('instagram_enabled', False, db_path)
    elif door == 'memes':
        import meme_channel
        meme_channel.put('on', False, db_path)


SOURCES = {   # door: (table, name of the thing, state, day, link) — the senders' own books; their words for good and bad
    'pinterest': (('pinterest_posts', 'asset_key', 'state', 'day', "'https://www.pinterest.com/pin/'||pin_id||'/'"),),
    'channel': (('channel_posts', 'product', 'state', 'day', "''"), ('channel_tips', 'key', 'state', 'day', "''"),
                ('channel_queue', 'key', 'state', 'day', "''"), ('channel_plan', 'n', 'state', 'day', "''")),
    'youtube': (('youtube_uploads', 'aid', 'state', 'day', "'https://youtube.com/shorts/'||video_id"),),
}
GOOD, BAD = ('posted', 'sent', 'uploaded'), ('failed', 'uncertain')


def _sync(db_path=None):
    """Copy new results of the senders' own books into the one door log."""
    with connect(db_path) as conn:
        for door, tables in SOURCES.items():
            for table, name, state, day, link in tables:
                try:
                    rows = conn.execute(f"SELECT {name},{state},{day},{link} FROM {table} WHERE {day}!='' ORDER BY {day},rowid").fetchall()
                except sqlite3.OperationalError:
                    continue                                  # this sender never ran
                conn.executemany('INSERT OR IGNORE INTO door_log(door,ref,day,result,why) VALUES(?,?,?,?,?)',
                                 [(door, f'{table}:{ref}', when, 'ok' if what in GOOD else 'fail', str(where or '') if what in GOOD else what)
                                  for ref, what, when, where in rows if what in GOOD + BAD])


def fails(door, db_path=None):
    """How many tries failed one after another since the last good one or the owner's last yes."""
    with connect(db_path) as conn:
        count = 0
        for (result,) in conn.execute('SELECT result FROM door_log WHERE door=? ORDER BY id DESC LIMIT 50', (door,)):
            if result != 'fail':
                break
            count += 1
    return count


def last(door, db_path=None):
    """(day, link or word) of the last good thing, or None."""
    if DOORS[door][1]:
        with connect(db_path) as conn:
            row = conn.execute("SELECT day,why FROM door_log WHERE door=? AND result='ok' ORDER BY id DESC LIMIT 1", (door,)).fetchone()
        return tuple(row) if row else None
    where = {'partners': 'SELECT MAX(sent_day) FROM partner_log', 'books': 'SELECT MAX(uploaded_at) FROM kdp_shelf',
             'orders': 'SELECT MAX(touched) FROM custom_orders'}.get(door)
    try:
        with connect(db_path) as conn:
            found = conn.execute(where).fetchone()[0] if where else None
    except sqlite3.OperationalError:
        found = None
    return (str(found)[:10], '') if found else None


def room(door, limit, db_path=None, now=None):
    """How many a day this door may post today: ONE on the first day of its life, then its daily limit. Unknown board = the old limit."""
    row = saved(db_path).get(door)
    if not isinstance(row, dict) or 'first' not in row:
        return limit
    if failed_today(door, db_path, now):
        return 0                                              # one bad try: rest until tomorrow, so one bad afternoon never closes a door
    return limit if row['first'] and row['first'] < auto.local_day(now) else min(1, limit)


def failed_today(door, db_path=None, now=None):
    """A failure of today after the owner's last yes."""
    with connect(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM door_log WHERE door=? AND day=? AND result='fail' AND id>(SELECT COALESCE(MAX(id),0) FROM door_log WHERE door=? AND result='on')",
                            (door, auto.local_day(now), door)).fetchone()[0] > 0


# ---- once per robot run ------------------------------------------------------------------------------------------------------------------
def keys(door, env, db_path=None):
    """Remember only WHETHER the keys are there. Called where the keys really are: this step's own, Instagram from its own sender."""
    there = all(str(env.get(name, '')).strip() for name in SECRETS[door])
    if (saved(db_path).get(door) or {}).get('keys') is not there:
        _put(door, db_path, keys=there)
    return there


def _say(text, db_path, now):
    import message_diet
    message_diet.enqueue(text, db_path, now, group='post')


def run(db_path=None, now=None, env=None):
    """Look at every door once: count failures, close a broken one, say the first good thing and the missing thing once."""
    env = os.environ if env is None else env
    day = auto.local_day(now)
    for door in ('pinterest', 'youtube'):
        keys(door, env, db_path)
    for door in DOORS:                                        # the owner opened it again: old failures do not count any more
        if (saved(db_path).get(door) or {}).get('stopped') and is_on(door, db_path):
            note(door, 'owner', 'on', '', db_path, now)
            with connect(db_path) as conn:                    # a second yes on the same day must also be the newest line
                conn.execute("DELETE FROM door_log WHERE door=? AND result='on'", (door,))
            note(door, 'owner', 'on', '', db_path, now)
            _put(door, db_path, stopped='', why='')
    _sync(db_path)
    closed = []
    for door, (name, posts, limit, on, off, back) in DOORS.items():
        if not posts:
            continue
        row = saved(db_path).get(door) or {}
        with connect(db_path) as conn:
            first = conn.execute("SELECT MIN(day) FROM door_log WHERE door=? AND result='ok'", (door,)).fetchone()[0] or ''
        if 'first' not in row:
            _put(door, db_path, first=first)
        elif first and not row['first']:
            _put(door, db_path, first=first)
            link = (last(door, db_path) or ('', ''))[1]
            _say(f'{name}: modati post ayyindi, okkasari chudandi. {link}\n'.replace(' \n', '\n')
                 + (f'Repati nunchi rojuki {limit} varaku.\n' if limit > 1 else '') + f'Next: baagoledu ante {off}', db_path, now)
        open_now = is_on(door, db_path)
        if open_now and fails(door, db_path) >= FAILS:
            close(door, db_path)
            _put(door, db_path, stopped=day, why='3 rojulu varusaga kudaraledu')
            closed.append(door)
            _say(f'{name}: 3 rojulu varusaga post avvaledu, nene OFF chesanu. Malli malli try cheyanu.\nNext: /golive door {number(door)}', db_path, now)
            continue
        lack = missing(door, db_path) if door in SECRETS else ''
        if open_now and lack.startswith('GitHub') and row.get('told') != 'keys':
            _say(f'{name} ON lo undi kaani {lack}; anduke post avvadam ledu.\nNext: /golive door {number(door)}', db_path, now)
            _put(door, db_path, told='keys')
        elif not lack and row.get('told'):
            _put(door, db_path, told='')
    try:
        measure(db_path, now)
    except Exception as exc:
        print(f'door rehearsal skipped: {type(exc).__name__}', flush=True)
    return closed


def number(door):
    return list(DOORS).index(door) + 1


def measure(db_path=None, now=None, play=None):
    """G4: one door of the rehearsal (tools/sell_doors.py) in every run, the oldest results first; all nine again within a week."""
    import money_watch
    today = dt.date.fromisoformat(auto.local_day(now))
    kept = auto.get('switch_board_rehearsal', {}, db_path) or {}
    age = lambda door: (today - dt.date.fromisoformat(kept[door][0])).days if door in kept else 99
    todo = sorted((d for d in DOORS if age(d) >= 3 or age(d) < 0 or not kept[d][1]), key=lambda d: -age(d))[:1]
    if todo:
        for door, faults in (play or _play)(todo).items():
            kept[door] = [today.isoformat(), not faults]
        auto.put('switch_board_rehearsal', kept, db_path)
    fresh = [row[1] for door, row in kept.items() if door in DOORS and 0 <= age(door) < money_watch.FRESH['G4']]
    if len(fresh) == len(DOORS) or fresh and not all(fresh):
        money_watch.save('G4', sum(fresh), len(fresh), db_path, now)
    return len(fresh)


def _play(todo):
    import json
    from pathlib import Path
    import subprocess
    import sys
    root = Path(__file__).resolve().parent
    clean = {k: os.environ[k] for k in ('PATH', 'HOME', 'SYSTEMROOT') if k in os.environ}
    clean.update(TZ='UTC', LANG='C.UTF-8', CHILLI_TEST='1', PYTHONPATH=str(root))
    done = subprocess.run([sys.executable, str(root / 'tools' / 'sell_doors.py'), '--json', '--doors', ','.join(todo)],
                          cwd=root, env=clean, capture_output=True, text=True, timeout=20)
    return json.loads(done.stdout.strip().splitlines()[-1])


# ---- the owner's page --------------------------------------------------------------------------------------------------------------------
def state(door, db_path=None, now=None):
    """'none' not set up | 'ready' | 'on' | 'rest' | 'broken' | 'hand' (the owner sends), and one short reason."""
    if not DOORS[door][1]:
        return 'hand', 'nenu tayaru chesta, meeru pampali'
    row = saved(db_path).get(door) or {}
    if row.get('stopped') and not is_on(door, db_path):
        return 'broken', row.get('why') or ''
    lack = missing(door, db_path)
    if lack:
        return 'none', lack
    if not is_on(door, db_path):
        return 'ready', DOORS[door][3] + ' pampithe modalu'
    if not auto.guardrails.automation_allowed(db_path) or door in ('pinterest', 'channel') and not auto.enabled(db_path):
        return 'rest', 'robot pause lo undi'
    import notification_hours
    done, allowed = posted_today(door, db_path, now), room(door, DOORS[door][2], db_path, now)
    if failed_today(door, db_path, now):
        return 'rest', 'ee roju okasari kudaraledu; repu malli'
    if done >= allowed:
        return 'rest', f'ee roju {done}/{allowed} ayyindi; repu malli'
    if door in ('memes', 'channel') and notification_hours.quiet(now or dt.datetime.now(dt.timezone.utc)):
        return 'rest', 'raatri; podduna malli'
    return 'on', f'ee roju {done}/{allowed}'


def posted_today(door, db_path=None, now=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM door_log WHERE door=? AND day=? AND result='ok'", (door, auto.local_day(now))).fetchone()[0]


MARKS = {'none': '⬜', 'ready': '🟡', 'on': '✅', 'rest': '😴', 'broken': '⚠️', 'hand': '✋'}


def card(db_path=None, now=None):
    _sync(db_path)
    found = {door: state(door, db_path, now) for door in DOORS}
    lines = [f'{number(d)}. {MARKS[found[d][0]]} {DOORS[d][0]}: {found[d][1]}' for d in DOORS]
    pick = next((d for want in ('broken', 'ready', 'none') for d in DOORS if found[d][0] == want), 'partners')
    return '\n'.join(lines + [f'Next: /golive door {number(pick)}'])


def door_text(n, db_path=None, now=None):
    door = list(DOORS)[n - 1]
    name, posts, limit, on, off, back = DOORS[door]
    _sync(db_path)
    kind, why = state(door, db_path, now)
    done = last(door, db_path)
    lines = [f'{MARKS[kind]} {name}: {why}.',
             'Last: ' + (f'{done[0]} {done[1]}'.strip() + f'. Theeyadaniki: {back}.' if done else 'inka emi vellaledu.')]
    if posts:
        lines.append(f'Rojuki {limit} varaku; modati roju okkate; 3 rojulu kudarakapothe nene OFF chesta.')
    elif limit:
        lines.append(f'Rojuki {limit} varaku chalu; ekkuva ante spam la untundi.')
    step = off if kind in ('on', 'rest') and off else ('/setup' if kind == 'none' else on)
    return '\n'.join(lines + ['Next: ' + step])
