"""safety_codes.py - one public line per run: step, result, reason code, counts. Nobody waits five days for a reason again.

  python3 safety_codes.py        (last step of a run; prints a GitHub notice, which everybody can read without signing in)

The line is built only from the closed lists below. A private reason (title, name, address, amount, message) is translated into
one of these codes; what fits none of them becomes "other". The finished line is checked once more against its own grammar, so
even a mistake in this file can not print a private word.
"""
import datetime as dt
import json
import os
from pathlib import Path
import re

import safety_book

RESULTS = ('ok', 'failed', 'cancelled', 'waited')
# The robot's own reason words (ready_queue.why_not_listed) -> code. Order matters: exact ones first.
LISTING = (
    ('paused', r'robot pause lo'), ('owner_off', r'meeru OFF'), ('checking', r'result robot malli check'), ('shop_test', r'Gumroad test OK kaaledu'),
    ('switch_off', r'Autolist OFF'), ('try_failed', r'pack try fail'), ('stopped_midway', r'madhyalo aagindi'), ('not_yet', r'inka run avvaledu'),
    ('shop_unread', r'list chadavaledu'), ('slots_used', r'slots vadesam'), ('title', r'packs title same'), ('truth', r'text files tho match'),
    ('text', r'listing text sari'), ('quality', r'quality check'), ('files', r'files purthi'), ('buyer', r'buyer check'), ('tried', r'already try'),
    ('spent', r'2 sarlu fail'), ('empty', r'kotha ready pack ledu'))
LISTING_CODES = ('listed', 'other', 'unread') + tuple(code for code, _pattern in LISTING)
GRAMMAR = re.compile(r'Robot codes (?P<day>\d{4}-\d\d-\d\d): run=(?P<run>\w+) step=(?P<step>\w+) reason=(?P<reason>\w+) today=\d{1,3}/\d{1,3} old_code=\d{1,3} '
                     r'listing=(?P<listing>\w+) listed=\d keys=(?P<keys>ok|soon|unknown)')


def valid(line):
    """True only for a line made of the closed lists."""
    import run_failure
    match = GRAMMAR.fullmatch(line)
    return bool(match and match['run'] in RESULTS and match['step'] in ('none', *run_failure.STEPS) and match['reason'] in safety_book.CODES
                and match['listing'] in LISTING_CODES)


def listing(db_path=None, now=None):
    """(code, number listed today)"""
    try:
        import gumroad_autolist
        import ready_queue
        count = min(9, int(gumroad_autolist.listed_today(db_path, now)))
        why = ready_queue.why_not_listed(db_path, now)
    except Exception:
        return 'unread', 0
    if not why:
        return 'listed' if count else 'other', count
    return next((code for code, pattern in LISTING if re.search(pattern, why)), 'other'), count


def keys(db_path=None, now=None):
    try:
        import safety_watch
        row = next((row for row in safety_watch.gates(db_path, now) if row['id'] == 'S3'), None)
        return 'unknown' if row is None else 'ok' if row['ok'] else 'soon'
    except Exception:
        return 'unknown'


def last_failure(state_path):
    """(step key, code) kept by red_run_doctor.record(), or ('none', 'none')."""
    import run_failure
    facts = run_failure.state_document(state_path).get('operational_health')
    saved = facts.get('red_diagnosis') if isinstance(facts, dict) else None
    if not isinstance(saved, dict) or saved.get('step') not in run_failure.STEPS:
        return 'none', 'none'
    return saved['step'], saved['code'] if saved.get('code') in safety_book.CODES else 'unknown'


def line(state_path, result='ok', db_path=None, now=None, outcomes='', failed_step=''):
    """The public line, or '' when it would not be clean."""
    import notification_hours
    import robot_health
    now = robot_health.utc(now)
    result = {'success': 'ok', 'failure': 'failed'}.get(result, result)
    step, reason = 'none', 'none'
    if result == 'failed':
        step, reason = last_failure(state_path) if failed_step else ('none', 'none')
        if not failed_step or reason == 'unknown':
            machine = safety_book.machine_code(outcomes)
            step, reason = ('workflow', machine or 'unknown') if machine or not failed_step else (step, reason)
    today = notification_hours.local_now(now).date()
    rows = [row for row in robot_health.run_history(now, state_path) if notification_hours.local_now(row['stamp']).date() == today]
    code, count = listing(db_path, now)
    text = (f"Robot codes {today}: run={result} step={step} reason={reason} today={min(999, sum(row['ok'] for row in rows))}/{min(999, len(rows))} "
            f"old_code={min(999, sum(row['fallback'] for row in rows))} listing={code} listed={count} keys={keys(db_path, now)}")
    return text if valid(text) else ''


def main(env=None):
    env = os.environ if env is None else env
    folder = Path(env['RUNNER_TEMP'])
    result = 'waited' if env.get('ROBOT_RAN') == 'false' else env.get('RUN_STATUS', 'failure')
    text = line(folder / 'robot-failure-state.json', result, outcomes=env.get('STEP_OUTCOMES', ''), failed_step='yes' if (folder / 'failure.txt').exists() else '')
    print('::notice title=Robot codes::' + text if text else 'Robot codes: the line was not clean and is not shown.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
