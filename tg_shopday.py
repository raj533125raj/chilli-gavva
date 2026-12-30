"""Y6-B: /shopday - what the daily look at the shop found; 'back N' puts the robot's earlier version of one product back,
'code N' shows the codes of a product that never end, 'code N end' ends them (all through the guarded queue)."""
import os
import re

import shop_day
from tg_menu import owner_reply

COMMANDS = [
    {'cmd': '/shopday', 'words': ['shopday'], 'category': 'Sell',
     'help_en': 'What changed in the shop by hand, and what the robot still repairs',
     'help_te': 'Shop lo em marindi, robot emi sari chestundi.'},
]
TEXT = re.compile(r'/?shopday(?:@\w+)?(?:\s+(back|nijam|code)(?:\s+#?(\d+)(\s+end)?)?)?', re.I)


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
    if word in ('back', 'code') and not found[2]:
        return {'text': 'Ye product? Number kuda ivvandi.\nNext: /shopday'}
    if word == 'code':
        aid = int(found[2])
        names = (shop_day.end_codes(aid, db, now) if found[3] else shop_day.endless(db).get(aid, []))
        if not names:
            return {'text': f'#{aid} lo end date leni code ledu.\nNext: /shopday'}
        shown = ', '.join(re.sub(r'[^A-Za-z0-9_-]', '', name)[:30] for name in names[:5])
        if found[3]:
            return {'text': f'Sari, #{aid} code aaputanu: {shown}. Next robot run lo avutundi.\nNext: /shopday'}
        return {'text': f'#{aid} lo end date leni code: {shown}.\nAapithe evaru vaadaleru; ade code malli raadu. Unchalante emi cheyyakandi.\nNext: /shopday code {aid} end'}
    if word == 'back':
        aid = int(found[2])
        done = shop_day.back(aid, db, now)
        if not done:
            return {'text': f'#{aid} lo marchadaniki emi ledu.\nNext: /shopday'}
        if done == ['off']:
            return {'text': f'#{aid} shop lo OFF undi. Malli pettadaniki okka command.\nNext: /relist {aid}'}
        words = ', '.join(shop_day.WORDS[w] for w in done)
        return {'text': f'Sari, #{aid} ki robot paatadi malli pedutundi: {words}.\nRojuki 3 products varaku; check ayyake pedutundi.\nNext: /shopday'}
    return {'text': shop_day.card(db, now)}
