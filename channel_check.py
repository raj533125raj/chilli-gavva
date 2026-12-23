"""T5-A: connect the buyer channel by ASKING Telegram, not by waiting for a "you became admin" event.

Why: Telegram only creates my_chat_member events when every reader asks for them, and the door-bell Worker did
not. So the owner made the channel and the robot never noticed. Now any of these connects it:
  * a channel post forwarded to the bot,
  * the @name or t.me link typed alone,
  * /channel @name  (or /channel check).
The robot asks getChat + getChatMember and says "connected", or exactly which right is missing with the taps.
Once a day it asks again, silently; the owner hears only a change. Connecting never posts: /channel on does.
Only the channel name is ever printed; the token never leaves the request address.
"""
import datetime as dt
import json
import re
import urllib.error
import urllib.request

import gumroad_autolist as auto
import public_channel

BOT = 'chilligavvabot'
# The owner made this public channel on 21 Dec 2026. Only the daily check uses it, and only until another name is given.
KNOWN = '@chilligavvaplanners'
WANTED, STATE, DAY = 'channel_wanted', 'channel_check_state', 'channel_check_day'
API = 'https://api.telegram.org/bot{token}/{method}'
_LINK = re.compile(r'(?:https?://)?(?:www\.)?(?:t|telegram)\.me/(?:s/)?([A-Za-z][A-Za-z0-9_]{4,31})(?:/\d+)?/?(?:\?\S*)?\Z', re.I)
MANAGE = 'Channel name → Edit (pencil) → Administrators → '


def parse_name(text):
    """'@name' (lower case) from an @name or a t.me link typed alone, else ''. Invite links (+...) have no name."""
    value = str(text or '').strip()
    match = _LINK.fullmatch(value)
    name = '@' + match[1] if match else value
    if name.lower() in ('@' + BOT, '@joinchat', '@share') or not public_channel.USERNAME.fullmatch(name):
        return ''
    return name.lower()


def ask(token, method, params, opener=None):
    """(ok, result, error code, words). Code 0 = Telegram could not be reached. Read-only methods only."""
    request = urllib.request.Request(API.format(token=token, method=method), data=json.dumps(params).encode(),
                                     headers={'Content-Type': 'application/json'})
    try:
        with (opener or urllib.request.urlopen)(request, timeout=15) as response:
            data = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        try:
            data = json.loads(exc.read().decode('utf-8'))
        except (ValueError, OSError):
            data = {}
        return False, None, exc.code, str(data.get('description') or '')[:200] if isinstance(data, dict) else ''
    except (OSError, ValueError):
        return False, None, 0, ''
    if not isinstance(data, dict) or data.get('ok') is not True:
        code = data.get('error_code') if isinstance(data, dict) else 0
        return False, None, code if type(code) is int else 0, ''
    return True, data.get('result'), 200, ''


def look(name, token, call=None):
    """What Telegram says now: {'state', 'name', 'id', 'members', 'pin', 'info', 'photo', 'about'}.
    state: ready | no_post | not_admin | not_channel | not_found | unknown (network trouble: decide nothing)."""
    out = {'state': 'unknown', 'name': name, 'id': None, 'members': None, 'pin': False, 'info': False,
           'photo': False, 'about': ''}
    if call is None:
        if not token:
            return out                                       # no token here: nothing can be asked, decide nothing
        call = lambda method, params: ask(token, method, params)  # noqa: E731
    ok, chat, code, _words = call('getChat', {'chat_id': name})
    if not ok:
        out['state'] = 'not_found' if code in (400, 403, 404) else 'unknown'
        return out
    if not isinstance(chat, dict):
        return out
    if chat.get('type') != 'channel':
        out['state'] = 'not_channel'
        return out
    out.update(id=chat.get('id'), photo=bool(chat.get('photo')), about=str(chat.get('description') or '')[:300])
    head = str(token or '').split(':', 1)[0]
    bot_id = int(head) if head.isdigit() else None
    if bot_id is None:
        ok, me, _code, _words = call('getMe', {})
        bot_id = me.get('id') if ok and isinstance(me, dict) else None
        if type(bot_id) is not int:
            return out
    ok, member, code, _words = call('getChatMember', {'chat_id': name, 'user_id': bot_id})
    if not ok:
        # Telegram hides a channel's member list from everyone who is not its admin.
        out['state'] = 'not_admin' if code in (400, 403) else 'unknown'
        return out
    if not isinstance(member, dict):
        return out
    if member.get('status') != 'administrator':
        out['state'] = 'not_admin'
        return out
    out['pin'] = member.get('can_edit_messages') is True      # pinning in a channel needs this right
    out['info'] = member.get('can_change_info') is True
    out['state'] = 'ready' if member.get('can_post_messages') is True else 'no_post'
    ok, count, _code, _words = call('getChatMemberCount', {'chat_id': name})
    out['members'] = count if ok and type(count) is int else None
    return out


