"""safety_presses.py - a button press or message of the owner is not lost when the run can not save.

Telegram forgets an update as soon as the robot confirms it, and the robot confirms before it answers (so nothing is answered in a
circle). When the save at the end failed, the press was gone for ever: Telegram had forgotten it, the database never knew it.
Now the updates of a run are first kept in the failure record, which survives a failed save. The next run compares it with the
position in the saved database: what the database does not know yet is handled again, at most TRIES times.

The record travels through a cache of a public repository. So it is encrypted and signed with a key made from the bot token.
Without a token, a runner or openssl nothing is kept and everything works as before.
"""
import base64
import hashlib
import hmac
import json
import os
import subprocess
import time

KEY = 'held_updates'
SAID = 'held_said'         # {update id: [signature of a reply that arrived]}: a second try does not say it again
NOW = {'id': None, 'token': ''}
TRIES = 2                 # an update that brings the inbox down may not do so for ever
KEEP = 3 * 86400          # seconds
MOST = 200
LARGEST = 512 * 1024      # bytes of the encrypted text
OPENSSL = ('openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '100000', '-md', 'sha256', '-salt')


def _keys(token):
    return [hmac.new(str(token).encode(), b'robot held updates ' + use, hashlib.sha256).hexdigest() for use in (b'lock', b'sign')]


def _openssl(data, key, *more):
    done = subprocess.run([*OPENSSL, *more, '-pass', 'env:HELD_PASS'], input=data, capture_output=True, timeout=20,
                          env={'PATH': os.environ.get('PATH', os.defpath), 'HELD_PASS': key}, check=True)
    return done.stdout


def lock(rows, token):
    key, sign = _keys(token)
    data = _openssl(json.dumps(rows, separators=(',', ':')).encode(), key)
    return hmac.new(sign.encode(), data, hashlib.sha256).hexdigest() + ':' + base64.b64encode(data).decode()


def unlock(text, token):
    """The kept rows; [] for anything that was not written by this robot with this bot."""
    try:
        key, sign = _keys(token)
        mark, body = text.split(':', 1)
        data = base64.b64decode(body, validate=True)
        if not hmac.compare_digest(mark, hmac.new(sign.encode(), data, hashlib.sha256).hexdigest()):
            return []
        rows = json.loads(_openssl(data, key, '-d'))
        return [row for row in rows if isinstance(row.get('update'), dict) and type(row['update'].get('update_id')) is int]
    except (AttributeError, OSError, TypeError, ValueError, subprocess.SubprocessError):
        return []


def before(updates, token, offset, now=None):
    """Call this after reading and before confirming. Returns (updates to handle, how many old ones are given up)."""
    handling(None)
    if not (os.environ.get('RUNNER_TEMP') and token):
        return updates, 0
    try:
        import run_failure
        import runtime_health
        now = time.time() if now is None else now
        path = runtime_health.state_path()
        state = run_failure.state_document(path)
        kept = unlock(state[KEY], token) if state.get(KEY) else []
        fresh = {row['update_id'] for row in updates if type(row.get('update_id')) is int}
        again, given_up = [], 0
        for row in kept:
            uid = row['update']['update_id']
            if not offset or uid < int(offset) or uid in fresh:      # saved, or Telegram itself still has it
                continue
            if row.get('tries', 0) >= TRIES or now - row.get('at', 0) > KEEP:
                given_up += 1
            else:
                again.append({'update': row['update'], 'at': row.get('at', now), 'tries': row.get('tries', 0) + 1})
        rows = again + [{'update': row, 'at': now, 'tries': 0} for row in updates if type(row.get('update_id')) is int]
        text = lock(rows[-MOST:], token) if rows else ''
        if len(text) > LARGEST:
            text = lock(again, token) if again else ''
        if text or state.pop(KEY, None):
            alive = {str(row['update']['update_id']) for row in rows}
            said = state.pop(SAID, None)
            said = {uid: marks for uid, marks in said.items() if uid in alive} if isinstance(said, dict) else {}
            if text:
                state[KEY] = text
                state.update({SAID: said} if said else {})
            run_failure.write_state(path, state)
        return [row['update'] for row in again] + list(updates), given_up
    except Exception as exc:                                         # this net must never stop the inbox itself
        print(f'Presses could not be kept for a second try ({type(exc).__name__}).')
        return updates, 0


def handling(uid, token=''):
    """Which update is being answered now (None = the answers are over)."""
    NOW.update(id=uid, token=str(token or ''))


def _mark(text):
    return hmac.new(_keys(NOW['token'])[1].encode(), str(text).encode(), hashlib.sha256).hexdigest()[:24]


def _said():
    import run_failure
    import runtime_health
    path = runtime_health.state_path()
    state = run_failure.state_document(path)
    said = state.get(SAID)
    return path, state, said if isinstance(said, dict) else {}


def already_said(text):
    """True when this reply to this same update reached the owner in the run that could not save."""
    if NOW['id'] is None or not (os.environ.get('RUNNER_TEMP') and NOW['token']):
        return False
    try:
        return _mark(text) in _said()[2].get(str(NOW['id']), [])
    except Exception:
        return False


def note_said(text):
    if NOW['id'] is None or not (os.environ.get('RUNNER_TEMP') and NOW['token']):
        return
    try:
        import run_failure
        path, state, said = _said()
        if not state.get(KEY):
            return                      # nothing is kept, so nothing can come a second time
        said.setdefault(str(NOW['id']), []).append(_mark(text))
        state[SAID] = said
        run_failure.write_state(path, state)
    except Exception as exc:
        print(f'A reply could not be noted ({type(exc).__name__}).')


def lost_text(count):
    """One line for the owner when even the second try did not reach the database."""
    return f'Meeru nokkina {count} button/message save avvaledu. Please aa button malli nokkandi.'
