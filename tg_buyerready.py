"""Owner-only opt-in buyer-ready listing gate; does not turn listing automation on."""
import os
import re
import gumroad_autolist as auto

COMMANDS = [{'cmd': '/buyerready', 'words': ['buyerready'], 'help_en': 'Buyer-ready gate on/off/status', 'help_te': 'Buyer-ready gate on/off/status'}]


def handle(text, ctx):
    match = re.fullmatch(r'/?buyerready(?:@\w+)?(?:\s+(on|off|status))?', str(text).strip(), re.I)
    if not match:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    action = (match[1] or 'status').lower()
    db = ctx.get('db_path')
    if action in ('on', 'off') and not str(text).strip().startswith('/'):
        return {'text': 'Owner command pampithe chestanu.\nNext: /buyerready '+action}
    if action in ('on', 'off'):
        auto.put('buyer_ready_on', action == 'on', db)
    on = auto.get('buyer_ready_on', False, db) is True
    return {'text': 'Buyer-ready '+('ON: 6/6 packs matrame listing.' if on else 'OFF: normal buyer guards untayi.')+'\nNext: /buyerready '+('off' if on else 'on')}
