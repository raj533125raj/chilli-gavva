"""Guarded owner-authorized Gumroad automation; durable state lives in the private DB."""
import argparse
from contextlib import contextmanager
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import time
import hashlib
import zipfile

import guardrails
from gumroad_api import APIError, Client, plain
import listing_builder
import selltest

ROOT = Path(__file__).resolve().parent
MAX_HELD = 25          # R1-A-2: held packs skipped in one run; the next run starts with packs not tried yet
MAX_SKIP_SECONDS = 120 # ... and never the whole workflow step


def configured_token():
    value = os.environ.get('GUMROAD_ACCESS_TOKEN', '').strip()
    if value:
        return value
    try:
        config = json.loads((ROOT/'config.json').read_text())
        if not isinstance(config,dict):return ''
        return str(config.get('GUMROAD_ACCESS_TOKEN') or config.get('gumroad_access_token') or '').strip()
    except (OSError, ValueError, TypeError):
        return ''


@contextmanager
def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_attempts (aid INTEGER PRIMARY KEY, tries INTEGER NOT NULL, '
                 'day TEXT NOT NULL, state TEXT NOT NULL, product_id TEXT, url TEXT, kind TEXT, title TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_daily (day TEXT NOT NULL, aid INTEGER NOT NULL, '
                 'PRIMARY KEY(day,aid))')
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_success (day TEXT NOT NULL, aid INTEGER NOT NULL, PRIMARY KEY(day,aid))')
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_notices (event_key TEXT PRIMARY KEY, text TEXT NOT NULL, sent INTEGER DEFAULT 0)')
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def get(key, default=None, db_path=None):
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return default
    conn = sqlite3.connect(str(path))
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_settings'").fetchone():return default
        row = conn.execute('SELECT value FROM gumroad_settings WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default
    except (ValueError,sqlite3.Error):
        return default
    finally:
        conn.close()


CARE_SECONDS, _care_until = 120, [None]


@contextmanager
def care(seconds=CARE_SECONDS):
    """Y6: the workflow cuts the whole money step after 300 seconds. When every second answer of the shop took 20 seconds, each run was cut while it still
    read old pages: no new listing and no word about a sale for weeks. Old pages get this part of the time; nothing that is being written is stopped."""
    before, _care_until[0] = _care_until[0], time.monotonic() + seconds
    try:
        yield
    finally:
        _care_until[0] = before


def care_over():
    return _care_until[0] is not None and time.monotonic() > _care_until[0]


def read_page(client, pid):
    """One product page for a look at the whole shop. The real client gives a page this program read in the last ten minutes again
    (Client.page, Y6-I-1: four looks read every page, 1,800 questions a run with 600 products). Never used to confirm a write."""
    if care_over():
        raise APIError('Shop slow ga undi; paata pages next run lo chustanu')
    page = getattr(type(client), 'page', None)
    return page(client, pid) if page else client.get_product(pid)


def one(sql, args=(), db_path=None):
    """Y6-H-1: one row, only read. Without the seven 'make this table if it is missing' lines of connect(): with 150 products a robot run
    opened the database 7,000 times. None when there is no row, no table or no file."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return None
    conn = sqlite3.connect(str(path))
    try:
        return conn.execute(sql, args).fetchone()
    except sqlite3.OperationalError as exc:
        if 'no such' in str(exc):return None
        raise
    finally:
        conn.close()


def put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO gumroad_settings VALUES(?,?)', (key, json.dumps(value)))


def report(text, send=None):
    text = plain(text)
    if send is None:
        import notify
        send = notify.send
    send(text)
    return text


def notice(conn,key,text):
    conn.execute('INSERT OR IGNORE INTO gumroad_notices(event_key,text) VALUES(?,?)',(key,text))


def listing_notice(aid, name, url):
    return f'Gumroad lo pettanu ✅ {name}\n{url}\nUndo: /unlist {aid}\nNext: /autolist status'


def flush_notices(db_path=None,send=None):
    import message_diet
    if send is None:
        import notify
        send=notify.send
    with connect(db_path) as conn:
        pending=conn.execute('SELECT event_key,text FROM gumroad_notices WHERE sent=0 ORDER BY rowid').fetchall()
    delivered=0
    for key,text in pending:
        try:
            # S1-L-1: False also means "queued for the card" or "Telegram gave no answer"; both are told once, never daily.
            if send(text) is False and not message_diet.accepted(text,db_path):continue
        except Exception as exc:
            print(f'Listing message not sent, next run tries again: {type(exc).__name__}')
            continue
        with connect(db_path) as conn:conn.execute('UPDATE gumroad_notices SET sent=1 WHERE event_key=?',(key,))
        delivered+=1
    return delivered


def choices(db_path=None, products_dir=None, now=None, selection=None):
    products = selltest.products_root(products_dir)
    ready = []
    if selection is None:
        candidates=selltest.candidates(db_path,products,now)
    else:
        # Select cheap file metadata before rendering or checking buyer packs.
        # Every chosen pack still goes through the unmodified full gates below.
        import sell_ready
        import store_kits
        why=selection.get('why')
        if why is None:why={}
        sources=[]
        for aid,title,path in sell_ready.find_all_ready_packs(products):
            if aid in selection.get('exclude',()) or selection.get('include') is not None and aid not in selection['include']:
                continue
            if not (path/listing_builder.PROFILE).is_file():
                why[aid]='files';continue
            try:
                kind=store_kits.gumroad_product_type(path,store_kits.parse_listing_file(path/'listing.txt'))
                if kind in selection.get('exclude_kinds',()):continue
                sources.append((aid,path,kind))
            except (OSError,ValueError):
                why[aid]='files';continue
        def checked():
            used=set();counts=selection.get('counts',{});last=selection.get('last',{})
            while sources:
                sources.sort(key=lambda row: ((row[1]/'product.zip').stat().st_size,row[0]) if selection.get('smallest')
                             else (last.get(str(row[0]),''),counts.get(row[2],0),row[2] in used,row[0]))
                aid,path,kind=sources.pop(0)
                found=selltest.candidates(db_path,products,now,include={aid})
                if not found:why[aid]='quality'
                for pack in found:
                    yield pack
                    if any(row.kind==kind for row in ready):used.add(kind)
                    if selection.get('limit') and len(ready)>=selection['limit']:return
        candidates=checked()
    for pack in candidates:
        try:
            import buyer_ready
            if get('buyer_ready_on', False, db_path) is True and not buyer_ready.allowed(products/'upload'/pack['folder'], now=now):
                if selection is not None:why[pack['id']]='buyer'
                continue
            ready.append(listing_builder.build(products/'upload'/pack['folder'], db_path, products))
            _text_hold(pack['id'],'',db_path)
        except (OSError, ValueError, KeyError, RuntimeError, sqlite3.Error, zipfile.BadZipFile) as exc:
            if selection is not None:
                why[pack['id']]='text'
                if isinstance(exc,ValueError):_text_hold(pack['id'],str(exc)[:120],db_path)
            continue
    return ready


def _text_hold(aid,reason,db_path=None):
    """Y6: a pack whose listing text is refused is not stock: listing_days.ways and /ready show it with its reason until the text is good."""
    key=f'text_hold_{aid}'
    old=get(key,None,db_path)
    if (old or {}).get('reasons')!=([reason] if reason else None):
        put(key,{'reasons':[reason]} if reason else None,db_path)


def _ensure_profiles(products_dir=None, db_path=None):
    # Lead fix push127: nothing wrote the private price profile, so no pack could ever be listed.
    try:
        import listing_profile
        return listing_profile.ensure(products_dir, db_path)
    except (OSError, ValueError):
        return []


def probe(db_path=None, products_dir=None, now=None, client=None, send=None):
    client = client or Client(configured_token())
    # A new probe never arms automatic publishing. Owner must explicitly turn it on.
    put('enabled', False, db_path)
    _ensure_profiles(products_dir, db_path)
    product_id = None
    ok = False
    keys = []
    try:
        client.check_token()
        pending = get('probe_cleanup', None, db_path)
        if pending:
            client.delete(pending)
            put('probe_cleanup', None, db_path)
        packs = choices(db_path, products_dir, now, {'limit':1,'smallest':True})
        if not packs:
            raise APIError('SELLABLE Pack leda private listing profile ledu; /ready chudandi')
        pack = min(packs, key=lambda p: (p.zip_path.stat().st_size, p.aid))
        file_url = client.upload_file(pack.zip_path)
        args = pack.create_args(file_url)
        if args.get('permalink'):   # R1-A-1: 'pack-N' of a pack that is already live is taken; the test Draft needs its own link
            args['permalink'] = f"probe-{pack.aid}-{int((now or dt.datetime.now(dt.timezone.utc)).timestamp())}"
        product = client.create_product(**args)
        keys = sorted(product)
        product_id = product.get('id')
        if not isinstance(product_id, str) or not product_id:
            raise APIError('Product id ledu; Store drafts owner chudandi')
        put('probe_cleanup', product_id, db_path)
        readback = client.get_product(product_id)
        if readback.get('published') not in (False, 'false'):
            client.disable(product_id)
            raise APIError('Probe draft published=false confirm kaaledu')
        client.delete(product_id)
        product_id = None
        put('probe_cleanup', None, db_path)
        ok, reason = True, 'Gumroad probe OK — /autolist on pampandi'
    except APIError as exc:
        reason = exc.reason
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, sqlite3.Error):
        reason = 'Probe Pack check fail ayindi; /ready chudandi'
    finally:
        if product_id:
            try:
                client.delete(product_id)
                put('probe_cleanup', None, db_path)
            except APIError:
                reason = 'Test Draft delete kaaledu; Store drafts chudandi'
                ok = False
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    put('probe', {'ok': ok, 'reason': reason, 'at': stamp, 'product_keys': keys}, db_path)
    report(reason + '\nNext: ' + ('/autolist on' if ok else 'Gumroad setup sari chesi probe malli run cheyandi.'), send)
    return ok


def enabled(db_path=None):
    return (get('owner_off', False, db_path) is not True and get('enabled', False, db_path) is True
            and get('probe', {}, db_path).get('ok') is True)


def local_day(now=None):
    import post_planner
    return post_planner.owner_today(now).isoformat()


def records(db_path=None):
    with connect(db_path) as conn:
        return {row[0]: dict(zip(('aid','tries','day','state','product_id','url','kind','title'), row))
                for row in conn.execute('SELECT aid,tries,day,state,product_id,url,kind,title FROM gumroad_attempts')}


def listed_today(db_path=None, now=None):
    day = local_day(now)
    with connect(db_path) as conn:
        return conn.execute('SELECT COUNT(*) FROM gumroad_success WHERE day=?',(day,)).fetchone()[0]


def available(db_path=None, products_dir=None, now=None, skip=(), only=None, why=None):
    """skip: packs held in this run (R1-A-2: the next good pack is asked for). only: one pack the owner named."""
    import tg_listed
    listed = set(tg_listed.listed_ids(db_path))
    rows = records(db_path)
    # Prefer niches with fewer historical robot listings, then rotate within this run.
    counts = {}
    for row in rows.values():
        if row['state'] in ('listed','disabled'):
            counts[row['kind']] = counts.get(row['kind'], 0) + 1
    excluded=listed | {aid for aid,row in rows.items() if not (row['state']=='failed' and row['tries']<2 and row['day']<local_day(now))} | set(skip)
    selection={'exclude':excluded,'limit':2,'counts':counts,'last':get('held_at',{},db_path) or {},'why':why}
    if only is not None:selection['include']={only}
    packs = [p for p in choices(db_path,products_dir,now,selection) if p.aid not in listed and p.aid not in skip and
             (p.aid not in rows or rows[p.aid]['state'] == 'failed' and rows[p.aid]['tries'] < 2 and rows[p.aid]['day'] < local_day(now))]
    import gumroad_samples
    # A continuous paid backlog must not starve samples. Leave the first day
    # available for paid niche variety, then prioritize their sample next day.
    samples=gumroad_samples.choices(db_path,products_dir,now,older_than_today=bool(packs))
    # COB-1: buyer bundles of 3+ listed packs share the same slots (2/day) and the same gates below.
    import gumroad_bundles
    # U6-C-1: single packs wait almost every day, so a bundle never got a slot. In the New-year weeks a Start kit may go first.
    import start_kits
    season=start_kits.year(now) is not None
    bundles=gumroad_bundles.choices(db_path,products_dir,now) if not packs or season else []
    if packs:bundles=[b for b in bundles if b.name.startswith('Start ')][:1]
    return sorted([p for p in samples+packs+bundles if p.aid not in skip], key=lambda p: (not bool(p.sample_parent),counts.get(p.kind,0),p.aid))


def final_buyer_check(pack, url, db_path=None, products_dir=None, now=None):
    import title_safety
    import buyer_ready
    if get('buyer_ready_on', False, db_path) is True and not buyer_ready.allowed(pack.pack, now=now, kind=pack.kind, sample=bool(pack.sample_parent)):
        raise APIError('Buyer-ready 6/6 kaadu; /ready lo missing check chudandi')
    if pack.bundle_members:
        __import__("gumroad_bundles").check(pack,db_path,products_dir)
        return
    if pack.sample_parent:
        import gumroad_samples
        parent=__import__("tg_listed").get_listed(pack.sample_parent,db_path)
        if not parent:raise APIError("Listed paid parent missing")
        gumroad_samples.check(pack.pack,parent["url"])
        return
    # KLC: title/claim safety before listing. One automatic rewrite attempt.
    title = getattr(pack, "name", "") or ""
    safe_title, issues = title_safety.sanitize_title(title)
    if issues:
        if safe_title and safe_title != title:
            try:
                pack.name = safe_title
            except Exception:
                pass
            title = safe_title
            issues = title_safety.title_issues(title)
        if issues:
            raise APIError('Title safety blocked: ' + '; '.join(issues[:3]))
    import free_sample
    import buyer_check
    products = selltest.products_root(products_dir)
    free_sample.build(pack.aid,products,db_path,member_spec={'id':pack.aid,'folder':pack.pack.name,
                      'title':pack.name,'format':pack.kind},paid_url=url)
    result = buyer_check.prepare(pack.pack,pack.kind,pack.aid,db_path,products,paid_url=url)
    if result['after']['score'] != 100 or not all(result['after']['checks'].values()):
        raise APIError('Buyer check full pass kaaledu; /buyercheck chudandi')


PICTURE_WAIT = 8   # seconds: Gumroad needs a moment until a new picture can be read back


def _pictures_first(client, product_id, pack, db_path=None, products_dir=None):
    """T3: cover, square picture and previews are on the Draft before it goes live.

    Lead push139: a pack has only two tries, on two days. A picture problem (slow store, another field name, a token
    without that right) may cost ONE of them, never the listing itself, and never switches Autolist OFF: with one picture
    there, or on the second try, the product goes live and shop_pictures.run repairs the rest later."""
    pictures = _plug('shop_pictures')
    if not pictures:
        return
    reason = ''
    for wait in (0, PICTURE_WAIT):
        if wait and guardrails._TEST_DATABASE is None:time.sleep(wait)
        try:
            pictures.before_publish(client,product_id,pack,db_path,products_dir)
            return
        except APIError as exc:
            reason = exc.reason
    with connect(db_path) as conn:
        row = conn.execute('SELECT tries FROM gumroad_attempts WHERE aid=?',(pack.aid,)).fetchone()
    there = pictures.covers_of(client.get_product(product_id))
    if not there and (row[0] if row else 1) < 2:
        raise APIError(reason)
    print(f'Pictures of Pack #{pack.aid} are not complete ({reason}); it goes live, the daily picture round repairs it')


def _last_word(pack, db_path=None):
    """S1-L-1: the owner may switch OFF, pause or hold / reject this pack while its files upload: then no publish."""
    import product_builder
    if not enabled(db_path) or not guardrails.automation_allowed(db_path):
        raise APIError('Autolist OFF leda robot pause ayyindi')
    saved = guardrails.get_approval(pack.aid,db_path)
    if product_builder.is_held(pack.aid,db_path) or saved and saved['status'] == 'rejected':
        raise APIError('Pack hold lo undi; list cheyaledu')


def truth_hold(pack, live, db_path=None, now=None):
    """CTH-1: hold a new listing / free sample whose text fails the truth gate. Returns the reasons."""
    import listing_truth
    reasons = listing_truth.gate(pack.name, pack.description, pack.pack if (pack.pack/'product.zip').is_file()
                                 else pack.zip_path, live, sample=bool(pack.sample_parent))
    if not reasons and not pack.sample_parent and not pack.bundle_members:
        # A thin old pack is not listed; the next build step makes it again at today's depth (live_rebuild.refresh_shelf).
        reasons = __import__('stage_gate').deep_pack(pack.pack, pack.kind)[1]
    key = f'truth_hold_{pack.aid}'
    if reasons:
        put(key, {'day': local_day(now), 'title': pack.name, 'reasons': reasons[:6]}, db_path)
        _gate(pack.aid, False, 'listing truth: ' + reasons[0], db_path)
    elif get(key, None, db_path):
        put(key, None, db_path)
    return reasons


def _gate(aid, ok, reason, db_path):
    """CUE-1: the list stage's checker result (final buyer check + store read-back) for /health pass rates."""
    try:
        __import__('stage_gate').record(aid,'list',ok,reason,db_path)
    except sqlite3.Error:
        pass


def _remember_run(day, stop, blocks, now=None, db_path=None):
    """R1-A-4: codes and pack numbers only (no titles, no private text): why nothing was listed today."""
    old = get('autolist_run',{},db_path) or {}
    kept = old.get('blocks',{}) if old.get('day')==day else {}
    kept.update({str(aid):code for aid,code in blocks.items()})
    put('autolist_run',{'day':day,'stop':stop,'blocks':kept},db_path)
    if blocks:   # these go to the back of the line, so a long row of held packs never hides a new good one
        stamp=(now or dt.datetime.now(dt.timezone.utc)).isoformat()
        last=get('held_at',{},db_path) or {}
        last.update({str(aid):stamp for aid in blocks})
        put('held_at',last,db_path)


def _unclear(conn):
    """Attempts whose store result is unknown and still being checked. A row handed to the owner stops only its own pack."""
    owner={r[0] for r in conn.execute("SELECT key FROM gumroad_settings WHERE key LIKE 'unclear_%' AND value LIKE '%\"owner\": true%'")}
    return [r[0] for r in conn.execute("SELECT aid FROM gumroad_attempts WHERE state IN ('working','uncertain') ORDER BY aid")
            if f'unclear_{r[0]}' not in owner]


def unclear(db_path=None):
    with connect(db_path) as conn:
        return _unclear(conn)


def owner_unclear(db_path=None):
    """[(aid, first seen)] the official API could not settle: ONE /todo row each."""
    out=[]
    for aid,row in sorted(records(db_path).items()):
        note=get(f'unclear_{aid}',{},db_path) or {}
        if row['state'] in ('working','uncertain') and note.get('owner') is True:out.append((aid,note.get('first','')))
    return out


def owner_settled(aid, db_path=None):
    """The owner cleaned the store page by hand: never retried, so never a second product."""
    with connect(db_path) as conn:
        conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=? AND state IN ('working','uncertain')",(aid,))
        conn.execute('DELETE FROM gumroad_settings WHERE key=?',(f'unclear_{aid}',))


def settle_unclear(db_path=None, products_dir=None, now=None, client=None):
    """R1-A-3: re-check exactly the unclear product with the official API (reads only; never create, enable or delete).

    live on the store -> listed; Draft there -> normal retry of the SAME Draft; not there in two full checks 6 hours
    apart -> a normal retry; two matches or another title -> the owner decides. Returns the settled pack numbers."""
    import tg_listed
    now=now or dt.datetime.now(dt.timezone.utc)
    rows=[r for r in records(db_path).values() if r['state'] in ('working','uncertain')]
    if not rows:return []
    client=client or Client(configured_token())
    try:
        catalog=client.list_products()
    except APIError:
        return []
    if not isinstance(catalog,list) or any(not isinstance(p,dict) for p in catalog):return []
    settled=[]
    for row in rows:
        aid,pid,key=row['aid'],row['product_id'],f"unclear_{row['aid']}"
        note=get(key,{},db_path) or {}
        note.setdefault('first',now.isoformat())
        def hours(name):
            return (now-dt.datetime.fromisoformat(note[name])).total_seconds()/3600 if note.get(name) else 0
        if row['state']=='working' and hours('first')<1:   # another run may still be working on it
            put(key,note,db_path);continue
        def link(p):
            return str(p.get('short_url') or p.get('url') or '')
        found=[p for p in catalog if not p.get('deleted') and (str(p.get('id'))==str(pid) if pid else
               p.get('custom_permalink')==f'pack-{aid}' or link(p).split('?')[0].rstrip('/').endswith(f'/l/pack-{aid}'))]
        state,product='',None
        if len(found)==1 and (pid or found[0].get('name')==row['title']):
            try:
                product=client.get_product(str(found[0].get('id')))
            except APIError:
                put(key,note,db_path);continue
            published=product.get('published')
            url,_reason=tg_listed.validate_url(link(product))
            if published in (True,'true') and url:state='listed'
            elif published in (False,'false'):state='disabled' if row['url'] else 'failed'
        elif not found:
            if hours('absent')<6:
                note.setdefault('absent',now.isoformat());put(key,note,db_path);continue
            state='disabled' if row['url'] else 'failed'
        if found:note.pop('absent',None)
        if state=='listed' and not _record_live(row,url,db_path,products_dir,now):state=''
        if not state:
            note['owner']=True;put(key,note,db_path);continue
        with connect(db_path) as conn:
            conn.execute('UPDATE gumroad_attempts SET state=?,product_id=?,url=COALESCE(?,url) WHERE aid=? AND state=?',
                         (state,str(product['id']) if product else None,url if state=='listed' else None,aid,row['state']))
            if state=='listed':
                conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)',(row['day'],aid))
                notice(conn,f"listed:{aid}:{row['day']}",listing_notice(aid,row['title'],url))
            conn.execute('DELETE FROM gumroad_settings WHERE key=?',(key,))
        settled.append(aid)
    if not unclear(db_path) and (get('probe',{},db_path) or {}).get('ok') is not True:
        # The switch went OFF because of this unclear result: allow today's normal probe instead of another day's wait.
        put('probe',None,db_path);put('automatic_probe_at',None,db_path)
    return settled


