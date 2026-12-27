"""phone_month.py - thirty days without the owner, played in a throw-away folder with the robot's own daily code (gate O4).

Every day new Drafts and questions arrive; nobody answers. Played for real: the 24-hour decisions (auto_approve), the parts of the daily run
(cowork_channel.robot_day), the cards and the message budget (message_diet), the away mode. Not played here: the shop and the building of
files - tools/phone_away_month.py does that too, and takes minutes. No network, no real clock, nothing of the real robot is touched.

    python phone_month.py [days]            # prints the measured numbers as JSON; the robot calls it once a week as a child process
"""
import collections
import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
START = dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)
HOURS = ((3, 30), (9, 0), (14, 15))                       # 09:00, 14:30 and 19:45 in India
WAIT_HOURS = 24 * 9                                       # an idea from the first silent days waits until the away mode begins (5 days) and three more
REVIEWS = ('score 88/100 | top: Clear use', 'score 52/100 | top: Too general', '', 'score 74/100 | top: Good format')


def arrive(day, db, now):
    """What a normal day brings and what would wait for him: a Draft, sometimes a proposal of the scout."""
    import guardrails
    names = ('Meal Notes', 'Garden Log', 'Study Week', 'Car Record', 'Reading List', 'Packing List', 'Pet Diary', 'Bill Calendar', 'Craft Orders', 'Room Plan')
    aid = guardrails.request_approval('public_draft', f'{names[day % 10]} for Beginners {day}', f'PRODUCT NAME: {names[day % 10]} {day}\nA calm printable page about topic {day * 7919}.', db_path=db)
    rows = [(aid, REVIEWS[day % 4])]
    if day % 5 == 2:
        rows.append((guardrails.request_approval('niche_proposal', f'New topic {day}', 'topic', db_path=db), ''))
    with guardrails.connect(db) as conn:
        for number, review in rows:
            conn.execute('UPDATE approvals SET ts=?, review=? WHERE id=?', (now.replace(tzinfo=None).isoformat(), review, number))


def open_questions(db, now):
    """(waiting items, the oldest in hours) of everything that waits for a yes or no and has a safe answer without him."""
    import away_mode
    import guardrails
    items = [item for item in guardrails.pending(db) if item['kind'] not in away_mode.ONLY_HE]
    ages = [(now.replace(tzinfo=None) - dt.datetime.fromisoformat(str(i['ts'])[:26].replace('Z', ''))).total_seconds() / 3600 for i in items]
    return len(items), max(ages, default=0)


def play(days=30, folder=None):
    import auto_approve
    import away_mode
    import cowork_channel
    import guardrails
    import message_diet
    import notify
    import phone_later
    from unittest.mock import patch
    root = Path(folder)
    db, phone, crashes, rows = str(root / 'robot.db'), [], collections.Counter(), []
    clock = [START]
    (root / 'products').mkdir(exist_ok=True)

    def post(_token, _chat, text, *_a, **_k):
        phone.append((clock[0], str(text)))
        return True

    def shut(*_a, **_k):
        raise OSError('no network here')
    env = {'TELEGRAM_CHAT_ID': '4242', 'CHILLI_PRODUCTS_DIR': str(root / 'products'), 'CHILLI_MARKETING_DIR': str(root / 'products' / 'marketing')}
    with contextlib.ExitStack() as stack:
        for patched in (patch.dict(os.environ, env), patch.object(guardrails, 'DB_PATH', db), patch.object(guardrails, 'KILL_FILE', str(root / 'KILL')),
                        patch.object(notify, '_telegram_configured', return_value=(True, 'fixture', '4242')), patch.object(notify, '_post', side_effect=post),
                        patch('socket.socket.connect', side_effect=shut), patch('urllib.request.urlopen', side_effect=shut), patch('time.sleep', lambda _s: None)):
            stack.enter_context(patched)
        guardrails.connect(db).close()
        away_mode.seen(db, START)
        for day in range(days):
            for run, (hour, minute) in enumerate(HOURS):
                now = clock[0] = START + dt.timedelta(days=day, hours=hour, minutes=minute)

                def step(name, call):
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            return call()
                    except Exception as problem:
                        crashes[f'{name}: {type(problem).__name__}: {str(problem)[:80]}'] += 1
                if run == 0:
                    step('arrive', lambda: arrive(day, db, now))
                step('decide', lambda: auto_approve.auto_decide_drafts(db, now))
                step('parts', lambda: cowork_channel.robot_day(db, now))
                phone_later._save([], db)                  # the rehearsal never plays itself or the self-check
                if day == 11 and run == 1:
                    step('sale', lambda: notify.send('Sale vachindi 🎉 Budget Pack\nNext: /sales', db, now))
                if day == 17 and run == 1:
                    step('trouble', lambda: notify.send('Save aagindi: test\nNext: /health', db, now))
                step('cards', lambda: message_diet.scheduled(lambda text: notify.send(text, db, now), db, now))
            rows.append(open_questions(db, now))
        away = bool(away_mode.state(db))
        clock[0] = now = START + dt.timedelta(days=days, hours=4)
        back = away_mode.seen(db, now) if away else ''
    return report(days, phone, crashes, rows, away, back)


def report(days, phone, crashes, rows, away, back):
    import notification_hours
    per_day = collections.Counter((notification_hours.local_now(when).date() - notification_hours.local_now(START).date()).days for when, _t in phone)
    silent = [text for when, text in phone if (when - START).days > 6]
    problems = [f'crash ({n}x) {text}' for text, n in crashes.items()]
    waited = max((hours for _n, hours in rows), default=0)
    if waited > WAIT_HOURS:
        problems.append(f'something waited {waited:.0f} hours for him')
    if days >= 20 and not away:
        problems.append('the away mode did not begin by itself')
    if days >= 20 and not any(text.startswith('Sale vachindi') for text in silent):
        problems.append('the sale was not told')
    if len(silent) > 4:
        problems.append(f'{len(silent)} messages while he is away')
    if away and (not back or len(back.split('\n')) > 5):
        problems.append('no short card on his return')
    return {'days': days, 'messages': len(phone), 'most_in_a_day': max(per_day.values(), default=0), 'messages_while_silent': len(silent), 'longest_wait_hours': round(waited),
            'most_open_questions': max((n for n, _h in rows), default=0), 'open_at_the_end': rows[-1][0] if rows else 0, 'problems': problems, 'return_card': back,
            'told': [text.split('\n')[0] for text in silent]}


def measure(db_path=None, now=None, runner=subprocess.run):
    """Play the month in a child process and keep the result as gate O4 (called by phone_later, once a week)."""
    import owner_watch
    env = {k: v for k, v in os.environ.items() if k in ('PATH', 'LANG', 'TZ')}
    with tempfile.TemporaryDirectory(prefix='owner-month-') as home:
        env.update(CHILLI_TEST='1', HOME=home, TMPDIR=home, PYTHONDONTWRITEBYTECODE='1')
        done = runner([sys.executable, str(ROOT / 'phone_month.py'), '30'], env=env, cwd=home, capture_output=True, text=True, timeout=240)
    found = json.loads(done.stdout.strip().split('\n')[-1])
    owner_watch.record('O4', 'pass, 30 rojulu' if not found['problems'] else found['problems'][0], not found['problems'], db_path, now)
    return found


if __name__ == '__main__':
    os.environ.setdefault('CHILLI_TEST', '1')
    with tempfile.TemporaryDirectory(prefix='owner-month-') as box:
        os.chdir(box)
        print(json.dumps(play(int(sys.argv[1]) if len(sys.argv) > 1 else 30, box), ensure_ascii=False))
