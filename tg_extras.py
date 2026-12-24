"""U6-J: /extras - two store features, both off until the owner says on."""
import os
import re

COMMANDS = [{'cmd': '/extras', 'category': 'Sell', 'words': ['shop extras'],
             'help_en': '/extras - facts table on product pages; New Year code taken off by itself; both off at first',
             'help_te': '/extras - product page lo facts table; New Year code ade taggutundi; meere ON cheyali'}]
TEXT = re.compile(r'(?:/extras|shop extras)(?:@\w+)?(?:\s+(facts|auto)\s+(on|off))?', re.I)


def handle(text, ctx):
    found = TEXT.fullmatch(' '.join(str(text or '').split()))
    if not found:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import shop_extras
    if found[1]:
        shop_extras.set_switch(found[1].lower(), found[2].lower(), ctx.get('db_path'))
    return {'text': shop_extras.card_text(ctx.get('db_path'), ctx.get('now'))}