def _record_live(row, url, db_path, products_dir, now):
    """Save the receipt of a product that is already live (its checks passed before the publish call)."""
    import tg_listed
    import gumroad_samples
    import gumroad_bundles
    from types import SimpleNamespace
    aid=row['aid']
    sample=next((s for s in gumroad_samples.rows(db_path) if s['aid']==aid),None)
    if sample:
        return gumroad_samples.save_link(SimpleNamespace(aid=aid,name=row['title'],sample_parent=sample['parent']),url,db_path)['ok']
    if any(b['aid']==aid for b in gumroad_bundles.rows(db_path)):
        return gumroad_bundles.save_link(SimpleNamespace(aid=aid),url,db_path)['ok']
    if not tg_listed.set_listed(aid,url,db_path,now)['ok']:return False
    try:
        selltest.start_listed(aid,db_path,products_dir,now)
    except (OSError,ValueError,sqlite3.Error):
        pass
    return True


DAILY_PLUGS = ('file_upgrade', 'shop_pictures', 'shop_page')   # jobs T1 / T3: each has its own switch and daily limit
DAILY_FIRST = ('file_upgrade',)   # Y6-G-1: the new file comes before name and text, so the page tells about the new file on the same day


def _plug(name):
    """A plug-in module of jobs T1 / T3, or None while its file does not exist yet."""
    import importlib
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
        return None


