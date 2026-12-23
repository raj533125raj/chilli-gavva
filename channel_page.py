"""T5-B-2: the channel's own page: picture, description and pinned welcome, set only after ONE owner yes.

/channel page        shows the picture and the words
/channel page yes    sets what the bot has the right to set (Telegram confirms each part), names what is missing
/channel page no     drops it
The robot tries the missing parts again once a day (channel_check.daily's fresh rights), never twice the same part.
"""
import tempfile
from pathlib import Path

import gumroad_autolist as auto
import public_channel

KEY = 'channel_page'
ABOUT = ('Short, useful tips for budgets, job search, study and freelance work. Free tools and printables. '
         'Now and then a new ready-made template from our store. One or two posts a day.')
TITLE_RIGHT = "'Change Channel Info' ON"


def state(db_path=None):
    value = auto.get(KEY, {}, db_path)
    return value if isinstance(value, dict) else {}


def owner_text():
    return 'Channel page ila untundi (paina picture):\n' + ABOUT + '\nWelcome post kuda pin chestanu.\nNext: /channel page yes leda /channel page no'


def draw(folder):
    import channel_art
    return channel_art.channel_picture(Path(folder) / 'channel-picture.png')


def _telegram():
    import notify
    import telegram_inbox as inbox
    _ok, token, _chat = notify._telegram_configured()
    if not token:
        return None

    def call(method, fields, photo=None):
        if photo:
            reply = inbox._call_multipart(token, method, fields, {'photo': (Path(photo).name, Path(photo).read_bytes())})
        else:
            reply = inbox._call(token, method, fields)
        return isinstance(reply, dict) and reply.get('ok') is True
    return call


def apply(db_path=None, now=None, call=None):
    """Set the parts that are approved, allowed and not done yet. Returns the parts set now."""
    import channel_check
    import guardrails
    saved = state(db_path)
    name = channel_check.connected(db_path)
    rights = auto.get(channel_check.STATE, {}, db_path) or {}
    if saved.get('state') != 'yes' or not name or rights.get('name') != name or not rights.get('info') \
            or not guardrails.automation_allowed(db_path):
        return []
    if call is None:
        call = _telegram() if guardrails._TEST_DATABASE is None else None
        if call is None:
            return []
    done, new = list(saved.get('done', [])), []
    if 'description' not in done and call('setChatDescription', {'chat_id': name, 'description': ABOUT}):
        new.append('description')
    if 'picture' not in done:
        with tempfile.TemporaryDirectory() as folder:
            picture = draw(folder)
            if picture and call('setChatPhoto', {'chat_id': name}, picture):
                new.append('picture')
    auto.put(KEY, {'state': 'yes', 'done': done + new}, db_path)
    return new


def decide(yes, db_path=None, now=None, call=None):
    """The owner's one yes covers picture, description and the pinned welcome post."""
    import channel_check
    import channel_welcome
    if not yes:
        auto.put(KEY, {'state': 'no', 'done': state(db_path).get('done', [])}, db_path)
        return 'Sari, channel page ni nenu marchanu.\nNext: /channel status'
    auto.put(KEY, {'state': 'yes', 'done': state(db_path).get('done', [])}, db_path)
    channel_welcome.decide(True, db_path, now)
    apply(db_path, now, call)
    done = state(db_path)['done']
    if len(done) == 2:
        return 'Channel picture + description pettanu ✅. Welcome post next run lo pin chestanu.\nNext: /channel status'
    rights = auto.get(channel_check.STATE, {}, db_path) or {}
    if not channel_check.connected(db_path):
        return 'Sari ✅. Channel connect ayyaka picture, description, welcome pettestanu.\nNext: /channel check'
    if not rights.get('info'):
        return ('Sari ✅, kani picture/description marche right ledu.\n' + channel_check.MANAGE + '@' + channel_check.BOT + ' → '
                + TITLE_RIGHT + ' → Save (✓).\nNext: /channel check')
    return 'Sari ✅. Telegram ippudu anni teesukoledu; repu malli try chestanu.\nNext: /channel status'


def status_line(db_path=None):
    saved = state(db_path)
    return {'yes': f"page {len(saved.get('done', []))}/2 set", 'no': 'page vaddu'}.get(saved.get('state'), 'page draft ready (/channel page)')
