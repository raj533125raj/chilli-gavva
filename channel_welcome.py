"""Q4-D-1: the buyer channel's pinned welcome post.

The robot writes ONE welcome post DRAFT that explains the channel in simple words. It waits as a /todo row
(owner_todo row via docs/Q4-HANDOFF-channel-welcome-todo.patch; until then `/channel welcome` shows it).
Only after the owner says yes ("Todo yes welcome" or "/channel welcome yes") AND /channel @name is set AND the
Autolist switch is ON is it posted once in the channel and pinned. "no" drops it. Never resent, no money amounts.
"""
import datetime as dt
import hashlib

KEY = 'channel_welcome'
TEXT = ('Welcome! This channel shares short tips for everyday records: budgets, freelance work, '
        'study plans, pets and job search.\n'
        'Some posts link to a ready template in our store, and new free samples are shared here too.\n'
        'At most 3 posts a day.\n'
        'You can leave any time with the Leave button.')


def text():
    return TEXT


def state(db_path=None):
    """'draft' (waiting for the owner), 'approved', 'rejected', 'sent' or 'uncertain'."""
    import gumroad_autolist as auto
    value = auto.get(KEY, {}, db_path)
    return value.get('state', 'draft') if isinstance(value, dict) else 'draft'


def _put(value, db_path=None, now=None):
    import gumroad_autolist as auto
    auto.put(KEY, {'state': value, 'day': auto.local_day(now)}, db_path)


def decide(yes, db_path=None, now=None):
    """The owner's yes/no. Only a waiting draft can be decided; a sent post never changes."""
    if state(db_path) not in ('draft', 'approved', 'rejected'):
        return False
    _put('approved' if yes else 'rejected', db_path, now)
    return True


def todo_rows(db_path=None):
    """One owner_todo row while the draft waits (shape of owner_todo._item)."""
    if state(db_path) != 'draft':
        return []
    import public_channel
    if not public_channel.username(db_path):
        return []   # lead 17 Dec: no channel yet -> no /todo row (otherwise /todo is never empty)
    import owner_todo
    return [owner_todo._item('welcome', 'channel', 50, 'Buyer Channel: pinned welcome post draft',
                             TEXT.replace('\n', ' ')[:300], 'Todo yes welcome',
                             'channel set + Autolist ON ayyaka okkasari post chesi pin chestanu',
                             'Todo no welcome', 'welcome post vaddu; pampanu')]


def owner_text(db_path=None):
    """/channel welcome: the draft as it would go out (Tenglish header, buyer text as is), <= 5 header lines."""
    import public_channel
    now_state = state(db_path)
    head = {'draft': 'Welcome post draft (pin chestanu):',
            'approved': 'Welcome post OK ✅; ' + ('next run lo post + pin.' if public_channel.username(db_path)
                                                 else 'channel set cheyaledu, inka pampanu.'),
            'rejected': 'Welcome post vaddu annaru; pampanu.',
            'sent': 'Welcome post channel lo pin ayyindi ✅',
            'uncertain': 'Welcome post pampanu kani confirm raledu; malli pampanu.'}[now_state]
    step = ('/channel welcome yes leda /channel welcome no' if now_state in ('draft', 'rejected')
            else '/channel status')
    return head + '\n\n' + TEXT + '\n\nNext: ' + step


def run(db_path=None, now=None, send=None, pin=None, env=None):
    """Post + pin the approved welcome post once. Returns True when it was sent now."""
    import gumroad_autolist as auto
    import guardrails
    import notification_hours
    import public_channel
    import secret_guard
    import sell_ready
    now = now or dt.datetime.now(dt.timezone.utc)
    channel = public_channel.username(db_path)
    if state(db_path) != 'approved' or not channel or not auto.enabled(db_path) \
            or not guardrails.automation_allowed(db_path) or notification_hours.quiet(now):
        return False
    if sell_ready.check_money_text(TEXT) or secret_guard.scan_text(TEXT):
        return False
    if send is None or pin is None:
        import notify
        _configured, token, _chat = notify._telegram_configured()
        if not token:
            return False
        import telegram_inbox
        send = send or (lambda target, value: telegram_inbox._call(token, 'sendMessage', {'chat_id': target, 'text': value}))
        pin = pin or (lambda target, message_id: telegram_inbox._call(
            token, 'pinChatMessage', {'chat_id': target, 'message_id': message_id, 'disable_notification': True}))
    day = auto.local_day(now)
    test_env = {} if guardrails._TEST_DATABASE is not None and env is None else env
    reserved = public_channel.claim(channel, hashlib.sha256(('welcome:' + channel).encode()).hexdigest(), day,
                                    db_path, env=test_env)
    if reserved != 'reserved':
        return False
    _put('uncertain', db_path, now)            # reserved before sending: an unclear delivery is never repeated
    try:
        reply = send(channel, TEXT)
    except Exception:
        reply = None
    message_id = ((reply or {}).get('result') or {}).get('message_id') if isinstance(reply, dict) else None
    if not reply:
        return False
    _put('sent', db_path, now)
    if message_id:
        try:
            pin(channel, message_id)
        except Exception:
            pass                                   # posted; the owner can pin it by hand
    import message_diet
    message_diet.enqueue('Buyer Channel lo welcome post pettanu, pin chesanu.\nNext: /channel status', db_path, now,
                         group='post')
    return True


def status_line(db_path=None):
    """Short words for the /channel status queue line."""
    return {'draft': 'welcome post draft waiting (/channel welcome)', 'approved': 'welcome post OK, pin pending',
            'rejected': 'welcome post vaddu', 'sent': 'welcome post pinned ✅',
            'uncertain': 'welcome post confirm raledu'}[state(db_path)]
