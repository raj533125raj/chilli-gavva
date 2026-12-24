"""U6-D: /second - the 'next pack' line in new files, and the thank-you code for a second pack."""
import os
import re

COMMANDS = [{'cmd': '/second', 'category': 'Sell', 'words': ['second pack'],
             'help_en': '/second on|off - next-pack line in files; /second yes 10|15|20 - buyers-only code; /second stop',
             'help_te': '/second - konna vallu rendo pack konela: files lo okka line, receipt lo code'}]
TEXT = re.compile(r'(?:/second|second pack)(?:@\w+)?(?:\s+(?:(on|off|stop|status)|yes\s+(10|15|20)))?', re.I)


def handle(text, ctx):
    found = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not found:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import gumroad_autolist as auto
    import next_step
    import second_pack
    db, now, word = ctx.get('db_path'), ctx.get('now'), (found[1] or '').lower()
    if word in ('on', 'off'):
        auto.put(next_step.SWITCH, word == 'on', db)
    elif word == 'stop':
        second_pack.stop(db)
    elif found[2]:
        second_pack.say_yes(found[2], db, now)
    return {'text': second_pack.card_text(db, now)}