def run(db_path=None, products_dir=None, now=None, client=None, send=None, only_id=None):
    import tg_listed
    flush_notices(db_path,send)
    if only_id is None:put('autolist_started',local_day(now),db_path)   # a run cut by the step time limit leaves this mark
    import listing_discovery
    listing_discovery.weekly_check(db_path,now,client)
    if not enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    if client is None and not configured_token():
        reason='token ledu: GitHub secret GUMROAD_ACCESS_TOKEN pettandi'
        put('enabled',False,db_path);put('probe',{'ok':False,'reason':reason},db_path)
        report(reason+'\nNext: Gumroad setup tarvata probe run cheyandi.',send)
        return []
    client = client or Client(configured_token())
    _ensure_profiles(products_dir, db_path)
    if only_id is None:
        def daily(names):
            for name in names:
                if care_over():
                    print(f'Plug-in {name}: skipped (no time left)');continue
                try:
                    plug = _plug(name)
                    if plug:plug.run(db_path,products_dir,now,client)
                except (APIError,OSError,ValueError,KeyError,TypeError,ImportError,sqlite3.Error) as exc:
                    print(f'Plug-in {name}: skipped ({type(exc).__name__})')   # never stops today's listings
        with care():
            daily(DAILY_FIRST)
            import gumroad_retitle
            import listing_repairs
            for part in (gumroad_retitle,listing_repairs):
                try:
                    part.run(db_path,products_dir,now,client)
                except zipfile.BadZipFile:   # Y5: one damaged pack file stopped the whole shop step, every run
                    print(f'{part.__name__}: skipped, a pack file is damaged')
            try:   # CTG-1: read-only, once a day: API live list vs the public profile page
                __import__('public_store').run(db_path,client,now)
                __import__('hidden_repair').run(db_path, products_dir, now, client, send)
            except (APIError,OSError,ValueError,sqlite3.Error):
                pass
            import selltest_auto
            try:
                selltest_auto.run(db_path,products_dir,now,client)   # CUD-1: day 7 / day 14 Keep, Change, Drop
            except (APIError,OSError,ValueError,sqlite3.Error):
                pass
            try:   # CVD-1: owner-approved covers / previews only (max 3 a day, same product link)
                __import__('design_review').apply_approved(db_path,client,now)
            except (APIError,OSError,ValueError,sqlite3.Error):
                pass
            daily(n for n in DAILY_PLUGS if n not in DAILY_FIRST)
    day = local_day(now)
    results, niches, blocks, skipped, queue, live = [], set(), {}, 0, [], None
    stop, began = '', time.monotonic()
    while enabled(db_path):
        with connect(db_path) as conn:
            if conn.execute("SELECT COUNT(*) FROM gumroad_daily WHERE day=?",(day,)).fetchone()[0]>=2:
                stop='slots';break
        queue = [p for p in queue if p.aid not in blocks]
        if not queue:   # R1-A-2: every ask leaves out the packs held in this run, so it always moves forward
            if skipped>=MAX_HELD or time.monotonic()-began>MAX_SKIP_SECONDS:
                stop='bounded';break
            dropped = {}
            queue = [p for p in available(db_path,products_dir,now,skip=set(blocks),only=only_id,why=dropped) if p.aid not in blocks]
            blocks.update({aid:code for aid,code in dropped.items() if aid is not None})
            queue.sort(key=lambda p: (p.kind in niches,))
            if only_id is not None:
                queue = [p for p in queue if p.aid == only_id]
        if not queue:
            stop='empty';break
        pack = queue[0]
        import gumroad_retitle
        try:   # CTH-1: TB + TC + TD before every new listing and free sample; fail = held, reason in /why N
            if live is None:live = gumroad_retitle.live_products(client)
            held = truth_hold(pack,live,db_path,now)
        except APIError:
            stop='api';break
        if 'same title as another listing' in (held or ()) and __import__('safety_adopt').again(pack,live,db_path,products_dir,now):
            blocks[pack.aid]='tried';continue   # Y5-J-1: a run that could not save forgot its own product; known again, not listed twice
        if held:
            skipped += 1
            blocks[pack.aid] = 'title' if held[0]=='same title as another listing' else 'truth'
            continue
        try:
            gumroad_retitle.require_unique(pack.name,client,db_path,exclude_aid=pack.aid,live=live)
        except APIError as exc:
            if 'specific title' not in exc.reason:
                stop='api';break
            skipped += 1
            blocks[pack.aid] = 'title'
            put(f'retitle_needed_{pack.aid}',True,db_path)
            continue
        put(f'retitle_needed_{pack.aid}',False,db_path)
        with connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            # Persist a reservation before network calls; a crash can never reuse it.
            if conn.execute('SELECT COUNT(*) FROM gumroad_daily WHERE day=?',(day,)).fetchone()[0] >= 2:
                stop='slots';break
            prior = conn.execute('SELECT tries,day,state,product_id FROM gumroad_attempts WHERE aid=?',(pack.aid,)).fetchone()
            if prior and (prior[0] >= 2 or prior[1] >= day or prior[2] != 'failed'):
                blocks[pack.aid]='tried';continue
            if _unclear(conn):
                stop='unclear';break
            conn.execute('INSERT INTO gumroad_daily VALUES(?,?)',(day,pack.aid))
            conn.execute('DELETE FROM gumroad_settings WHERE key=?',(f'unclear_{pack.aid}',))
            conn.execute('INSERT OR REPLACE INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                         (pack.aid,(prior[0] if prior else 0)+1,day,'working',prior[3] if prior else None,None,pack.kind,pack.name))
        queue, live = [], None   # the shelf and the live catalog change with every attempt
        product_id = prior[3] if prior else None
        uncertain = False
        try:
            digest = hashlib.sha256(pack.zip_path.read_bytes()).digest()
            if product_id:
                if get(f'upload_digest_{pack.aid}',None,db_path) != digest.hex():
                    raise APIError('Uploaded Pack maarindi; Store draft owner chudandi')
                product = client.get_product(product_id)
            elif (own := __import__('safety_adopt').draft(client,pack,db_path)):   # Y5: a dead run left its draft; go on with it, no second one
                product, product_id = own, own['id']
                put(f'upload_digest_{pack.aid}',digest.hex(),db_path)
                with connect(db_path) as conn:
                    conn.execute('UPDATE gumroad_attempts SET product_id=? WHERE aid=?',(product_id,pack.aid))
            else:
                file_url = client.upload_file(pack.zip_path)
                put(f'upload_digest_{pack.aid}',digest.hex(),db_path)
                uncertain = True
                create_fields = pack.create_args(file_url)
                if not create_fields.get('taxonomy_id'):
                    try:
                        create_fields.update(listing_discovery.creation_fields(pack,client,selltest.products_root(products_dir)))
                    except (APIError,AttributeError,TypeError,ValueError):
                        pass  # Existing quality/publish gates still apply during a catalog outage.
                product = client.create_product(**create_fields)
                product_id = product.get('id')
                if not isinstance(product_id,str) or not product_id:
                    raise APIError('Product id ledu; Store drafts owner chudandi')
                with connect(db_path) as conn:
                    conn.execute('UPDATE gumroad_attempts SET product_id=? WHERE aid=?',(product_id,pack.aid))
                uncertain = False
            put('last_product_keys', sorted(product), db_path)
            url = product.get('short_url') or product.get('url')
            url, reason = tg_listed.validate_url(url)
            if not url:
                raise APIError('Product public link ledu; /autolist status chudandi')
            if pack.cover_url:
                try:
                    client.add_cover(product_id,pack.cover_url)
                except APIError as exc:
                    if exc.status in (401,403,404):raise
                    report(f'Pack #{pack.aid}: Cover add kaaledu; Store lo cover pettandi.\nNext: /autolist status',send)
            import gumroad_samples
            import gumroad_bundles
            fresh = (gumroad_samples.fresh(pack,db_path,products_dir) if pack.sample_parent else
                     gumroad_bundles.fresh(pack,db_path,products_dir) if pack.bundle_members else
                     listing_builder.build(pack.pack,db_path,products_dir))
            if fresh != pack or hashlib.sha256(pack.zip_path.read_bytes()).digest() != digest:
                raise APIError('Pack maarindi; malli check cheyali')
            final_buyer_check(pack,url,db_path,products_dir,now)
            gumroad_retitle.require_unique(pack.name,client,db_path,exclude_product=product_id,exclude_aid=pack.aid)
            _pictures_first(client,product_id,pack,db_path,products_dir)   # T3: cover, square picture, previews
            _last_word(pack,db_path)   # after every slow call: nothing may come between this and the publish call
            client.enable(product_id)
            saved = (gumroad_samples.save_link(pack,url,db_path) if pack.sample_parent else
                     gumroad_bundles.save_link(pack,url,db_path) if pack.bundle_members else
                     tg_listed.set_listed(pack.aid,url,db_path,now))
            if not saved['ok']:
                raise APIError('Listed record save kaaledu; /doctor chudandi')
            if not pack.sample_parent and not pack.bundle_members:selltest.start_listed(pack.aid,db_path,products_dir,now)
            with connect(db_path) as conn:
                conn.execute("UPDATE gumroad_attempts SET state='listed',url=? WHERE aid=?",(url,pack.aid))
                conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)',(day,pack.aid))
                notice(conn,f'listed:{pack.aid}:{day}',listing_notice(pack.aid,pack.name,url))
            results.append(pack.aid);niches.add(pack.kind)
            _gate(pack.aid,True,'',db_path)
            try:
                __import__('public_channel').enqueue(pack,url,product_id,db_path,products_dir)
            except (ValueError,OSError,sqlite3.Error):
                report('Buyer Channel post check kaaledu; listing safe ga undi.\nNext: /channel status',send)
            flush_notices(db_path,send)
        except (APIError, OSError, ValueError, RuntimeError, sqlite3.Error, zipfile.BadZipFile) as exc:
            safe = exc.reason if isinstance(exc,APIError) else 'Pack check fail ayindi; /ready chudandi'
            rejected = isinstance(exc,APIError) and exc.status in (400,401,403,404,409,422,429)
            state = 'uncertain' if uncertain and not rejected else 'failed'
            if product_id:
                try:
                    client.disable(product_id)
                    tg_listed.remove_listed(pack.aid,db_path)
                    __import__("gumroad_samples").remove_link(pack.aid,db_path)
                    __import__("gumroad_bundles").remove_link(pack.aid,db_path)
                except (APIError, sqlite3.Error):
                    state = 'uncertain'
                    safe = 'Draft disable confirm kaaledu; Store owner chudandi'
            with connect(db_path) as conn:
                conn.execute('UPDATE gumroad_attempts SET state=? WHERE aid=?',(state,pack.aid))
            _gate(pack.aid,False,safe,db_path)
            put('last_fail',{'day':day,'aid':pack.aid,'reason':safe},db_path)
            if state == 'uncertain' or isinstance(exc,APIError) and exc.status in (401,403,404):
                put('enabled',False,db_path)
                put('probe',{'ok':False,'reason':safe},db_path)
            report(f'Pack #{pack.aid}: {safe}\nNext: /autolist status',send)
        if only_id is not None:
            break
    if only_id is None:_remember_run(day,stop,blocks,now,db_path)
    if results:
        __import__('gumroad_offers').sync(db_path,products_dir,now,client,send)
        refresh_pages(db_path, products_dir, send)
    try:
        __import__('public_channel').run(db_path,products_dir,now)
        __import__('channel_tips').run(db_path,now)   # CUK-1: one tip a day (same channel limits)
        __import__('channel_queue').run(db_path,now)  # P4-C-1: one Cowork queue post a day (same channel limits)
    except (ValueError,OSError,sqlite3.Error):
        report('Buyer Channel aagindi; next run check chestondi.\nNext: /channel status',send)
    return results


