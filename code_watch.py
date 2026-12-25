"""code_watch.py - does new code come in quickly, quietly and without chance? (gates C1-C4 of system_gates.py)

Other tools measure and call record(); this module only keeps the numbers and judges them. A number that is older than
its limit is not measured any more. Nothing here uses the network or runs a test.
"""
from datetime import datetime, timedelta, timezone

KEY = 'code_watch'
# gate: (days a measurement stays true, measurements needed, how many are kept)
RULES = {'C1': (30, 1, 10), 'C2': (7, 1, 60), 'C3': (3, 5, 60), 'C4': (2, 14, 40)}
GOALS = {'C1': 15, 'C2': 10, 'C3': 4, 'C4': 0}      # minutes, minutes, minutes, tests failed by chance


def _now(now=None):
    now = now or datetime.now(timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=timezone.utc)


def _load(db_path=None):
    import gumroad_autolist as auto
    saved = auto.get(KEY, {}, db_path)
    return saved if isinstance(saved, dict) else {}


def record(gate, value, db_path=None, now=None, at=None, name=''):
    """Keep one measurement. The same moment (or the same night for C4) counts once, so a repeated run adds nothing."""
    import gumroad_autolist as auto
    if gate not in RULES or isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < 100000:
        raise ValueError('not a measurement')
    moment = _now(at or now).astimezone(timezone.utc)
    stamp = moment.date().isoformat() if gate == 'C4' else moment.isoformat(timespec='seconds')
    saved = _load(db_path)
    rows = [row for row in saved.get(gate, []) if row[0] != stamp]
    rows = sorted(rows + [[stamp, round(value, 2), str(name)[:80]]])[-RULES[gate][2]:]
    auto.put(KEY, dict(saved, **{gate: rows}), db_path)


def _moment(stamp):
    found = datetime.fromisoformat(stamp)
    return found if found.tzinfo else found.replace(tzinfo=timezone.utc)


def _nights(rows, now):
    """(unbroken nights without a chance failure up to the newest one, newest value)."""
    count, expected = 0, None
    for stamp, value, _name in reversed(rows):
        day = _moment(stamp).date()
        if value or expected and day != expected:
            break
        count, expected = count + 1, day - timedelta(days=1)
    return count


def gates(db_path=None, now=None):
    now, found = _now(now), []
    saved = _load(db_path)
    for gate, (days, needed, _kept) in RULES.items():
        rows = [row for row in saved.get(gate, []) if _moment(row[0]) <= now]
        if not rows or now - _moment(rows[-1][0]) > timedelta(days=days):
            continue
        if gate == 'C4':
            nights = _nights(rows, now)
            found.append({'id': gate, 'now': f'{nights} rojulu 0', 'ok': nights >= needed})
            continue
        fresh = [row[1] for row in rows if now - _moment(row[0]) <= timedelta(days=days)]
        if len(fresh) < needed:
            continue
        # C1: the newest code. C2: the longest silence of the week. C3: the middle run, so one slow machine decides nothing.
        value = {'C1': fresh[-1], 'C2': max(fresh), 'C3': sorted(fresh)[len(fresh) // 2]}[gate]
        found.append({'id': gate, 'now': f'{value:.1f} nimushalu', 'ok': value < GOALS[gate] if gate != 'C2' else value <= GOALS[gate]})
    return found


def run(db_path=None, now=None):
    """Once per robot run. The measuring parts join here; each one keeps its own daily limit."""
    return None


def evening_line(db_path=None, now=None):
    return ''


def mark_reported(db_path=None):
    return None
