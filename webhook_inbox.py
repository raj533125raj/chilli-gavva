"""Read the private Worker Telegram queue; acknowledge only prior saved receipts."""
import json
import re
import always_on

CACHED = {'/status','/today','/listed','/autolist status','/help','/health'}
RECEIPTS = 'worker_update_receipts'


def receipts(db_path=None):
    import telegram_inbox as inbox
    raw = inbox.get_state(RECEIPTS,'[]',db_path)
    try:
        values = json.loads(raw) if isinstance(raw,str) else raw
        return [v for v in values if type(v) is int] if isinstance(values,list) else []
    except (ValueError,TypeError):
        return []


def save_receipts(values, db_path=None):
    import telegram_inbox as inbox
    inbox.set_state(RECEIPTS,json.dumps(values[-5000:]),db_path)


def expected_url():
    url, secret = always_on.settings()
    return url + '/telegram-webhook' if url and secret else ''


def fetch(db_path=None, required=False, call=None):
    import telegram_inbox as inbox
    call = call or always_on.call
    try:
        reply = call('/telegram-updates')
    except (OSError,ValueError,TypeError):
        reply = None
    if not isinstance(reply,dict) or reply.get('ok') is not True or not isinstance(reply.get('updates'),list):
        if required:
            raise RuntimeError('Worker Telegram queue could not be read; updates retained.')
        return []
    rows = reply['updates']
    if len(rows)>100 or any(not isinstance(r,dict) or not isinstance(r.get('update'),dict)
                            or type(r['update'].get('update_id')) is not int for r in rows):
        raise RuntimeError('Worker Telegram queue response invalid; updates retained.')
    saved = receipts(db_path)
    confirmed = [r['update']['update_id'] for r in rows if r['update']['update_id'] in saved]
    if confirmed:
        try:
            ack = call('/telegram-ack',dict(ids=confirmed))
        except (OSError,ValueError,TypeError):
            ack = None
        if not isinstance(ack,dict) or ack.get('ok') is not True:
            # Processing receipts still dedupe while acknowledgment is retried next run.
            pass
    return [r for r in rows if r['update']['update_id'] not in saved]


def was_answered(row):
    update = row['update']
    message = update.get('message') or update.get('edited_message') or {}
    command = re.sub(r'^/(\w+)@\w+(?=\s|$)',r'/\1',str(message.get('text') or '').strip().lower())
    if row.get('instant_answered') is not True:
        return False
    import phone_card
    data = str((update.get('callback_query') or {}).get('data') or '')
    if data:                                   # a page or a relative of a finished card: the alarm clock has shown it
        return phone_card.pressed(data) is not None or data.startswith('go:') and data[3:] in phone_card.READ
    said = ' '.join(command.split()).rstrip(' ?.!')
    return command in CACHED or said in phone_card.words()
