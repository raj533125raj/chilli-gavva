"""Public buyer announcements from verified listing receipts only, never owner messages."""
import hashlib
import json
import os
from pathlib import Path
import re

import gumroad_autolist as auto
import sell_ready
import secret_guard
import tg_listed

USERNAME = re.compile(r'@[A-Za-z][A-Za-z0-9_]{4,31}\Z')


def username(db_path=None):
    name=auto.get('public_channel','',db_path)
    return name if isinstance(name,str) and USERNAME.fullmatch(name) else ''


def link(db_path=None):
    name=username(db_path)
    return 'https://t.me/'+name[1:] if name else ''


def caption(pack, url):
    url,reason=tg_listed.validate_url(url)
    title=' '.join(str(pack.name).split())[:120]
    if not url or not title or re.search(r'https?://|@|<|>',title):raise ValueError('Unsafe public title or link')
    benefit=('Try two real content pages and a full-version guide.' if pack.sample_parent else
             ' '.join(str(getattr(pack,'summary','Use the included digital files to organize your work.')).split())[:240])
    text=title+'\n'+benefit+'\nDownload the files and follow the included guide.\n'+__import__('utm').tag(url,'channel')
    if sell_ready.check_money_text(text) or secret_guard.scan_text(text):
        raise ValueError('Private data or money in channel copy')
    return text


def connect(db_path=None):
    conn=__import__('guardrails').connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS channel_posts (channel TEXT, product TEXT, aid INTEGER, '
                 'caption TEXT, cover TEXT, state TEXT, day TEXT, PRIMARY KEY(channel,product))')
    return conn


def enqueue(pack, url, product_id, db_path=None, products_dir=None):
    channel=username(db_path)
    if not channel:return False
    import selltest
    root=selltest.products_root(products_dir).resolve()
    cover=Path(pack.cover_path).resolve()
    if root not in cover.parents or Path(pack.cover_path).is_symlink() or not cover.is_file():
        raise ValueError('Public cover must belong to checked listing')
    text=caption(pack,url)
    key=hashlib.sha256(str(product_id).encode()).hexdigest()
    with connect(db_path) as conn:
        conn.execute('INSERT OR IGNORE INTO channel_posts VALUES(?,?,?,?,?,?,?)',
            (channel,key,pack.aid,text,str(cover.relative_to(root)),'pending',''))
    return True


def _noon(day):
    import datetime
    return datetime.datetime.fromisoformat(day+'T06:30:00+00:00')


def claim(channel, product, day, db_path=None, env=None, api=None):
    """Independent before-send product/day reservations survive a failed DB save."""
    import datetime
    if not USERNAME.fullmatch(channel) or not re.fullmatch('[a-f0-9]{64}',product) or datetime.date.fromisoformat(day).isoformat()!=day:
        raise ValueError('Invalid channel receipt')
    env=os.environ if env is None else env
    target=hashlib.sha256(channel.lower().encode()).hexdigest()[:20]
    base='tags/robot-channel/'+target+'/'
    room=__import__('switch_board').room('channel',3,db_path,_noon(day))      # Y6-D: one post on the first day of a new door
    try:
        if api is not None or env.get('GITHUB_ACTIONS')=='true' or env.get('GITHUB_TOKEN'):
            if api is None:api=__import__('autofix').GitHub(env)
            head=api.call('GET','/git/ref/heads/main')['object']['sha']
            rows=api.call('GET','/git/matching-refs/'+base+'day/'+day+'/')
            occupied={row['ref'].rsplit('/',1)[-1] for row in rows}
            if len(occupied)>=room:return 'cap'
            def reserve(key):
                ref='refs/'+base+key
                try:return api.call('POST','/git/refs',{'ref':ref,'sha':head}).get('ref')==ref
                except Exception:
                    # A confirmed reservation is spent, including an ambiguous write.
                    if api.call('GET','/git/ref/'+base+key).get('ref')==ref:return False
                    raise
        else:
            import guardrails
            root=Path(str(db_path or guardrails.DB_PATH)+'.channel-receipts')/target
            occupied={p.name for p in (root/'day'/day).glob('*')}
            if len(occupied)>=room:return 'cap'
            def reserve(key):
                path=root/key;path.parent.mkdir(parents=True,exist_ok=True)
                try:
                    with path.open('x') as stream:
                        stream.write('reserved\n');stream.flush();os.fsync(stream.fileno())
                except FileExistsError:return False
                fd=os.open(path.parent,os.O_RDONLY)
                try:os.fsync(fd)
                finally:os.close(fd)
                return True
        if not reserve('product/'+product):return 'duplicate'
        for slot in ('1','2','3'):
            if slot not in occupied and reserve('day/'+day+'/'+slot):return 'reserved'
        return 'cap'
    except Exception:
        return 'unavailable'


