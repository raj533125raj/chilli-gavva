"""/sitelook on|off: the owner switches the shop look of the website (job T4). Default OFF."""
import os
import re

import site_look

COMMANDS = [{'cmd': '/sitelook', 'words': ['sitelook', 'site look'], 'help_en': 'New shop look of the website: /sitelook on|off',
             'help_te': 'Website kotha shop look: /sitelook on leda /sitelook off'}]


def handle(text, ctx):
    match = re.fullmatch(r'/?site ?look(?:@\w+)?(?:\s+(\w+))?', str(text or '').strip(), re.I)
    if not match:
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '')
    if owner and str(ctx.get('chat_id')) != owner:
        return None
    db, word = ctx.get('db_path'), (match.group(1) or 'status').lower()
    if word in ('on', 'off'):
        on = site_look.set_on(word == 'on', db)
        if on:
            return {'text': 'Website kotha shop look ON ✅ menu, pedda photos, chinna text.\n'
                            'Next site publish lo kanipistundi; nachakapothe malli paatha look ki marchachu.\nNext: /sitelook off (undo)'}
        return {'text': 'Website paatha look ki marchanu; next site publish lo kanipistundi.\nNext: /sitelook on'}
    if word != 'status':
        return {'text': 'Ila pampandi: /sitelook on leda /sitelook off.\nNext: /sitelook on'}
    on = site_look.is_on(db)
    return {'text': 'Website shop look: ' + ('ON ✅' if on else 'OFF (paatha look)') + '\nNext: /sitelook ' + ('off' if on else 'on')}
