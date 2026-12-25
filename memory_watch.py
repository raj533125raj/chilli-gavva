"""memory_watch.py - Y1's part of the daily robot run: is everything the robot knows safe, small and twice there?

Plug point (cowork_channel.PARTS, message_diet.EVENING_PARTS, system_gates.PARTS):
  run(db_path, now)           once per robot run; every measurement has its own limit inside
  gates(db_path, now)         M1-M4 from saved results only: no network, no long work
  evening_line(db_path, now)  '' or one short line; mark_reported(db_path) after the card was delivered
Other memory tools hand their results in with record(); the newest result per name counts. A result that is older than
its limit is not measured any more, so a check that stops running can never keep a gate green.
"""
import datetime as dt
from pathlib import Path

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
    with _connect(db_path) as conn:
        conn.execute('INSERT INTO memory_facts (name, at, ok, words) VALUES (?,?,?,?) ON CONFLICT(name) DO UPDATE SET '
                     'told=CASE WHEN ok=excluded.ok THEN told ELSE 0 END, at=excluded.at, ok=excluded.ok, words=excluded.words',
                     (name, _now(now).isoformat(), int(ok), str(words)[:60]))
    conn.close()


def facts(db_path=None):
    """{name: (time, ok, words)}; reads only, makes no database and no table."""
    import sqlite3
    import guardrails
    path = Path(guardrails._effective_db(db_path))
    if not path.is_file():
        return {}
    conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory_facts'").fetchone():
            return {}
        return {name: (dt.datetime.fromisoformat(at), bool(ok), words) for name, at, ok, words in conn.execute('SELECT name, at, ok, words FROM memory_facts')}
    finally:
        conn.close()


def gates(db_path=None, now=None):
    known, now, rows = facts(db_path), _now(now), []
    for gate, (name, days) in GATES.items():
        if name not in known:
            continue
        at, ok, words = known[name]
        age = now - at
        # A result from the future (wrong clock) proves nothing.
        if age <= dt.timedelta(days=days) and age >= -dt.timedelta(hours=1):
            rows.append({'id': gate, 'now': words, 'ok': ok})
    return rows


def run(db_path=None, now=None):
    """Nothing is measured yet; the paths of Y1 add their checks here."""
    return []


def evening_line(db_path=None, now=None):
    return ''


def mark_reported(db_path=None):
    return None