def run(db_path=None, products_dir=None, now=None, send_photo=None):
    import guardrails
    import notify
    import selltest
    channel=username(db_path)
    if not channel or not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):return []
    import cycle_safety
    if cycle_safety.paused(db_path):return []
    configured,token,_=notify._telegram_configured()
    if send_photo is None:
        if not token:return []
        import telegram_inbox
        send_photo=lambda target,path,text:telegram_inbox.send_photo(token,target,path,caption=text)
    day=auto.local_day(now)
    root=selltest.products_root(products_dir).resolve()
    sent=[]
    with connect(db_path) as conn:
        rows=conn.execute("SELECT product,aid,caption,cover FROM channel_posts WHERE channel=? AND state='pending' ORDER BY rowid",(channel,)).fetchall()
    import channel_plan
    for product,aid,text,cover in rows:
        if not channel_plan.product_allowed(db_path):break   # T5-B-1: at most every third channel post is a product
        if username(db_path)!=channel or not auto.enabled(db_path):break
        record=auto.records(db_path).get(aid,{})
        if record.get('state')!='listed':continue
        # Only the original verified public link can leave; no arbitrary queue text.
        lines=text.splitlines()
        if len(lines)!=4 or tg_listed.validate_url(lines[-1])[0]!=record.get('url'):continue
        if sell_ready.check_money_text(text) or secret_guard.scan_text(text):continue
        image=(root/cover).resolve()
        if root not in image.parents or (root/cover).is_symlink() or not image.is_file():continue
        import struct
        data=image.read_bytes()
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data)<24:continue
        width,height=struct.unpack('>II',data[16:24])
        if min(width,height)<100:continue
        try:
            from PIL import Image
            with Image.open(image) as photo:photo.verify()
        except (ImportError,OSError,ValueError):continue
        env={} if guardrails._TEST_DATABASE is not None else None
        reserved=claim(channel,product,day,db_path,env=env)
        if reserved=='cap':break
        if reserved=='unavailable':continue
        # Reserve in the DB too; uncertain Telegram delivery is never retried.
        with connect(db_path) as conn:
            conn.execute('UPDATE channel_posts SET state=?,day=? WHERE channel=? AND product=?',
                ('reserved' if reserved=='reserved' else 'duplicate',day,channel,product))
        if reserved!='reserved':continue
        channel_plan.log(True,db_path,now)
        try:ok=bool(send_photo(channel,str(image),text))
        except Exception:ok=False
        with connect(db_path) as conn:
            conn.execute('UPDATE channel_posts SET state=? WHERE channel=? AND product=?',
                ('sent' if ok else 'uncertain',channel,product))
        if ok:
            sent.append(aid)
            import message_diet
            message_diet.enqueue(f'Buyer Channel lo Pack #{aid} post pettanu.\nNext: /channel status',db_path,now,group='post')
    return sent


def html_link(db_path=None):
    url=link(db_path)
    return ('<p><a href="'+url+'" rel="noopener">Free samples and new packs on Telegram</a></p>') if url else ''


def pin_description(text, db_path=None):
    url=link(db_path)
    suffix=' Free samples and new packs: '+url if url else ''
    return str(text)[:800-len(suffix)]+suffix