def connected(db_path=None):
    name = auto.get('connected_public_channel', '', db_path)
    return name if isinstance(name, str) and public_channel.USERNAME.fullmatch(name) else ''


def wanted(db_path=None):
    name = auto.get(WANTED, '', db_path)
    return name if isinstance(name, str) and public_channel.USERNAME.fullmatch(name) else ''


def _save(found, db_path=None, posts_on=False):
    """Write what Telegram confirmed. Lost rights always stop the posts; a network problem changes nothing."""
    name, state = found['name'], found['state']
    if state == 'unknown':
        return
    auto.put(STATE, {'name': name, 'state': state, 'pin': found['pin'], 'info': found['info'],
                     'photo': found['photo'], 'about': bool(found['about']), 'members': found['members']}, db_path)
    if state == 'ready':
        if public_channel.username(db_path) not in ('', name):
            auto.put('public_channel', '', db_path)          # a different channel starts OFF
        auto.put('connected_public_channel', name, db_path)
        auto.put('connected_public_channel_id', found['id'], db_path)
        if posts_on:
            auto.put('public_channel', name, db_path)
        return
    if public_channel.username(db_path) == name:
        auto.put('public_channel', '', db_path)
    if connected(db_path) == name:
        auto.put('connected_public_channel', '', db_path)
        auto.put('connected_public_channel_id', None, db_path)


def owner_text(found, posts_on=False):
    """At most 5 lines, one Next line: connected, or the ONE thing that is missing and its taps."""
    name, state = found['name'], found['state']
    if state == 'ready':
        people = f" ({found['members']} members)" if found['members'] is not None else ''
        extra = ('' if found['pin'] else "\nPin kosam: " + MANAGE + '@' + BOT + " → 'Edit Messages' ON (optional).")
        return ('Channel ' + name + people + ' connected ✅.' + (' Posts ON.' if posts_on else ' Posts inka OFF.') + extra
                + '\nNext: ' + ('/channel preview' if posts_on else '/channel on'))
    if state == 'no_post':
        return ('Channel ' + name + " lo nenu admin ne, kani 'Post Messages' OFF lo undi.\n" + MANAGE + '@' + BOT
                + " → 'Post Messages' ON → Save (✓).\nNext: /channel check")
    if state == 'not_admin':
        return ('Channel ' + name + ' dorikindi, kani nenu daanilo admin kaadu.\n' + MANAGE + 'Add Admin → @' + BOT
                + " ani vetakandi → 'Post Messages' ON → Save (✓).\nNext: /channel check")
    if state == 'not_channel':
        return ('Idi channel kaadu; group leda person peru.\nTelegram lo channel terichi, akkadi @name pampandi.'
                '\nNext: /channel @name')
    if state == 'not_found':
        return ('Telegram lo ' + name + ' dorakaledu.\nPeru lo spelling chudandi. Private channel aithe: Edit → Channel '
                'Type → Public Channel → Save.\nNext: /channel @name')
    return 'Telegram ippudu answer ivvaledu; emi marchaledu. Repu nene malli chustanu.\nNext: /channel check'