def refresh_pages(db_path=None, products_dir=None, send=None):
    try:
        import listed_site
        listed_site.prepare(db_path, products_dir)
    except (OSError, ValueError, sqlite3.Error):
        report("Listed Pack Site refresh kaaledu; next run retry chestondi.\nNext: /autolist status", send)


def status(db_path=None, products_dir=None, now=None):
    switch = get('enabled',False,db_path)
    proof = get('probe',{},db_path)
    try:
        packs = available(db_path,products_dir,now)
    except Exception:  # lead fix push128: one bad pack must never crash the owner's /autolist status (1 Dec 13:00)
        packs = None
    import ready_queue
    why = ready_queue.why_not_listed(db_path,now)
    lines = ['Autolist: '+('ON' if switch else 'OFF'),
             'Probe: '+plain(proof.get('reason') or 'inka run cheyaledu'),
             f'Robot list chesindi: {listed_today(db_path,now)} (ee roju, max 2)'+(' — '+why if why else ''),
             'Next Pack: '+('check ayyaledu; robot next run lo malli chustundi' if packs is None else
                            f'#{packs[0].aid} {packs[0].name}' if packs else 'SELLABLE private profile tho kotha Pack ledu')]
    lines.append('Next: '+('/autolist off' if switch else '/autolist on' if proof.get('ok') else
                           'Gumroad setup tarvata probe run cheyandi.'))
    return '\n'.join(lines)


