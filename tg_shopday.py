"""Y6-B: /shopday - what the daily look at the shop found; 'back N' puts the robot's earlier version of one product back (guarded queue)."""
import os
import re

import shop_day
from tg_menu import owner_reply

COMMANDS = []      # the menu line waits in docs/Y6-HANDOFF-today_menu.patch (today_menu.py belongs to another chat); the evening line names /shopday
TEXT = re.compile(r'/?shopday(?:@\w+)?(?:\s+(back|nijam)(?:\s+#?(\d+))?)?', re.I)


@owner_reply
def handle(text, ctx):
    found = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not found:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != owner:
        return None
    db, now, word = ctx.get('db_path'), ctx.get('now'), (found[1] or '').lower()
    if word and not str(text).strip().startswith('/'):
        return {'text': 'Owner command pampithe chestanu.\nNext: /shopday'}
    if word == 'nijam':
        shop_day.believe(db, now)
        return {'text': 'Sari. Aa products shop lo levu ani nenu kuda raasukuntanu; links teesestanu.\nNext: /shopday'}
    if word == 'back':
        if not found[2]:
            return {'text': 'Ye product? Number kuda ivvandi.\nNext: /shopday'}
        aid = int(found[2])
        done = shop_day.back(aid, db, now)
        if not done:
            return {'text': f'#{aid} lo marchadaniki emi ledu.\nNext: /shopday'}
        if done == ['off']:
            return {'text': f'#{aid} shop lo OFF undi. Malli pettadaniki okka command.\nNext: /relist {aid}'}
        words = ', '.join(shop_day.WORDS[w] for w in done)
        return {'text': f'Sari, #{aid} ki robot paatadi malli pedutundi: {words}.\nRojuki 3 products varaku; check ayyake pedutundi.\nNext: /shopday'}
    return {'text': shop_day.card(db, now)}
