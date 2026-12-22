"""Owner-only Instagram publishing switch; credentials only in GitHub Secrets."""
import os
import re
import gumroad_autolist as auto
COMMANDS=[{'cmd':'/instagram','words':['instagram'],'help_en':'Instagram switch on/off/status','help_te':'Instagram posting on/off/status'}]


def handle(text,ctx):
    match=re.fullmatch(r'/?instagram(?:@\w+)?(?:\s+(on|off|status))?',str(text).strip(),re.I)
    if not match:return None
    import notify
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id'))!=str(owner):return None
    action=(match[1] or 'status').lower();db=ctx.get('db_path')
    if action in ('on','off'):
        if not str(text).strip().startswith('/'):return {'text':'Owner command pampandi.\nNext: /instagram '+action}
        auto.put('instagram_enabled',action=='on',db)
    on=auto.get('instagram_enabled',False,db) is True
    return {'text':'Instagram posting '+('ON' if on else 'OFF')+'; Draft files ready ayyaka matrame.\nNext: /instagram '+('off' if on else 'on')}
