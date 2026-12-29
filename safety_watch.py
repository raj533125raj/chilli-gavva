"""safety_watch.py - does the robot really never stop? Four gates of system_gates.py, measured by the robot itself.

S1 every step of a run was broken on purpose and the robot stood up again (tools/safety_break_steps.py, weekly)
S2 seven days without a failed run (the run ledger that lives outside the database)
S3 every key has a known end date, more than 21 days away
S4 the Mac took over in a rehearsal (tools/plan_b.py), not older than 30 days

A rehearsal writes its result with record(); a result that is too old, too new or unreadable is "not measured", never "good".
"""
import datetime as dt
import sqlite3
from pathlib import Path

LIMITS = {'S1': 10, 'S4': 30}          # days a rehearsal counts
TABLE = 'CREATE TABLE IF NOT EXISTS safety_results(id TEXT PRIMARY KEY, at TEXT NOT NULL, ok INTEGER NOT NULL, now TEXT NOT NULL)'


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.replace(tzinfo=dt.timezone.utc) if now.tzinfo is None else now.astimezone(dt.timezone.utc)


def record(key, ok, words, db_path=None, now=None):
    """Keep the last result of one rehearsal: record('S1', True, '141 lo 141')."""
    if key not in LIMITS or type(ok) is not bool:
        raise ValueError('unknown rehearsal result')
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        with conn:
            conn.execute(TABLE)
            conn.execute('INSERT INTO safety_results VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET at=excluded.at,ok=excluded.ok,now=excluded.now',
                         (key, _utc(now).isoformat(), int(ok), str(words)[:60]))
    finally:
        conn.close()


def result(key, db_path=None, now=None):
    """(words, ok) of the last rehearsal, or None when there is none that still counts."""
    import guardrails
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return None
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            row = conn.execute('SELECT at,ok,now FROM safety_results WHERE id=?', (key,)).fetchone()
        finally:
            conn.close()
        age = _utc(now) - _utc(dt.datetime.fromisoformat(row[0])) if row else None
    except (sqlite3.Error, ValueError, TypeError):
        return None
    if age is None or not dt.timedelta(0) <= age <= dt.timedelta(days=LIMITS[key]):
        return None
    return row[2], bool(row[1])


def quiet_week(now=None, ledger=None):
    """(words, ok) for S2. One failed run is enough for "no"; "yes" needs a ledger that covers the whole week."""
    import robot_health
    now = _utc(now)
    rows = robot_health.run_history(now, ledger)
    failed = sum(not row['ok'] for row in rows)
    if failed:
        return f'{failed} fail', False
    if not rows or now.timestamp() - min(row['stamp'] for row in rows) < 6.5 * 86400:
        return None
    # A robot that stood still has no failed runs either: every day of the week needs runs.
    days = {int((now.timestamp() - row['stamp']) // 86400) for row in rows}
    missing = 7 - len(days & set(range(7)))
    return (f'{missing} rojulu runs levu', False) if missing else (f'0 ({len(rows)} runs)', True)


def gates(db_path=None, now=None):
    import safety_keys
    found = {'S1': result('S1', db_path, now), 'S2': quiet_week(now), 'S3': safety_keys.gate(db_path, now), 'S4': result('S4', db_path, now)}
    return [{'id': key, 'now': value[0], 'ok': value[1]} for key, value in found.items() if value]


def run(db_path=None, now=None):
    """Once per robot run. The rehearsals have their own weekly step; nothing slow may live here."""
    import safety_clock
    import safety_keys
    safety_clock.note(db_path, now)
    asked = safety_keys.shop(db_path, now)
    if not asked:                              # one question a run: this function has five seconds
        import safety_shapes
        asked = safety_shapes.daily(db_path, now, most=1, only=('gumroad', 'pinterest'))
        if not asked:
            import safety_gone
            safety_gone.daily(db_path, now)
            asked = {}
    return asked


def _speakers():
    import safety_clock
    import safety_gone
    import safety_keys
    import safety_shapes
    return safety_clock, safety_gone, safety_shapes, safety_keys


def evening_line(db_path=None, now=None):
    # The card cuts its lines at every ';' : a line with one would lose its second half.
    return next((line for line in (part.evening_line(db_path, now) for part in _speakers()) if line), '').replace(';', ',')


def urgent(db_path=None, now=None):
    """Tonight's line when it can not wait behind a full card: a silent alarm clock or a dead key. Else ''."""
    import safety_clock
    import safety_keys
    part = next((part for part in _speakers() if part.evening_line(db_path, now)), None)
    now_or_never = part is safety_clock or part is safety_keys and safety_keys._news(db_path, now)[1] == 'dead said'
    return evening_line(db_path, now) if now_or_never else ''


def _squeezed_out(line, db_path=None, now=None):
    """True when tonight's card was full and the line only waits behind "+N /more": then nobody has read it."""
    try:
        import message_diet
        return any(line in text or text in line for text in message_diet.overflow_lines(db_path, now))
    except Exception:
        return False


def mark_reported(db_path=None, now=None):
    # One line an evening: only the one that was shown is ticked off. A line that did not fit comes again tomorrow.
    part = next((part for part in _speakers() if part.evening_line(db_path, now)), None)
    if part and not _squeezed_out(evening_line(db_path, now), db_path, now):
        part.mark_reported(db_path, now)
