"""Owner-only Pinterest setup; no token entry or direct Telegram API calls."""
import os
import re
from tg_menu import owner_reply

COMMANDS=[{'cmd':'/pinterest','words':['pinterest'],'category':'Sell',
           'help_en':'Pinterest one-time setup guide','help_te':'Pinterest setup kosam /pinterest guide pampandi.'}]


def guide():
    return ('Pinterest Business account create/convert cheyandi → developers.pinterest.com → My apps → app create cheyandi.\n'
            'Public posting kosam approved production access + OAuth token kavali; Trial Pins creator ki maatrame kanipinchavachu.\n'
            'OAuth scopes: boards:read, boards:write, pins:read, pins:write. Read-only test token posting ki saripodu.\n'
            'GitHub repository → Settings → Secrets and variables → Actions → Secrets → New repository secret: PINTEREST_ACCESS_TOKEN.\n'
            'Actions → Variables → New repository variable: PINTEREST_BOARD_ID; mee own board ID ivvandi.\n'
            'Probe OK + /autolist on unte robot niche Boards create chesi 11 checked Pins nunchi rojuki max 5 attempts chestundi.\n'
            'Verified Site page unte aa link, lekapothe listed Gumroad link vadutundi. /autolist off tho posting aaguthundi.\n'
            'Next: /autolist status')


@owner_reply
def handle(text,ctx):
    if not re.fullmatch(r'/?pinterest(?:@\w+)?(?:\s+(?:guide|rss))?',str(text).strip(),re.I):return None
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    if str(text).strip().lower().endswith('rss'):   # P3-A-1: token lekunda RSS auto-publish clicks
        import pinterest_rss
        return {'text':pinterest_rss.owner_steps(ctx.get('db_path'))+'\nNext: Todo done pins rss'}
    return {'text':guide()}
