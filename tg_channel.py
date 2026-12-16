"""Owner-only on/off control for the public buyer channel."""
import os
import re
import gumroad_autolist as auto
import public_channel

COMMANDS=[{'cmd':'/channel','words':['channel'],'help_en':'Public buyer channel on/off/status/preview',
    'help_te':'Buyer Channel @name leda off pampandi.'}]


def handle(text,ctx):
    match=re.fullmatch(r'/?channel(?:@\w+)?(?:\s+(\S+))?',str(text).strip(),re.I)
    if not match:return None
    import notify
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    value=match[1] or 'status';db=ctx.get('db_path')
    if not str(text).strip().startswith('/') and value.lower()!='status':
        suggestion=value if value.lower()=='off' or public_channel.USERNAME.fullmatch(value) else '@name'
        return {'text':'Owner command pampithe chestanu.\nNext: /channel '+suggestion}
    if value.lower()=='off':
        auto.put('public_channel','',db)
        return {'text':'Buyer Channel OFF chesanu; kotha posts aagayi.\nNext: /channel status'}
    if value.lower()=='preview':
        import channel_queue   # P4-C-1: the next 3 queue posts exactly as they would go out
        return {'text':channel_queue.preview_text(db)}
    if value.lower()=='status':
        import channel_tips   # CUK-1: what is waiting for the channel
        return {'text':'Buyer Channel: '+(public_channel.link(db) or 'OFF')+'\nRojuki max 3 kotha listing/sample posts.\n'
                +channel_tips.status_line(db,ctx.get('now'))+'\n'+__import__('channel_queue').status_line(db)
                +'\nNext: /channel preview leda /channel off'}
    if not public_channel.USERNAME.fullmatch(value):
        return {'text':'Public Channel @name ivvandi; bot ni admin cheyandi.\nNext: /channel @name'}
    auto.put('public_channel',value.lower(),db)
    return {'text':'Buyer Channel ON ✅ '+public_channel.link(db)+'\nKotha listings + free samples maatrame, rojuki max 3.\nNext: /channel status'}
