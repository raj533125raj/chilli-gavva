"""owner_watch.py - the owner's phone, measured by the robot itself (gates O1-O4 of system_gates.py).

Every measurement is saved once with its time under one key; gates() only reads. A measurement that is missing, broken or older than its
limit is left out, so the finish line shows "not measured" and never an old success.
"""
import datetime as dt
import json

KEY = 'owner_watch'
IDS = ('O1', 'O2', 'O3', 'O4')
FRESH_HOURS = {'O1': 48, 'O2': 48, 'O3': 48, 'O4': 24 * 8}      # O4 is a long rehearsal: once a week is enough
MEASURES = {}                                                   # id -> function(db_path, now) -> (shown value, True/False) or None


def _utc(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc)


def _load(db_path=None):
    import telegram_inbox as inbox
    try:
        saved = json.loads(inbox.get_state(KEY, '{}', db_path))
    except (ValueError, TypeError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def _save(saved, db_path=None):
    import telegram_inbox as inbox
    inbox.set_state(KEY, json.dumps(saved, sort_keys=True), db_path)


def record(gate, value, ok, db_path=None, now=None):
    """Keep one measured result; anything that is not a clear yes or no is refused."""
    if gate not in IDS or ok not in (True, False):
        raise ValueError('unknown gate or unclear result')
    saved = _load(db_path)
    saved[gate] = {'now': str(value)[:60], 'ok': bool(ok), 'at': _utc(now).isoformat(timespec='seconds')}
    _save(saved, db_path)


def _fresh(gate, row, now):
    try:
        age = _utc(now) - _utc(dt.datetime.fromisoformat(row['at']))
    except (KeyError, TypeError, ValueError):
        return False
    return dt.timedelta(minutes=-5) <= age <= dt.timedelta(hours=FRESH_HOURS[gate])


def gates(db_path=None, now=None):
    saved = _load(db_path)
    return [{'id': gate, 'now': saved[gate].get('now', ''), 'ok': saved[gate].get('ok')} for gate in IDS
            if isinstance(saved.get(gate), dict) and saved[gate].get('ok') in (True, False) and _fresh(gate, saved[gate], now)]


def run(db_path=None, now=None):
    """Once a day (Indian day) every quick measurement; one that fails is tried again in the next run and hides no other."""
    import notification_hours
    today = notification_hours.local_now(now).date().isoformat()
    for gate, measure in MEASURES.items():
        done = _load(db_path).get('days') or {}
        if done.get(gate) == today:
            continue
        try:
            found = measure(db_path, now)
        except Exception as exc:
            print(f'owner_watch {gate} skipped: {type(exc).__name__}', flush=True)
            continue
        if found is not None:
            record(gate, found[0], found[1], db_path, now)
        saved = _load(db_path)
        saved['days'] = {**(saved.get('days') or {}), gate: today}
        _save(saved, db_path)


def evening_line(db_path=None, now=None):
    """Only news he needs: a gate that was green and is not any more, told once."""
    told = _load(db_path).get('told') or {}
    names = {'O1': 'konni commands ki tappu answer', 'O2': 'roju messages 6 kanna ekkuva', 'O3': 'answers late ga vastunnayi',
             'O4': 'meeru lekunda nadiche check fail'}
    for row in gates(db_path, now):
        if row['ok'] is False and told.get(row['id']) is True:
            return f"Phone check: {names[row['id']]} ({row['now']}); robot chusukuntundi."
    return ''


def mark_reported(db_path=None, now=None):
    saved = _load(db_path)
    saved['told'] = {**(saved.get('told') or {}), **{row['id']: row['ok'] for row in gates(db_path, now)}}
    _save(saved, db_path)
