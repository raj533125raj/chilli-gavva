"""phone_outbox.py - no answer is lost: when Telegram did not take it, or when the robot run died in the middle of a message.

A message is marked as read before it is answered (so that it can never be done twice). That is why two notes are kept here:
* UNSENT: answers Telegram did not take; they go out first in the next run, for twelve hours.
* OPEN: the message that is being answered right now; when a run finds one from an earlier run, that run died. A question is simply answered
  again; a message that may have changed something is not repeated: he is told and looks himself.
"""
import json
import time

UNSENT, OPEN = 'phone_unsent', 'phone_open'
HOURS, MOST = 12, 8
LATE = '(Mundu vellani answer:)'


def _load(key, db_path):
    import telegram_inbox as inbox
    try:
        return json.loads(inbox.get_state(key, '', db_path) or 'null')
    except (ValueError, TypeError):
        return None


def _save(key, value, db_path):
    import telegram_inbox as inbox
    inbox.set_state(key, json.dumps(value) if value else '', db_path)


def keep(text, buttons=None, db_path=None):
    """An answer that did not go out. Private amounts keep their mark."""
    from owner_private import OwnerPrivateText
    rows = _load(UNSENT, db_path) or []
    rows = [row for row in rows if isinstance(row, dict)][-(MOST - 1):]
    rows.append({'text': str(text)[:3500], 'buttons': buttons, 'private': isinstance(text, OwnerPrivateText), 'at': time.time()})
    _save(UNSENT, rows, db_path)


def flush(send, db_path=None):
    """Send what waited; send(text, buttons) -> True when Telegram took it. The first refusal stops: Telegram is still away."""
    from owner_private import OwnerPrivateText
    rows = _load(UNSENT, db_path)
    if not isinstance(rows, list) or not rows:
        return 0
    rows = [row for row in rows if isinstance(row, dict) and 0 <= time.time() - float(row.get('at') or 0) <= HOURS * 3600]
    sent = 0
    while rows:
        text = ('' if rows[0]['text'].startswith(LATE) else LATE + '\n') + rows[0]['text']         # he may have seen it: a lost receipt looks the same
        text = OwnerPrivateText(text) if rows[0].get('private') else text
        left = rows[1:]
        _save(UNSENT, left, db_path)                      # first off the list: twice is worse than late
        if not send(text, rows[0].get('buttons')):
            _save(UNSENT, rows, db_path)
            return sent
        sent, rows = sent + 1, left
    _save(UNSENT, None, db_path)
    return sent


def begin(update_id, words, db_path=None):
    _save(OPEN, {'id': update_id, 'words': str(words or '')[:200], 'at': time.time()}, db_path)


def done(db_path=None):
    if _load(OPEN, db_path):
        _save(OPEN, None, db_path)


def broken(db_path=None):
    """The message a dead run left open, once: ('ask', words) = answer it now, ('tell', text) = say that it stopped, or None."""
    row = _load(OPEN, db_path)
    if not isinstance(row, dict):
        return None
    _save(OPEN, None, db_path)
    if not 0 <= time.time() - float(row.get('at') or 0) <= HOURS * 3600:
        return None
    import phone_card
    import phone_words
    words = str(row.get('words') or '').strip()
    meant = phone_words.route(words)
    command = meant if isinstance(meant, str) else words.lower()
    if command in phone_card.READ:
        return 'ask', command
    said = f'"{words[:60]}"' if words and ':' not in words[:3] and not words.startswith(('a:', 'r:', 'y:', 'v:', 'yes:')) else 'Mee button'
    return 'tell', f'{said} madhyalo robot aagindi. Ayyindo ledo okasari chudandi; avvakapothe malli pampandi.\nNext: /status'
