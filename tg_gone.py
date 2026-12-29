"""/gone - products of the robot that somebody deleted in the shop, and the way back (owner only)"""
import os
import re

COMMANDS = [{'cmd': '/gone', 'words': ['gone'], 'help_en': 'Products deleted in the shop, and the way back', 'help_te': 'Shop lo delete ayina products, malli pettadam'}]
PRIORITY = 10


def handle(text, ctx):
    word = ' '.join(str(text).strip().split())
    match = re.fullmatch(r'/?gone(?:@\w+)?(?: (\d{1,9} (?:back|kavali)))?', word, re.I)
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import safety_gone
    return {'text': safety_gone.reply(match.group(1) or '', ctx.get('db_path'), ctx.get('now'))}
