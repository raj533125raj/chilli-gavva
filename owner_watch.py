"""owner_watch.py - the owner's phone, measured by the robot itself (gates O1-O4 of system_gates.py).

Every measurement is saved once with its time under one key; gates() only reads. A measurement that is missing, broken or older than its
limit is left out, so the finish line shows "not measured" and never an old success.
"""
import datetime as dt
import json

KEY = 'owner_watch'
IDS = ('O1', 'O2', 'O3', 'O4')
FRESH_HOURS = {'O1': 48, 'O2': 48, 'O3': 48, 'O4': 24 * 8}      # O4 is a long rehearsal: once a week is enough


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


def answers(db_path=None, now=None):
    """O1: the last daily self-check (telegram_selfcheck): every command and word, asked in his own and in an empty robot."""
    import telegram_inbox as inbox
    import telegram_selfcheck
    report = json.loads(inbox.get_state(telegram_selfcheck.KEY, '{}', db_path) or '{}')
    if not report.get('asked') or _utc(now) - _utc(dt.datetime.fromisoformat(report['at'])) > dt.timedelta(hours=FRESH_HOURS['O1']):
        return None
    return f"{report['right']}/{report['asked']}", report['right'] == report['asked']


def messages(db_path=None, now=None):
    """O2: the fullest of the last seven whole days, counted where every automatic message is written down before it leaves."""
    import message_diet
    import notification_hours
    today = notification_hours.local_now(now).date()
    days = [(today - dt.timedelta(days=n)).isoformat() for n in range(1, 8)]
    with message_diet.connect(db_path) as conn:
        first = conn.execute('SELECT MIN(day) FROM message_sends').fetchone()[0]
        if not first or first > days[-1]:                       # the robot has not been writing for a whole week: no result
            return None
        counts = dict(conn.execute("SELECT day,COUNT(*) FROM message_sends WHERE day BETWEEN ? AND ? AND hash NOT LIKE 'quiet-%' AND hash NOT LIKE 'late-evening-%' GROUP BY day", (days[-1], days[0])))
    most = max(counts.values(), default=0)
    return f'roju ekkuva ante {most}', most <= 6


def waiting_time(db_path=None, now=None):
    """O3: the middle of the last seven days, from his message to the real answer."""
    import phone_times
    found = phone_times.week(db_path, _utc(now))
    if found is None:
        return None
    return f"{phone_times.spoken(found['middle'])}, ekkuva {phone_times.spoken(found['slowest'])}", found['middle'] <= 10


# id -> function(db_path, now) -> (shown value, True or False), or None when there is nothing to measure yet
MEASURES = {'O1': answers, 'O2': messages, 'O3': waiting_time}


def month(db_path=None, now=None):
    """O4 is played by phone_month in a child process, once a week; here it is only asked for (phone_later does one long step per run)."""
    import os
    import phone_later
    if os.environ.get('CHILLI_TEST') == '1':              # tests and rehearsals run this same code: they must never start a rehearsal
        return
    row = _load(db_path).get('O4') or {}
    try:
        young = _utc(now) - _utc(dt.datetime.fromisoformat(row['at'])) < dt.timedelta(days=6)
    except (KeyError, ValueError):
        young = False
    if not young:
        phone_later.ask(['month'], db_path)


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


def _helpers(db_path, now):
    """Work of every run, so that his questions are answered from what is already known."""
    import away_mode
    import notify
    import phone_card
    import phone_later
    import phone_ready
    def silent():
        # the notice goes out before the silence begins; five days without him are no reason to send it at night
        import message_diet
        import notification_hours
        if notification_hours.quiet(now):
            return
        said = away_mode.watch(db_path, now)
        if said:
            row = away_mode.state(db_path)
            away_mode.stop(db_path)
            token = message_diet.RETURNING.set(True)
            try:
                message_diet.dispatch(said, lambda value: notify._post(*notify._telegram_configured()[1:], value) if notify._telegram_configured()[0] else False, db_path, now, 'urgent')
            finally:
                message_diet.RETURNING.reset(token)
                away_mode._save(away_mode.KEY, row, db_path)
    for name, job in (('away_mode', silent), ('away ideas', lambda: away_mode.settle(db_path, now)), ('month', lambda: month(db_path, now)), ('phone_later', lambda: phone_later.run(db_path, now)), ('phone_ready', lambda: phone_ready.refresh(db_path)), ('phone_card', lambda: phone_card.publish(db_path, now))):
        try:
            job()
        except Exception as exc:
            print(f'owner_watch {name} skipped: {type(exc).__name__}', flush=True)


def run(db_path=None, now=None):
    """Once a day (Indian day) every quick measurement; one that fails is tried again in the next run and hides no other."""
    _helpers(db_path, now)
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