def connect(name, token, db_path=None, call=None, posts_on=False, now=None):
    """The owner gave a name: remember it, ask Telegram, save, answer once."""
    auto.put(WANTED, name, db_path)
    found = look(name, token, call)
    _save(found, db_path, posts_on)
    if found['state'] != 'unknown':
        auto.put(DAY, auto.local_day(now), db_path)          # the daily check need not repeat this today
    return owner_text(found, posts_on and found['state'] == 'ready')


def forwarded_name(message):
    """(@name, True) of a forwarded public-channel post, ('', True) for a private channel, ('', False) otherwise."""
    message = message if isinstance(message, dict) else {}
    origin = message.get('forward_origin')
    chat = origin.get('chat') if isinstance(origin, dict) and origin.get('type') == 'channel' else None
    chat = chat or message.get('forward_from_chat')
    if not isinstance(chat, dict) or chat.get('type') != 'channel':
        return '', False
    return parse_name('@' + str(chat.get('username') or '')), True


def forwarded(message, token, db_path=None, call=None, now=None):
    """Answer for a forwarded channel post, or '' when this message is not about connecting OUR channel.
    With a channel already connected, posts of other channels keep their old meaning (ideas for the inbox)."""
    name, is_channel = forwarded_name(message)
    if not is_channel:
        return ''
    current = connected(db_path)
    if current and name != current:
        return ''
    if not name:
        return ('Ee channel private; daaniki @name ledu.\nEdit → Channel Type → Public Channel → peru pettandi → Save.'
                '\nNext: /channel @name')
    if name == public_channel.username(db_path):
        return connect(name, token, db_path, call, True, now)
    return connect(name, token, db_path, call, False, now)


def daily(db_path=None, now=None, token=None, call=None, tell=None):
    """Once a day: ask again. Returns the text the owner got, or '' (nothing changed / nothing known)."""
    import guardrails
    today = auto.local_day(now)
    if auto.get(DAY, '', db_path) == today:
        return ''
    name = connected(db_path) or public_channel.username(db_path) or wanted(db_path) or KNOWN
    if token is None and call is None:
        if guardrails._TEST_DATABASE is not None:
            return ''                                        # an offline run never asks Telegram
        import notify
        _ready, token, _chat = notify._telegram_configured()
        if not token:
            return ''
    before = auto.get(STATE, {}, db_path)
    before = before.get('state', '') if isinstance(before, dict) and before.get('name') == name else ''
    was_on = public_channel.username(db_path) == name
    found = look(name, token, call)
    if found['state'] == 'unknown':
        return ''                                            # tried again at the next run, nothing is decided
    auto.put(DAY, today, db_path)
    linked = connected(db_path) == name
    _save(found, db_path)
    if found['state'] == 'ready' and call is None:
        __import__('channel_page').apply(db_path, now)       # T5-B-2: parts the owner said yes to, once the right is there
    if found['state'] == before or (found['state'] == 'ready' and linked):
        return ''
    text = owner_text(found, was_on and found['state'] == 'ready')
    if linked or was_on:
        text = 'Channel posts aapanu. ' + text
    if tell is None:
        import message_diet
        message_diet.enqueue(text, db_path, now, group='robot')
    else:
        tell(text)
    return text


def status_line(db_path=None):
    """One short piece for /channel status."""
    saved = auto.get(STATE, {}, db_path)
    if not isinstance(saved, dict) or not saved.get('name'):
        return 'Connect: inka check cheyaledu'
    words = {'ready': 'connected ✅', 'no_post': "'Post Messages' OFF", 'not_admin': 'bot admin kaadu',
             'not_found': 'dorakaledu', 'not_channel': 'channel kaadu'}
    return 'Connect: ' + saved['name'] + ' ' + words.get(saved.get('state'), 'inka check cheyaledu')
