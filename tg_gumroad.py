"""One owner setup guide; credentials go only into GitHub Secrets."""
import os
import re
from tg_menu import owner_reply

COMMANDS=[{'cmd':'/gumroad','words':['gumroad'],'category':'Sell',
           'help_en':'One-time Gumroad setup guide','help_te':'Gumroad setup kosam /gumroad guide pampandi.'}]


def guide():
    return ('Gumroad → Settings → Advanced → Applications → Create application.\n'
            'App name Chilli Gavva, mee icon, Redirect URI http://127.0.0.1 ivvandi → Create application.\n'
            'Application page → Generate access token; product editing + sales access kavali.\n'
            'GitHub repository → Settings → Secrets and variables → Actions → New repository secret.\n'
            'Name GUMROAD_ACCESS_TOKEN; value akkade paste chesi Add secret nokkandi.\n'
            'Next normal run probe chestundi; success ayyaka owner OFF lekapothe Autolist ON avutundi.\n'
            'Next: /autolist status')


@owner_reply
def handle(text,ctx):
    if not re.fullmatch(r'/?gumroad(?:@\w+)?(?:\s+guide)?',str(text).strip(),re.I):return None
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    return {'text':guide()}
