"""memory_watch.py - Y1's part of the daily robot run: is everything the robot knows safe, small and twice there?

Plug point (cowork_channel.PARTS, message_diet.EVENING_PARTS, system_gates.PARTS):
  run(db_path, now)           once per robot run; every measurement has its own limit inside
  gates(db_path, now)         M1-M4 from saved results only: no network, no long work
  evening_line(db_path, now)  '' or one short line; mark_reported(db_path) after the card was delivered
Other memory tools hand their results in with record(); the newest result per name counts. A result that is older than
its limit is not measured any more, so a check that stops running can never keep a gate green.
"""
import contextlib
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time
import zlib

ROOT = Path(__file__).resolve().parent
# What a save puts into git (agent.yml, step "Save state").
STATE = ('agent_data.db.enc', 'products.version', 'products.tar.gz.enc.parts', 'web/data', '.scheduler_locks')
# what: (hard limit, words). GitHub: 100 MB a file in git, 2 GiB a file and 1,000 files in a release (docs.github.com,
# read 25 December 2026). Telegram: 50 MB a file from a bot (core.telegram.org/bots/faq, same day).
LIMITS = {'database_saved_mb': (50, 'robot memory file (MB)'), 'products_mb': (2147, 'Packs file (MB)'), 'release_files': (1000, 'GitHub lo files')}

# gate: (name of the saved result, days that it counts)
GATES = {'M1': ('git_growth', 2), 'M2': ('newest_save_opens', 2), 'M3': ('outside_copy', 7), 'M4': ('back_from_nothing', 30)}


