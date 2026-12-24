"""U6-I-1: /money - one private card: visitors, sales, best product and ONE next step."""
import os
import re

COMMANDS = [{'cmd': '/money', 'category': 'Sell', 'words': ['money card'],
             'help_en': '/money - private: visitors, checkouts, sales, sources, best product, one next step',
             'help_te': '/money - ee roju, 7, 30 rojulu: visitors, sales, best product, oka next step'}]
TEXT = re.compile(r'(?:/money|money card)(?:@\w+)?', re.I)


def handle(text, ctx):
    if not TEXT.fullmatch(' '.join(str(text or '').split())):
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    import money_card
    return {'text': money_card.text(ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir'))}