def change_listing(aid, relist=False, db_path=None, products_dir=None, now=None, client=None, send=None, repair_hidden=False):
    import tg_listed
    row = records(db_path).get(aid)
    if not row or not row['product_id']:
        return 'Robot Gumroad product ID ledu; Store lo owner check cheyandi.\nNext: /autolist status'
    client = client or Client(configured_token())
    mutated = False
    try:
        if not relist:
            client.disable(row['product_id'])
            tg_listed.remove_listed(aid,db_path)
            __import__("gumroad_samples").remove_link(aid,db_path)
            __import__("gumroad_bundles").remove_link(aid,db_path)
            with connect(db_path) as conn:
                conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=?",(aid,))
            refresh_pages(db_path, products_dir, send)
            return f'Pack #{aid} Gumroad lo disable chesanu ✅\nNext: /relist {aid}'
        if not enabled(db_path) or not guardrails.automation_allowed(db_path):
            return 'Autolist OFF leda robot pause ayyindi.\nNext: /autolist on'
        expected = 'listed' if repair_hidden else 'disabled'
        if row['state'] != expected:
            return 'Pack disabled state lo ledu.\nNext: /autolist status'
        if repair_hidden:
            observed = client.get_product(row['product_id'])
            if observed.get('deleted') or observed.get('published') not in (False, 'false'):
                return 'API publish repair avasaram ledu leda support ledu.\nNext: /setup'

        sample=next((s for s in __import__("gumroad_samples").rows(db_path) if s["aid"]==aid),None)
        bundle=next((b for b in __import__("gumroad_bundles").rows(db_path) if b["aid"]==aid),None)
        if bundle:
            try:
                pack=__import__("gumroad_bundles").rebuild(aid,db_path,products_dir)
            except (ValueError,OSError,StopIteration):
                pack=None
        elif sample:
            parent=next((p for p in choices(db_path,products_dir,now) if p.aid==sample["parent"]),None)
            pack=__import__("gumroad_samples").build(parent,aid,db_path,products_dir) if parent else None
        else:
            pack = next((p for p in choices(db_path,products_dir,now) if p.aid == aid),None)
        if not pack or hashlib.sha256(pack.zip_path.read_bytes()).hexdigest() != get(f'upload_digest_{aid}',None,db_path):
            raise APIError('Uploaded Pack maarindi leda SELLABLE kaadu; /ready chudandi')
        final_buyer_check(pack,row['url'],db_path,products_dir,now)
        with connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            present = conn.execute('SELECT 1 FROM gumroad_daily WHERE day=? AND aid=?',(local_day(now),aid)).fetchone()
            if not present:
                if conn.execute('SELECT COUNT(*) FROM gumroad_daily WHERE day=?',(local_day(now),)).fetchone()[0]>=2:
                    return 'Ee roju 2 slots aipoyayi; repu try cheyandi.\nNext: /autolist status'
                conn.execute('INSERT INTO gumroad_daily VALUES(?,?)',(local_day(now),aid))
            changed = conn.execute("UPDATE gumroad_attempts SET state='working' WHERE aid=? AND state=?",(aid,expected)).rowcount
            if not changed:
                return 'Vere run ee Pack handle chestondi.\nNext: /autolist status'
        mutated = True
        _last_word(pack,db_path)
        client.enable(row['product_id'])
        saved=(__import__('gumroad_samples').save_link(pack,row['url'],db_path) if pack.sample_parent else
               __import__('gumroad_bundles').save_link(pack,row['url'],db_path) if pack.bundle_members else
               tg_listed.set_listed(aid,row['url'],db_path,now))
        if not saved['ok']:
            raise APIError('Listed record save kaaledu')
        if not pack.sample_parent and not pack.bundle_members:selltest.start_listed(aid,db_path,products_dir,now)
        with connect(db_path) as conn:
            conn.execute("UPDATE gumroad_attempts SET state='listed' WHERE aid=?",(aid,))
            conn.execute('INSERT OR IGNORE INTO gumroad_success VALUES(?,?)',(local_day(now),aid))
        refresh_pages(db_path, products_dir, send)
        return f'Pack #{aid} Gumroad lo malli pettanu ✅\n{row["url"]}\nUndo: /unlist {aid}\nNext: /autolist status'
    except (APIError,OSError,ValueError,sqlite3.Error) as exc:
        if isinstance(exc,APIError) and exc.status==404:
            # Y5: this one product is gone in the shop. That says nothing about the key, so the listing work of the robot stays on.
            tg_listed.remove_listed(aid,db_path)
            __import__("gumroad_samples").remove_link(aid,db_path)
            __import__("gumroad_bundles").remove_link(aid,db_path)
            with connect(db_path) as conn:
                conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=?",(aid,))
            return f'Pack #{aid} shop lo ledu (delete ayindi). Robot list nundi teesesanu.\nNext: /gone'
        if relist and (not repair_hidden or mutated):
            try:
                client.disable(row['product_id'])
                tg_listed.remove_listed(aid,db_path)
                with connect(db_path) as conn:
                    conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=?",(aid,))
            except (APIError,sqlite3.Error):
                # R1-A-1: OFF with an old 'probe OK' never came back by itself; the row stays unclear until it is settled.
                put('enabled',False,db_path)
                put('probe',{'ok':False,'reason':'Relist result confirm kaaledu','at':(now or dt.datetime.now(dt.timezone.utc)).isoformat()},db_path)
        if isinstance(exc,APIError) and exc.status in (401,403,404):
            put('enabled',False,db_path);put('probe',{'ok':False,'reason':exc.reason},db_path)
        reason = exc.reason if isinstance(exc,APIError) else 'Pack check fail ayindi'
        return reason+'\nNext: /autolist status'


