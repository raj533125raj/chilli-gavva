"""Owner-only controls for guarded official Gumroad listing."""
import os
import re
import gumroad_autolist as auto
from tg_menu import owner_reply

COMMANDS=[
    {'cmd':'/autolist','words':['autolist'],'category':'Sell',
     'help_en':'Automatic listing on, off, or status','help_te':'Robot Gumroad listing on/off/status chudandi.'},
    {'cmd':'/unlist','words':['unlist'],'category':'Sell',
     'help_en':'Disable one robot listing','help_te':'Robot listing ni Gumroad lo disable cheyandi.'},
    {'cmd':'/relist','words':['relist'],'category':'Sell',
     'help_en':'Restore one checked robot listing','help_te':'Checked Pack ni Gumroad lo malli pettandi.'},
]


def status(db,products,now):
    """What the listing robot did and what waits, from its own records. Which pack comes next is decided by the full check in the robot run."""
    import phone_reasons
    import product_counts
    import ready_queue
    import sell_ready
    from pathlib import Path
    on,proof=auto.get('enabled',False,db),auto.get('probe',{},db) or {}
    if not on:
        nxt='/autolist on' if proof.get('ok') else 'Gumroad setup tarvata probe run cheyandi.'
    else:nxt='/listed'
    known=set(auto.records(db))|set(__import__('tg_listed').listed_ids(db))
    built=product_counts.snapshot(db,products,now=now,include=()) if products else None
    names=[row for row in sell_ready.find_all_ready_packs(products) if row[0] is not None and row[0] not in known] if built is not None else []
    why=ready_queue.why_not_listed(db,now)
    lines=['Robot listing: '+('ON ✅ Rojuki 2 varaku shop lo pedutundi.' if on else 'OFF. Kotha packs shop lo pettadu.'),
           f"Ee roju pettindi: {auto.listed_today(db,now)}. Shop lo motham: {sum(r['state']=='listed' for r in auto.records(db).values())}."+(' '+phone_reasons.say(why) if why and on else ''),
           f"Line lo {len(names)} packs unnayi"+(f"; modata chusedi #{names[0][0]} {names[0][1][:50]}." if names else '.')]
    if proof.get('ok') is not True and not (why and on):lines.append('Shop: '+phone_reasons.say(proof.get('reason') or 'not started'))
    return '\n'.join(lines+['Next: '+nxt])


@owner_reply
def handle(text,ctx):
    phrase=re.fullmatch(r'pack\s+(\d+)\s+list\s+chey',str(text).strip(),re.I)
    command=re.fullmatch(r'/?(autolist|unlist|relist)(?:@\w+)?(?:\s+(\S+))?',str(text).strip(),re.I)
    if not phrase and not command:return None
    import notify
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    db,products,now=ctx.get('db_path'),ctx.get('products_dir'),ctx.get('now')
    if phrase:
        if not auto.enabled(db):return {'text':'Autolist OFF; probe OK ayyaka on cheyandi.\nNext: /autolist on'}
        if not auto.configured_token():return {'text':auto.queue_request('list',int(phrase[1]),db)}
        listed=auto.run(db,products,now,send=ctx.get('send_text'),only_id=int(phrase[1]))
        return {'text':('Pack listing chesanu.' if listed else 'Ee Pack listing cheyaledu; gate leda daily slots check cheyandi.')+'\nNext: /autolist status'}
    cmd,value=command[1].lower(),(command[2] or '').lower()
    if not str(text).strip().startswith('/') and value and not (cmd=='autolist' and value=='status'):
        return {'text':'Owner command pampithe chestanu.\nNext: /'+cmd+' '+value}
    if cmd=='autolist':
        if value=='off':
            auto.put('owner_off',True,db)
            auto.put('enabled',False,db)
            return {'text':'Autolist OFF chesanu; kotha listings aagayi.\nNext: /autolist status'}
        if value=='on':
            if not auto.get('probe',{},db).get('ok'):
                return {'text':'Probe OK inka ledu; Autolist OFF lo untundi.\nNext: Gumroad setup tarvata probe run cheyandi.'}
            if auto.unclear(db):
                return {'text':'Pack result confirm kaaledu; Store draft chudandi, /unlist N tarvata probe run cheyandi.\nNext: /autolist status'}
            auto.put('owner_off',False,db)
            auto.put('enabled',True,db)
            return {'text':'Autolist ON ✅ Probe + SELLABLE + buyer guards tho rojuki max 2 listings.\nNext: /autolist status'}
        if value not in ('','status'):return {'text':'on/off/status lo okati ivvandi.\nNext: /autolist status'}
        return {'text':status(db,products,now)}
    if not value.isdigit() or int(value)<=0:return {'text':'Pack number ivvandi.\nNext: /'+cmd+' N'}
    if not auto.configured_token():return {'text':auto.queue_request(cmd,int(value),db)}
    return {'text':auto.change_listing(int(value),cmd=='relist',db,products,now,send=ctx.get('send_text'))}
