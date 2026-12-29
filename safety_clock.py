"""Who watches the watchman (Y5-F-4): the robot notes who started each run and sees when the alarm clock is silent.

The clock (Cloudflare) watches GitHub and tells the owner when the robot stands. The other way round nobody looked: without the clock only
GitHub's own timer starts runs, and between October and December 2026 it came 224 of about 610 times. The reason of a run is read from the
event file that GitHub puts on the machine. No key, no question to a service.
"""
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3

TABLE = 'CREATE TABLE IF NOT EXISTS safety_clock(at TEXT NOT NULL, who TEXT NOT NULL)'
CLOCK = ('alarm', 'doorbell', 'watchdog')
SILENT = dt.timedelta(hours=6)
WORDS = {'silent': 'Alarm clock 6 gantalu ga pilavatledu; robot konni sarlu matrame nadustundi. Cloudflare login chesi chilli-gavva-clock chudandi.',
         'back': 'Alarm clock malli pani chestondi.'}


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute(TABLE)
    return conn


def who(env=None):
    """'alarm', 'doorbell', 'watchdog' (the clock), 'timer' (GitHub), 'person', or '' when this is no robot run."""
    env = os.environ if env is None else env
    event = env.get('GITHUB_EVENT_NAME', '')
    if event == 'schedule':
        return 'timer'
    if event != 'workflow_dispatch':
        return ''
    try:
        reason = (json.loads(Path(env['GITHUB_EVENT_PATH']).read_text()).get('inputs') or {}).get('reason')
    except (KeyError, OSError, ValueError, AttributeError):
        return ''
    return reason if reason in CLOCK else 'person'


def note(db_path=None, now=None, env=None):
    name = who(env)
    if name:
        now = _utc(now)
        conn = _connect(db_path)
        try:
            with conn:
                conn.execute('INSERT INTO safety_clock VALUES(?,?)', (now.isoformat(), name))
                conn.execute("DELETE FROM safety_clock WHERE at<? AND who NOT LIKE 'told%'", ((now - dt.timedelta(days=8)).isoformat(),))
        finally:
            conn.close()
    return name


def rows(db_path=None):
    import guardrails
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return []
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            return [(_utc(dt.datetime.fromisoformat(at)), name) for at, name in conn.execute('SELECT at,who FROM safety_clock ORDER BY at')]
        finally:
            conn.close()
    except (sqlite3.Error, ValueError):
        return []


def silent(db_path=None, now=None, found=None):
    """True: other starts came, the clock did not. None: nothing is known (a pause of the whole robot is not the clock's fault alone)."""
    now, found = _utc(now), rows(db_path) if found is None else found
    rings = [at for at, name in found if name in CLOCK and at <= now]
    others = [at for at, name in found if name in ('timer', 'person') and at <= now]
    if not rings:
        return True if others and others[-1] - others[0] >= SILENT else None
    return now - rings[-1] >= SILENT and bool(others) and others[-1] > rings[-1]


def day(db_path=None, now=None):
    """(words, ok) of the last day, or None without a full day of notes."""
    now, found = _utc(now), rows(db_path)
    starts = [(at, name) for at, name in found if not name.startswith('told')]
    if not starts or now - starts[0][0] < dt.timedelta(hours=24):
        return None
    rings = sum(name in CLOCK for at, name in starts if now - at <= dt.timedelta(hours=24))
    return f'clock {rings} sarlu / 24 h', rings >= 24 and not silent(db_path, now, found)


def _news(db_path=None, now=None):
    found, state = rows(db_path), silent(db_path, now)
    told = [(at, name[5:]) for at, name in found if name.startswith('told:')]
    last = told[-1] if told else None
    if state and (not last or last[1] == 'back' or _utc(now) - last[0] >= dt.timedelta(days=7)):
        return 'silent'
    return 'back' if state is False and last and last[1] == 'silent' else ''


def evening_line(db_path=None, now=None):
    return WORDS.get(_news(db_path, now), '')


def mark_reported(db_path=None, now=None):
    news = _news(db_path, now)
    if news:
        conn = _connect(db_path)
        try:
            with conn:
                conn.execute('INSERT INTO safety_clock VALUES(?,?)', (_utc(now).isoformat(), 'told:' + news))
        finally:
            conn.close()