def queue_request(action,aid,db_path=None):
    if action not in ('list','unlist','relist'):raise ValueError('Unknown listing request')
    with connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS gumroad_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT, aid INTEGER, done INTEGER DEFAULT 0)')
        conn.execute('BEGIN IMMEDIATE')
        if not conn.execute('SELECT 1 FROM gumroad_requests WHERE action=? AND aid=? AND done=0',(action,aid)).fetchone():
            conn.execute('INSERT INTO gumroad_requests(action,aid) VALUES(?,?)',(action,aid))
    return f'Pack #{aid} {action} request save chesanu; secret unna step lo chestanu.\nNext: /autolist status'


def process_requests(db_path=None,products_dir=None,now=None,client=None,send=None):
    if client is None and not configured_token():return []
    with connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_requests'").fetchone():return []
        requests=conn.execute('SELECT id,action,aid FROM gumroad_requests WHERE done=0 ORDER BY id LIMIT 20').fetchall()
    processed=[]
    for rid,action,aid in requests:
        if action=='list':
            result=run(db_path,products_dir,now,client,send,aid)
            text=f'Pack #{aid}: '+('listing chesanu.' if result else 'listing cheyaledu; gate/daily slots check cheyandi.')+'\nNext: /autolist status'
        else:
            text=change_listing(aid,action=='relist',db_path,products_dir,now,client,send)
        with connect(db_path) as conn:
            notice(conn,f'request:{rid}',text)
            conn.execute('UPDATE gumroad_requests SET done=1 WHERE id=?',(rid,))
        flush_notices(db_path,send)
        processed.append(rid)
    return processed


