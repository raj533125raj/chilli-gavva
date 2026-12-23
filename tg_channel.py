"""Owner-only on/off control for the public buyer channel."""
import os
import re
import gumroad_autolist as auto
import public_channel

COMMANDS=[{'cmd':'/channel','words':['channel'],'help_en':'Public buyer channel on/off/status/preview',
    'help_te':'Buyer Channel @name leda off pampandi.'}]

PRIORITY=47   # T5-A-1: a forwarded channel photo is a connect request before it is a picture for another command


WELCOME=re.compile(r'(?:/channel(?:@\w+)? welcome(?: (yes|no))?|todo (yes|no) welcome)',re.I)


def _welcome(text,ctx):
    """Q4-D-1: /channel welcome (show the draft), /channel welcome yes|no or Todo yes|no welcome (decide)."""
    import channel_welcome
    match=WELCOME.fullmatch(' '.join(str(text).strip().split()))
    answer=(match[1] or match[2] or '').lower()
    db=ctx.get('db_path')
    if not answer:return {'text':channel_welcome.owner_text(db)}
    if not channel_welcome.decide(answer=='yes',db,ctx.get('now')):
        return {'text':'Welcome post already channel lo undi; maarchanu.\nNext: /channel status'}
    if answer=='yes':
        return {'text':'Sari, welcome post OK ✅. Channel set + Autolist ON ayyaka okkasari post chesi pin chestanu.'
                +'\nNext: /channel status'}
    return {'text':'Sari, welcome post vaddu; pampanu.\nNext: /channel welcome'}


def _connect(name,ctx,posts_on):
    """Ask Telegram (never guess) whether the bot may post in this channel."""
    import channel_check
    import notify
    db=ctx.get('db_path')
    keep=posts_on or public_channel.username(db)==name
    text=channel_check.connect(name,notify._telegram_configured()[1],db,ctx.get('channel_call'),keep,ctx.get('now'))
    if posts_on and public_channel.username(db)==name:
        text=text.replace(' Posts ON.',' Posts ON. '+_turn_on(ctx),1)
    return text


PLAN=re.compile(r'/channel(?:@\w+)? (?:(skip) (\d{1,2})|(page)(?: (yes|no))?)',re.I)


def _plan(match,ctx):
    """T5-B: /channel skip N, /channel page [yes|no]."""
    import tempfile
    import channel_page
    import channel_plan
    db=ctx.get('db_path')
    if match[1]:
        text=channel_plan.skip(int(match[2]),db,ctx.get('now'))
        return {'text':('Sari, idi channel ki velladu: '+text.splitlines()[0][:120] if text else 'Aa number tho post ledu.')
                +'\nNext: /channel preview'}
    if match[4]:return {'text':channel_page.decide(match[4].lower()=='yes',db,ctx.get('now'),ctx.get('page_call'))}
    with tempfile.TemporaryDirectory() as folder:
        picture=channel_page.draw(folder)
        if picture and callable(ctx.get('send_photo')):ctx['send_photo'](str(picture),caption='Channel picture')
    return {'text':channel_page.owner_text()}


def _turn_on(ctx):
    """T5-B-1: posts ON = the next 7 posts as one album first; the first one goes out tomorrow."""
    import channel_plan
    return channel_plan.start(ctx.get('db_path'),ctx.get('products_dir'),ctx.get('now'),ctx.get('send_media_group'))


def _is_owner(ctx):
    import notify
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id'))==owner


def handle(text,ctx):
    import channel_check
    if channel_check.forwarded_name(ctx.get('message'))[1] and _is_owner(ctx):
        import notify
        note=channel_check.forwarded(ctx['message'],notify._telegram_configured()[1],ctx.get('db_path'),
                                     ctx.get('channel_call'),ctx.get('now'))
        if note:return {'text':note}
    welcome=WELCOME.fullmatch(' '.join(str(text).strip().split()))
    match=re.fullmatch(r'/?channel(?:@\w+)?(?:\s+(\S+))?',str(text).strip(),re.I)
    alone=channel_check.parse_name(text)   # T5-A-1: the @name or t.me link typed alone
    plan=PLAN.fullmatch(' '.join(str(text).strip().split()))
    if not match and not welcome and not alone and not plan:return None
    if not _is_owner(ctx):return None
    if welcome:return _welcome(text,ctx)
    if plan:return _plan(plan,ctx)
    if alone:return {'text':_connect(alone,ctx,False)}
    value=match[1] or 'status';db=ctx.get('db_path')
    if not str(text).strip().startswith('/') and value.lower()!='status':
        suggestion=value if value.lower()=='off' or public_channel.USERNAME.fullmatch(value) else '@name'
        return {'text':'Owner command pampithe chestanu.\nNext: /channel '+suggestion}
    if value.lower()=='on':
        name=auto.get('connected_public_channel','',db)
        if not isinstance(name,str) or not public_channel.USERNAME.fullmatch(name):
            return {'text':'Channel connect avvaledu.\nNext: /setup'}
        auto.put('public_channel',name,db)
        return {'text':'Buyer Channel ON ✅ '+public_channel.link(db)+'\n'+_turn_on(ctx)+'\nNext: /channel off (undo)'}
    if value.lower()=='off':
        auto.put('public_channel','',db)
        return {'text':'Buyer Channel OFF chesanu; kotha posts aagayi.\nNext: /channel status'}
    if value.lower()=='preview':
        import channel_queue   # P4-C-1: the next 3 queue posts exactly as they would go out
        import channel_plan
        return {'text':channel_plan.preview_text(db) if channel_plan.active(db) else channel_queue.preview_text(db)}
    if value.lower()=='status':
        import channel_page
        import channel_plan
        if channel_plan.active(db):
            return {'text':'Buyer Channel: '+(public_channel.link(db) or 'OFF')+'; '+channel_check.status_line(db)+'\n'
                    +channel_plan.status_line(db)+'\n'+__import__('channel_welcome').status_line(db)+'; '+channel_page.status_line(db)
                    +'\nNext: /channel preview leda /channel off'}
        import channel_tips   # CUK-1: what is waiting for the channel
        return {'text':'Buyer Channel: '+(public_channel.link(db) or 'OFF')+'; '+channel_check.status_line(db)+'\nRojuki max 3 kotha listing/sample posts.\n'
                +channel_tips.status_line(db,ctx.get('now'))+'\n'+__import__('channel_queue').status_line(db)
                +'; '+__import__('channel_welcome').status_line(db)
                +'\nNext: /channel preview leda /channel off'}
    if value.lower()=='check':
        name=channel_check.connected(db) or public_channel.username(db) or channel_check.wanted(db) or channel_check.KNOWN
        return {'text':_connect(name,ctx,False)}
    name=channel_check.parse_name(value)
    if not name:
        return {'text':'Public Channel @name ivvandi; bot ni admin cheyandi.\nNext: /channel @name'}
    return {'text':_connect(name,ctx,True)}
