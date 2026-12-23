"""T1-H-2: the owner's switch for file_upgrade - /autofiles on | off | status. OFF until the owner turns it on."""
import os
import re

import file_upgrade
import gumroad_autolist as auto
from tg_menu import owner_reply

COMMANDS = [
    {'cmd': '/autofiles', 'words': ['autofiles'], 'category': 'Sell',
     'help_en': 'New product files go to Gumroad by themselves: on, off or status',
     'help_te': 'Kotha product files Gumroad ki robot pampadam on/off/status.'},
]


@owner_reply
def handle(text, ctx):
    command = re.fullmatch(r'/?autofiles(?:@\w+)?(?:\s+(\S+))?', str(text).strip(), re.I)
    if not command:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != owner:
        return None
    db, value = ctx.get('db_path'), (command[1] or 'status').lower()
    if value in ('on', 'off') and not str(text).strip().startswith('/'):
        return {'text': 'Owner command pampithe chestanu.\nNext: /autofiles ' + value}
    if value == 'on':
        auto.put(file_upgrade.SWITCH, True, db)
        return {'text': 'Files robot ON. Check ayina kotha file ni same product lo pedathanu, rojuki 3 varaku.\n'
                        'Peru, price, link marchanu.\nNext: /autofiles status'}
    if value == 'off':
        auto.put(file_upgrade.SWITCH, False, db)
        return {'text': 'Files robot OFF. Kotha files ni meere /files tho marchali.\nNext: /autofiles status'}
    if value != 'status':
        return {'text': 'on, off leda status lo okati ivvandi.\nNext: /autofiles status'}
    return {'text': file_upgrade.status(db, ctx.get('products_dir'))}