def maybe_start(db_path=None, products_dir=None, now=None, client=None, send=None):
    """First token-bearing normal run probes and arms once; explicit owner OFF wins."""
    now=now or dt.datetime.now(dt.timezone.utc)
    if not configured_token() or get('owner_off',False,db_path) is True or not guardrails.automation_allowed(db_path):
        return False
    if unclear(db_path):
        settle_unclear(db_path,products_dir,now,client)
        if unclear(db_path):return False
    prior=get('probe',None,db_path)
    if prior is not None and not isinstance(prior,dict):prior=None
    was_enabled=get('enabled',None,db_path)
    if isinstance(prior,dict) and prior.get('ok') is True:
        if was_enabled is True:
            return True
        # Older versions did not distinguish a manual OFF from a default OFF.
        # Preserve a previously disabled, successfully probed account conservatively.
        if was_enabled is False:
            return False
    else:
        def recent(value):
            try:
                stamp=dt.datetime.fromisoformat(str(value).replace('Z','+00:00'))
                if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=dt.timezone.utc)
                return (now-stamp).total_seconds()<86400
            except (ValueError,TypeError):
                return False
        # Lead fix push127: packs just got their private profile -> probe again now (do not wait 24 h).
        fresh_profiles=bool(_ensure_profiles(products_dir, db_path))
        if prior and not prior.get('at') and not fresh_profiles:
            prior=dict(prior,at=now.isoformat());put('probe',prior,db_path)
            return False
        if not fresh_profiles and (prior and recent(prior.get('at')) or recent(get('automatic_probe_at',None,db_path))):
            return False
        put('automatic_probe_at',now.isoformat(),db_path)
        messages=[]
        if not probe(db_path,products_dir,now,client,messages.append):
            if messages:report(messages[-1],send)
            return False
    if get('owner_off',False,db_path) is True or not guardrails.automation_allowed(db_path):
        return False
    put('enabled',True,db_path)
    put('automatic_started',True,db_path)
    with connect(db_path) as conn:
        notice(conn,'automatic-probe-on','Gumroad probe OK — robot ippudu list chestundi (stop: /autolist off)')
    flush_notices(db_path,send)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['probe','run'])
    parser.add_argument('--db')
    parser.add_argument('--products')
    args = parser.parse_args(argv)
    if args.action == 'probe':
        return 0 if probe(args.db, args.products) else 1
    maybe_start(args.db,args.products)
    process_requests(args.db,args.products)
    run(args.db,args.products)
    print(__import__('ready_queue').log_line(args.db),flush=True)   # R1-A-4: numbers and reason codes only
    __import__("gumroad_offers").sync(args.db,args.products)
    import gumroad_sales
    gumroad_sales.watch(args.db)
    import listed_site
    print('Shop step part: pages',flush=True)   # lead push146: the log names the part that was cut
    listed_site.prepare(args.db,args.products)
    print('Shop step part: covers',flush=True)
    listed_site.sync_covers(args.db,args.products)
    # The Captain plans first; on a planned day the older Pinterest planner path steps aside.
    print('Shop step part: marketing',flush=True)
    marketing_team(args.db,args.products)
    import pinterest_api
    print('Shop step part: Pinterest',flush=True)
    pinterest_api.run(args.db,args.products)
    import site_seo
    site_seo.request(args.db)
    try:   # CUA-1: read-only home page check after a publish and once a day while /site auto is ON
        __import__('site_health').probe(args.db)
    except (OSError, ValueError, sqlite3.Error):
        pass
    try:   # CUC-1: imported how-to articles wait in /list for the owner (max 3 new a day)
        __import__('site_articles').queue(args.db)
    except (OSError, ValueError, sqlite3.Error):
        pass
    try:   # W6-E-2: imported Cowork channel posts wait in /list as drafts (max 3 new a day; nothing posts from here)
        __import__('cowork_channel').queue(args.db)
    except (OSError, ValueError, sqlite3.Error):
        pass
    try:   # W6-H-1: the robot's own weekly outside check of the public store (once per ISO week, logged out)
        __import__('weekly_outside').run(args.db)
    except (OSError, ValueError, sqlite3.Error):
        pass
    return 0


def marketing_team(db_path=None, products_dir=None, now=None):
    """CXLA-2: the marketing Captain plans and runs today's jobs; a failure never stops the cycle."""
    try:
        from marketing import captain
        return captain.run_day(db_path,products_dir,now)
    except Exception as exc:
        import message_diet
        message_diet.enqueue('Marketing team run aagindi ('+type(exc).__name__+'); repu malli try chestundi.\nNext: /team plan',db_path,now,group='robot')
        return None


if __name__ == '__main__':
    raise SystemExit(main())
