"""/keys - when does each key of the robot end, and how is a new one made? (owner only; names, never values)"""
import os
import re

COMMANDS = [{'cmd': '/keys', 'words': ['keys', 'key dates'], 'help_en': 'When the robot keys end', 'help_te': 'Robot keys eppudu end avutayi'}]
PRIORITY = 10


def handle(text, ctx):
    word = ' '.join(str(text).strip().split())
    match = re.fullmatch(r'/?keys(?:@\w+)?(?: ([\w ./-]{1,40}))?|key dates', word, re.I)
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import safety_keys
    return {'text': safety_keys.reply(match.group(1) or '', ctx.get('db_path'), ctx.get('now'))}
