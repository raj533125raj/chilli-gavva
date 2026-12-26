"""code_watch.py - does new code come in quickly, quietly and without chance? (gates C1-C4 of system_gates.py)

Other tools measure and call record(); this module only keeps the numbers and judges them. A number that is older than
its limit is not measured any more. Nothing here uses the network or runs a test.
"""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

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


def _facts(path):
    try:
        found = json.loads(Path(path).read_text())
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def _keep(gate, value, stamp, db_path, now):
    """One number of a run, once. A strange or future value is left out: then the gate stays "not measured"."""
    try:
        at = datetime.fromtimestamp(stamp, timezone.utc) if isinstance(stamp, (int, float)) else _moment(str(stamp).replace('Z', '+00:00'))
        if at <= now + timedelta(minutes=5) and not any(_moment(row[0]) == at.replace(microsecond=0) for row in _load(db_path).get(gate, [])):
            record(gate, value, db_path, at=min(at, now))
    except (ValueError, TypeError, OverflowError, OSError):
        return


def _night_diary(path, db_path, now):
    """C4: how many tests failed by chance in each night (tools/test_diary.py)."""
    rows, known = _facts(path).get('nights'), {row[0]: row[1] for row in _load(db_path).get('C4', [])}
    for row in rows[-20:] if isinstance(rows, list) else []:
        try:
            night, count = str(row['night']), sum(len(tests) for tests in row['chance'].values())
            at = _moment(night)
            if at <= now and known.get(night) != count:
                record('C4', count, db_path, at=at)
        except (ValueError, TypeError, KeyError, AttributeError):
            continue


def run(db_path=None, now=None, folder=None):
    """Once per robot run: take over what this run already knows. Three small files, no network."""
    folder, now = folder or os.environ.get('RUNNER_TEMP'), _now(now)
    if not folder:
        return
    answer = _facts(Path(folder) / 'code-answer.json')                     # robot-tests.yml: minutes from push to answer
    if answer.get('result') == 'green' and answer.get('minutes') is not None:
        _keep('C1', answer['minutes'], answer.get('at'), db_path, now)
    health = _facts(Path(folder) / 'robot-failure-state.json').get('operational_health')
    if isinstance(health, dict) and health.get('tested_at'):                # how long this run was silent because of tests
        _keep('C2', health.get('test_minutes'), health['tested_at'], db_path, now)
    _night_diary(Path(folder) / 'robot-night' / 'diary.json', db_path, now)


def evening_line(db_path=None, now=None):
    return ''


def mark_reported(db_path=None):
    return None