def _now(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS memory_facts (name TEXT PRIMARY KEY, at TEXT, ok INTEGER, words TEXT, told INTEGER DEFAULT 0)')
    return conn


def record(name, ok, words, db_path=None, now=None):
    """Save one measured result. `at` is the time of the measurement (for a copy: the age of the copy), never a later one."""
    if ok not in (True, False):
        raise ValueError('a result is True or False; leave it out when nothing was measured')
    with contextlib.closing(_connect(db_path)) as conn, conn:
        conn.execute('INSERT INTO memory_facts (name, at, ok, words) VALUES (?,?,?,?) ON CONFLICT(name) DO UPDATE SET '
                     'told=CASE WHEN ok=excluded.ok THEN told ELSE 0 END, at=excluded.at, ok=excluded.ok, words=excluded.words',
                     (name, _now(now).isoformat(), int(ok), str(words)[:60]))


def facts(db_path=None):
    """{name: (time, ok, words, told)}; reads only, makes no database and no table."""
    import guardrails
    path = Path(guardrails._effective_db(db_path))
    if not path.is_file():
        return {}
    conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory_facts'").fetchone():
            return {}
        return {name: (dt.datetime.fromisoformat(at), bool(ok), words, told) for name, at, ok, words, told in
                conn.execute('SELECT name, at, ok, words, told FROM memory_facts')}
    finally:
        conn.close()


def gates(db_path=None, now=None):
    known, now, rows = facts(db_path), _now(now), []
    for gate, (name, days) in GATES.items():
        if name not in known:
            continue
        at, ok, words, _told = known[name]
        age = now - at
        # A result from the future (wrong clock) proves nothing.
        if age <= dt.timedelta(days=days) and age >= -dt.timedelta(hours=1):
            rows.append({'id': gate, 'now': words, 'ok': ok})
    return rows


# ---- what is measured ----------------------------------------------------------------------------------------
def _measure(db_path, now, values):
    with contextlib.closing(_connect(db_path)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS memory_sizes (day TEXT, what TEXT, value REAL, PRIMARY KEY (day, what))')
        for what, value in values.items():
            conn.execute('INSERT INTO memory_sizes VALUES (?,?,?) ON CONFLICT(day, what) DO UPDATE SET value=excluded.value',
                         (f'{now:%Y-%m-%d}', what, float(value)))
        conn.execute('DELETE FROM memory_sizes WHERE day < ?', (f'{now - dt.timedelta(days=400):%Y-%m-%d}',))


def sizes(db_path=None):
    """{what: [(day, value)]}, oldest first; reads only."""
    import guardrails
    path, found = Path(guardrails._effective_db(db_path)), {}
    if path.is_file():
        with contextlib.closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
            try:
                for day, what, value in conn.execute('SELECT day, what, value FROM memory_sizes ORDER BY day'):
                    found.setdefault(what, []).append((dt.date.fromisoformat(day), value))
            except sqlite3.OperationalError:
                pass
    return found


def _git(root, *args):
    done = subprocess.run(['git', *args], cwd=root, capture_output=True, timeout=60)
    return done.stdout if done.returncode == 0 else None


def git_growth(root, db_path, now):
    """MB that the last save added to git: every state file whose content is new since the run before, squeezed as git does."""
    listed = _git(root, 'ls-tree', '-r', 'HEAD', '--', *STATE)
    if not listed:
        return
    marks = {row.split(b'\t', 1)[1].decode(): row.split()[2].decode() for row in listed.splitlines()}
    with contextlib.closing(_connect(db_path)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS memory_seen (path TEXT PRIMARY KEY, mark TEXT)')
        known = dict(conn.execute('SELECT path, mark FROM memory_seen'))
        added = 0
        for name, mark in marks.items():
            path = Path(root) / name
            if known and known.get(name) != mark and path.is_file():
                added += len(zlib.compress(path.read_bytes(), 1))
        conn.execute('DELETE FROM memory_seen')
        conn.executemany('INSERT INTO memory_seen VALUES (?,?)', marks.items())
    if not known:
        return                                          # the first look has nothing to compare with
    rows = dict(sizes(db_path).get('git_added_mb', []))
    _measure(db_path, now, {'git_added_mb': rows.get(now.date(), 0) + added / 1e6})
    whole = rows.get(now.date() - dt.timedelta(days=1))  # only a day that is over counts
    if whole is not None:
        record('git_growth', whole < 5, f'{whole:.1f} MB', db_path, now)


def _newest(root, client, folder):
    """The encrypted database and the pointer of the last save, wherever that save keeps them."""
    import state_store as store
    pointer = store.validate(json.loads(_git(root, 'show', 'HEAD:' + store.POINTER) or b'null'))
    data = store.database_at(root, 'HEAD', pointer, client)
    path = Path(folder) / store.DATABASE
    path.write_bytes(data)
    return path, pointer


def newest_opens(root, client, db_path, now, environ=None):
    """M2: the newest save is opened with the key and every page of it is looked at."""
    from scripts import db_crypt
    with tempfile.TemporaryDirectory(prefix='memory-watch-') as folder:
        locked, _pointer = _newest(root, client, folder)
        opened = Path(folder) / 'opened.db'
        good = False
        try:
            db_crypt.decrypt(str(locked), str(opened), environ=environ)
            with contextlib.closing(sqlite3.connect(opened)) as conn:
                good = conn.execute('PRAGMA integrity_check').fetchall() == [('ok',)] and conn.execute('SELECT COUNT(*) FROM approvals').fetchone()[0] >= 0
        except (db_crypt.CryptError, sqlite3.Error):
            pass
        record('newest_save_opens', good, 'avunu' if good else 'open avvaledu', db_path, now)
        _measure(db_path, now, {'database_mb': opened.stat().st_size / 1e6 if good else 0, 'database_saved_mb': locked.stat().st_size / 1e6})


def small_drill(root, client, db_path, now, environ=None):
    """M4: once a month the last save becomes a new repository in an empty folder and a fresh clone of it opens the database.
    The products are checked against their check sum, but not packed again (the great drill is tools/memory_drill.py)."""
    import memory_code
    import state_store as store
    from scripts import db_crypt
    start, good = time.monotonic(), False
    with tempfile.TemporaryDirectory(prefix='memory-drill-') as folder:
        folder = Path(folder)
        locked, pointer = _newest(root, client, folder)
        archive = Path(root) / store.ARCHIVE
        if not archive.is_file() or store.sha256(archive) != pointer['sha256']:
            if client is None:
                return
            archive = folder / store.ARCHIVE
            store.patiently(store.download_checked, pointer, client, archive)
        code, new, clone = folder / memory_code.NAME, folder / 'new', folder / 'clone'
        with subprocess.Popen(['git', 'archive', '--format=tar', 'HEAD', '--', '.', f':(exclude){store.ARCHIVE}.parts', f':(exclude){store.DATABASE}'],
                              cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as source:
            memory_code.pack(source.stdout, code)
        new.mkdir()
        memory_code.unpack(code, new)
        os.replace(locked, new / store.DATABASE)
        steps = (['init', '-q', '-b', 'main'], ['config', 'core.compression', '0'], ['add', '-A'], ['add', '-f', store.DATABASE],
                 ['-c', 'user.name=drill', '-c', 'user.email=drill@example.invalid', 'commit', '-qm', 'back'], ['clone', '-q', '.', str(clone)])
        if all(_git(new, *step) is not None for step in steps):
            try:
                db_crypt.decrypt(str(clone / store.DATABASE), str(folder / 'opened.db'), environ=environ)
                with contextlib.closing(sqlite3.connect(folder / 'opened.db')) as conn:
                    good = conn.execute('PRAGMA quick_check').fetchall() == [('ok',)] and (clone / '.github/workflows/agent.yml').is_file()
            except (db_crypt.CryptError, sqlite3.Error):
                pass
    minutes = (time.monotonic() - start) / 60
    record('back_from_nothing', good and minutes < 30, f'{minutes:.1f} nimushalu (chinna drill)' if good else 'drill fail', db_path, now)


def outside_sizes(client, db_path, now):
    """What GitHub itself says once a day: files and MB in the release, MB of the repository."""
    import state_store as store
    try:
        assets = client.assets(client.release()['id'])
    except store.StoreError:
        assets = []                                     # no release yet, or GitHub is away
    if assets:
        _measure(db_path, now, {'release_files': len(assets), 'release_mb': sum(a.get('size', 0) for a in assets) / 1e6,
                                'products_mb': max([a.get('size', 0) for a in assets if 'products' in a['name']], default=0) / 1e6})
    whole = client.json('GET', '')
    if whole.get('size'):
        _measure(db_path, now, {'repository_mb': whole['size'] / 1000})


def nearest_limit(db_path=None, now=None):
    """(days, words, limit) of the limit that comes first when things grow on as in the last 30 days, or None.
    The size of the whole repository is not here: GitHub names no hard limit for it, and its advice (10 GB) is long passed."""
    today, found = _now(now).date(), []
    for what, (limit, words) in LIMITS.items():
        rows = [(day, value) for day, value in sizes(db_path).get(what, []) if 0 <= (today - day).days <= 30]
        if len(rows) < 2 or (rows[-1][0] - rows[0][0]).days < 7:
            continue                                    # less than a week says nothing about a year
        speed = (rows[-1][1] - rows[0][1]) / (rows[-1][0] - rows[0][0]).days
        if speed > 0:
            found.append((max(0, int((limit - rows[-1][1]) / speed)), words, limit))
    return min(found, default=None)


def _due(name, days, db_path, now):
    at, ok = facts(db_path).get(name, (None, True))[:2]
    days = days if ok else 1                            # what failed is tried again tomorrow
    return at is None or not dt.timedelta(0) <= now - at < dt.timedelta(days=days) - dt.timedelta(hours=1)


def run(db_path=None, now=None, root=ROOT, client=None, environ=None):
    """Once per robot run. Every part alone: one that fails says so and stops nothing. Returns the names that were done."""
    import state_store as store
    now, done, environ = _now(now), [], os.environ if environ is None else environ
    if _git(root, 'rev-parse', '--verify', 'HEAD:' + store.POINTER) is None:
        return done                                     # not a checkout of the robot (a test, a simulated day)
    client = client or store.configured_client()
    parts = [('git', lambda: git_growth(root, db_path, now))]
    if environ.get('DB_KEY') and _due('newest_save_opens', 1, db_path, now):
        parts.append(('newest', lambda: newest_opens(root, client, db_path, now, environ)))
    if environ.get('DB_KEY') and _due('back_from_nothing', 28, db_path, now) and _due('drill_tried', 1, db_path, now):
        record('drill_tried', True, '', db_path, now)
        parts.append(('drill', lambda: small_drill(root, client, db_path, now, environ)))
    if _due('small', 1, db_path, now):
        import memory_small
        record('small', True, '', db_path, now)
        parts.append(('small', lambda: memory_small.run(db_path, now)))
    if client and _due('outside_sizes', 1, db_path, now):
        record('outside_sizes', True, '', db_path, now)
        parts.append(('sizes', lambda: outside_sizes(client, db_path, now)))
    for name, part in parts:
        try:
            part()
            done.append(name)
        except Exception as exc:
            print(f'Memory check {name} skipped: {type(exc).__name__}', flush=True)
    return done


BAD = {'newest_save_opens': '⚠️ Memory: kotha save open avvaledu. Paatha save safe ga undi; naku cheppandi.',
       'back_from_nothing': '⚠️ Memory: "sunna nunchi lepadam" drill fail ayindi. Naku cheppandi.'}


def evening_line(db_path=None, now=None):
    """'' on a normal day. One line when a check failed (once), or when a limit is nearer than 60 days (once a week)."""
    known, now = facts(db_path), _now(now)
    for name, words in BAD.items():
        if name in known and not known[name][1] and not known[name][3]:
            return words
    near = nearest_limit(db_path, now)
    if near and near[0] < 60 and _due('limit_told', 7, db_path, now):
        return f'⚠️ Memory: {near[1]} inka {near[0]} rojullo limit ({near[2]:,}) ki vastundi.'
    return ''


def mark_reported(db_path=None, now=None):
    """The card with evening_line() was delivered."""
    line = evening_line(db_path, now)
    if 'limit (' in line:
        record('limit_told', True, '', db_path, now)
    elif line:
        name = next(name for name, words in BAD.items() if words == line)
        with contextlib.closing(_connect(db_path)) as conn, conn:
            conn.execute('UPDATE memory_facts SET told=1 WHERE name=?', (name,))
