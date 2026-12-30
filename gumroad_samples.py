"""One real, gated free lead sample per paid niche, using normal autolist slots."""
import html
import datetime as dt
import json
from pathlib import Path
import sqlite3
import zipfile
import guardrails
import free_sample
import listing_builder
import sample_pdf
import tg_listed


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_samples (niche TEXT PRIMARY KEY, aid INTEGER UNIQUE NOT NULL, parent INTEGER NOT NULL)')


def rows(db_path):
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return []
    with sqlite3.connect(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_samples'").fetchone():return []
        return [dict(zip(('niche','aid','parent'),r)) for r in conn.execute('SELECT niche,aid,parent FROM gumroad_samples')]


def build(parent, aid, db_path, products_dir):
    # parent has already passed the paid pack truth, sell-ready and buyer gates.
    receipt=tg_listed.get_listed(parent.aid,db_path)
    if parent.price<=0 or not receipt:raise ValueError('Listed paid parent required')
    import january_kit_shop as january_kit
    link=paid_link(receipt['url'])   # P2-F-1: page, README and PDF link to the paid page tagged utm_source=sample
    folder=free_sample.build(parent.aid,products_dir,db_path,member_spec={
        'id':parent.aid,'folder':parent.pack.name,'title':parent.name,'format':parent.kind},
        paid_url=link,compact=True,**({'kit':True} if january_kit.is_kit(aid,db_path) else {}))
    if january_kit.is_kit(aid,db_path):return _kit_listing(parent,aid,folder,link)
    check(folder,link)
    text=(folder/'listing.txt').read_text()
    from listing_fields import parse_fields
    fields=parse_fields(text)
    import listing_description
    copy={'who_for':['People considering '+parent.name+' who want to try its layout before choosing the full version.']}
    text=listing_description.make(folder,copy,fields['description'])
    import cowork_samples   # W6-F-1: a Cowork sample title/text only when it passes the same truth check
    picked=cowork_samples.fit_for(receipt['url'],folder)
    if picked:
        fields['title'],text=picked
    fields['title']=own_title(fields['title'],parent.name,aid,db_path)
    # CUA0-1: every sample's file facts are the same 3-page PDF, so the facts-only opening alone is shared by all
    # samples ("same first sentence" truth hold). The first sentence names the paid pack it previews (true, unique).
    pages=len(free_sample.pages(Path(folder)/'sample.pdf'))
    text='A free '+str(pages)+'-page PDF preview of '+parent.name+'.\n\n'+text
    description='\n'.join('<p>'+html.escape(block).replace('\n','<br>')+'</p>' for block in text.split('\n\n') if block.strip())
    description+='<p>Full version: <a href="'+html.escape(link,quote=True)+'">'+html.escape(parent.name)+'</a></p>'
    return listing_builder.Listing(aid,folder,fields['title'],description,0,parent.currency,
        ('free sample','pdf preview',parent.kind.replace('_',' ')[:20]),folder/'product.zip',folder/'cover.png',
        parent.kind,'Two real content pages and a full-version guide.',sample_parent=parent.aid)


def own_title(title,paid,aid,db_path):
    """Two samples never carry one name in the shop. A long paid name is cut at its end, so two packs for different
    people can end up alike: then the end of the name is kept instead. Still alike: this sample is held."""
    import gumroad_autolist as auto
    import listing_truth
    flat=lambda t:' '.join(str(t or '').split()).casefold()
    taken={flat(r['title']) for other,r in auto.records(db_path).items() if other!=aid and r['state'] in ('working','uncertain','listed')}
    if flat(title) not in taken:return title
    front,end='Free sample: ',' - Preview PDF'
    words=str(paid).split()
    while words and (len(front+' '.join(words)+end)>listing_truth.TITLE_MAX or words[0].lower() in ('for','and','with','of','in','to','-','&')):words.pop(0)
    other=front+' '.join(words)+end
    if len(words)<3 or flat(other) in taken:raise ValueError('Another free sample already has this name')
    return other


def _kit_listing(parent,aid,folder,link):
    """U6-E-1: the January kit has its own words; the last link is the full pack, like every sample."""
    import january_kit_shop as january_kit
    check(folder,link)
    import listing_description
    text=listing_description.make(folder,{'who_for':['Anyone who wants five simple pages for a fresh start in January.']},january_kit.description())
    text=january_kit.OPENING+' The last page names a full pack.\n\n'+text
    description='\n'.join('<p>'+html.escape(block).replace('\n','<br>')+'</p>' for block in text.split('\n\n') if block.strip())
    description+='<p>Full version: <a href="'+html.escape(link,quote=True)+'">'+html.escape(parent.name)+'</a></p>'
    return listing_builder.Listing(aid,folder,january_kit.title(),description,0,parent.currency,
        ('january 2027 kit','2027 calendar','free printable','habit tracker','monthly budget'),folder/'product.zip',folder/'cover.png',
        parent.kind,'Five free January pages in A4 and US Letter.',sample_parent=parent.aid)


SAMPLE_SOURCE='sample'
FOLLOWER_KEY='sample_follower_drafts'


def paid_link(url):
    """P2-F-1 / Q2-0B: the paid product link used inside a free sample, tagged utm_source=sample so a sale that came
    from a sample can be told apart. Only utm_source is kept: the link must fit on ONE line of the sample PDF's
    full-version page (the long utm_medium/utm_campaign form wrapped and broke the PDF link check). Not a Gumroad
    product link: unchanged."""
    import utm
    from urllib.parse import parse_qsl,urlencode,urlsplit,urlunsplit
    try:
        checked=utm.product_url(url,'site','sample')   # the canonical checks (https Gumroad /l/ link, no personal data)
    except ValueError:
        return url
    parts=urlsplit(checked)
    kept=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k.lower() not in ('utm_source','utm_medium','utm_campaign')]
    kept.append(('utm_source',SAMPLE_SOURCE))
    return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(kept),parts.fragment))


def pdf_has_link(pdf_bytes, link):
    """The whole link is printed in the PDF: in one text line, or split over consecutive lines by the PDF wrapper
    (pdf_design.wrap_text splits a long word). Only text drawn with the PDF writer's Tj lines counts."""
    import re
    raw=pdf_bytes.decode('latin-1')
    if link in raw:return True
    pieces=[m.replace('\\(','(').replace('\\)',')').replace('\\\\','\\') for m in re.findall(r'\((.*?)(?<!\\)\) Tj ET',raw)]
    for start,piece in enumerate(pieces):
        if not piece or not link.startswith(piece):continue
        joined=piece
        for nxt in pieces[start+1:]:
            if joined==link:break
            if not nxt or not link.startswith(joined+nxt):break
            joined+=nxt
        if joined==link:return True
    return False


def ends_with_paid_link(description, paid_url):
    """The sample page's LAST link is the paid page (utm sample)."""
    import re
    links=re.findall(r'href="([^"]+)"',str(description or ''))
    return bool(links) and html.unescape(links[-1])==paid_url and 'utm_source=sample' in paid_url


def follower_update(parent_name, sample_url, paid_url, pages=3):
    """P2-F-1: a short follower update DRAFT (English, buyer-facing). Never posted by the robot: the owner copies it
    into Gumroad -> Emails. No price, no promise, no 'free download' wording."""
    return '\n'.join(['New: a free sample of '+parent_name,
                      'See '+str(pages)+' real pages before you choose: '+sample_url,
                      'Full version: '+paid_url,
                      'Personal use only.'])


def save_follower_draft(parent_aid, parent_name, sample_url, paid_url, db_path=None, now=None):
    """Once per paid parent: the draft waits as ONE /todo row until the owner marks it done."""
    import gumroad_autolist as auto
    items=auto.get(FOLLOWER_KEY,[],db_path) or []
    if any(i.get('parent')==int(parent_aid) for i in items):return False
    items.append({'parent':int(parent_aid),'name':str(parent_name)[:60],'day':auto.local_day(now),
                  'text':follower_update(parent_name,sample_url,paid_link(paid_url))})
    auto.put(FOLLOWER_KEY,items,db_path)
    return True


def follower_drafts(db_path=None):
    import gumroad_autolist as auto
    items=auto.get(FOLLOWER_KEY,[],db_path) or []
    if not isinstance(items,list):return []
    try:   # lead 30 Dec: the draft of pack 285 named the first idea ("yes monthly family budget ... Digital"), not the name in the shop
        import gumroad_bundles
        names=gumroad_bundles.live_titles(db_path)
    except Exception:
        names={}
    out=[]
    for item in items:
        name=names.get(int(item.get('parent') or 0))
        if name and item.get('name') and str(item.get('text','')).startswith('New: a free sample of '):
            item=dict(item,name=name[:60],text='\n'.join(['New: a free sample of '+name]+str(item['text']).split('\n')[1:]))
        out.append(item)
    return out


def check(folder, paid_url):
    free_sample.validate(folder)
    listing_builder.check_public_zip(Path(folder)/'product.zip')
    kit=json.loads((Path(folder)/'sample.json').read_text()).get('kit') is True if (Path(folder)/'sample.json').is_file() else False
    if len(free_sample.pages(Path(folder)/'sample.pdf'))!=(6 if kit else 3):raise ValueError('Sample must have three pages')
    with zipfile.ZipFile(Path(folder)/'product.zip') as archive:
        if paid_url not in archive.read('README.txt').decode():raise ValueError('Full version link missing')
    if not pdf_has_link((Path(folder)/'sample.pdf').read_bytes(),paid_url):
        raise ValueError('Full version PDF link missing')


def choices(db_path, products_dir, now=None, older_than_today=False):
    import gumroad_autolist as auto
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):return []
    listed=set(tg_listed.listed_ids(db_path))
    if older_than_today:
        listed={aid for aid in listed if auto.local_day(dt.datetime.fromisoformat(tg_listed.get_listed(aid,db_path)['listed_ts'].replace('Z','+00:00')))<auto.local_day(now)}
    if not listed:return []
    attempts=auto.records(db_path)
    completed={row['niche'] for row in rows(db_path) if row['aid'] in attempts and not (
        attempts[row['aid']]['state']=='failed' and attempts[row['aid']]['tries']<2 and attempts[row['aid']]['day']<auto.local_day(now))}
    parents={}
    import sample_tab   # CUE-1: the parents the Cowork J-1 specs chose go first in their niche
    ordered=sorted(auto.choices(db_path,products_dir,now,{'include':listed,'exclude_kinds':completed}),
                   key=lambda p:not sample_tab.tab_for((tg_listed.get_listed(p.aid,db_path) or {}).get('url')))
    for parent in ordered:
        if parent.aid not in listed or parent.price<=0:continue
        if older_than_today:
            receipt=tg_listed.get_listed(parent.aid,db_path)
            stamp=dt.datetime.fromisoformat(receipt['listed_ts'].replace('Z','+00:00'))
            if auto.local_day(stamp)>=auto.local_day(now):continue
        parents.setdefault(parent.kind,parent)
    import january_kit_shop as january_kit   # U6-E-1: once per season one free January kit goes first
    kit_niche=january_kit.niche(january_kit.year(now) or 0)
    kit_row=next((r for r in rows(db_path) if r['niche']==kit_niche),None)
    kit_parent=kit_row['parent'] if kit_row else january_kit.parent_for(db_path,now)
    if kit_parent in listed and january_kit.year(now) and not (kit_row and kit_row['aid'] in attempts) and auto.get('sample_plan_on',False,db_path) is True:
        found=next((p for p in auto.choices(db_path,products_dir,now,{'include':{kit_parent}}) if p.aid==kit_parent and p.price>0),None)
        if found:parents={kit_niche:found,**{k:p for k,p in parents.items() if p.aid!=found.aid}}   # first, and never instead of the others
    import sample_plan   # T5-J-1: more than one sample per kind, only while the owner has the plan ON
    wanted=[aid for aid in sample_plan.next_parents(db_path,now) if aid in listed and aid not in {p.aid for p in parents.values()}]
    if wanted:
        for parent in sorted(auto.choices(db_path,products_dir,now,{'include':set(wanted)}),key=lambda p:wanted.index(p.aid) if p.aid in wanted else 99):
            if parent.aid in wanted and parent.price>0:parents.setdefault(parent.kind+':'+str(parent.aid),parent)
    result=[]
    for niche,parent in parents.items():
        with auto.connect(db_path) as conn:
            schema(conn);conn.execute('BEGIN IMMEDIATE')
            row=conn.execute('SELECT aid,parent FROM gumroad_samples WHERE niche=?',(niche,)).fetchone()
            if row is None:
                aid=conn.execute("INSERT INTO approvals(kind,title,payload,status) VALUES('free_sample',?,'{}','approved')",
                                 ('Free sample: '+parent.name,)).lastrowid
                conn.execute('INSERT INTO gumroad_samples VALUES(?,?,?)',(niche,aid,parent.aid))
            else:
                aid,pid=row
        # Keep pack preparation outside the reservation transaction: buyer
        # preparation may write its own private check receipt.
        if row is not None and pid!=parent.aid:
            parent=next((p for p in auto.choices(db_path,products_dir,now,{'include':{pid}}) if p.aid==pid and p.aid in listed),None)
            if parent is None:continue
        prior=auto.records(db_path).get(aid)
        if prior and not (prior['state']=='failed' and prior['tries']<2 and prior['day']<auto.local_day(now)):continue
        try:result.append(build(parent,aid,db_path,products_dir))
        except (OSError,ValueError,RuntimeError,zipfile.BadZipFile):continue
    return result


def fresh(pack, db_path, products_dir):
    parent=next((p for p in __import__('gumroad_autolist').choices(db_path,products_dir,None,{'include':{pack.sample_parent}}) if p.aid==pack.sample_parent),None)
    if parent is None:raise ValueError('Paid parent missing')
    return build(parent,pack.aid,db_path,products_dir)


def save_link(pack, url, db_path):
    # Sample receipts are separate from paid pack receipts/build queues.
    import selltest
    with selltest._connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS sell_test_sample_links (approval_id INTEGER PRIMARY KEY, url TEXT NOT NULL)')
        conn.execute('INSERT OR REPLACE INTO sell_test_sample_links VALUES(?,?)',(pack.sample_parent,url))
    receipt=tg_listed.get_listed(pack.sample_parent,db_path) or {}
    if receipt.get('url'):   # P2-F-1: the sample is live -> one follower update draft for the owner
        name=str(getattr(pack,'name','') or '').replace('Free sample: ','')
        save_follower_draft(pack.sample_parent,receipt.get('title') or name,url,receipt['url'],db_path)
    return {'ok':True}


def remove_link(aid, db_path):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        row=conn.execute('SELECT parent FROM gumroad_samples WHERE aid=?',(aid,)).fetchone()
        if row and conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test_sample_links'").fetchone():
            conn.execute('DELETE FROM sell_test_sample_links WHERE approval_id=?',(row[0],))


def lead_link(aid, db_path):
    """Only use a sample while its paid parent is still listed."""
    return free_sample.links(db_path).get(int(aid),'') if tg_listed.get_listed(int(aid),db_path) else ''


def metrics(db_path, since=None):
    import gumroad_autolist as auto
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():return {}
    with sqlite3.connect(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_attempts'").fetchone():return {}
        attempts={aid:{'kind':kind,'state':state} for aid,kind,state in conn.execute(
            'SELECT aid,kind,state FROM gumroad_attempts')}
    samples={r['aid']:r for r in rows(db_path)}
    totals={}
    for aid,row in attempts.items():
        if row['state'] in ('listed','disabled'):
            totals.setdefault(row['kind'],{'free_downloads':0,'paid_sales':0})
    with sqlite3.connect(db_path or guardrails.DB_PATH) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():return totals
        has=conn.execute("SELECT 1 FROM sqlite_master WHERE name='sale_sources'").fetchone()
        sql=('SELECT g.aid,SUM(g.active)'+(',SUM(g.active*COALESCE(a.real,1))' if has else ',SUM(g.active)')+' FROM gumroad_sales g'
             +(' LEFT JOIN sale_sources a ON a.sale_id=g.sale_id' if has else '')+(' WHERE g.day>?' if since else '')+' GROUP BY g.aid')
        # Y6-E: 'since' is a moment seven days ago; the week is the owner's seven days, today included, as on every other page
        first=auto.local_day(dt.datetime.fromisoformat(str(since).replace('Z','+00:00'))) if since else ''
        for aid,count,paid in conn.execute(sql,(first,) if since else ()):
            row=attempts.get(aid)
            if not row:continue
            niche=row['kind'];totals.setdefault(niche,{'free_downloads':0,'paid_sales':0})
            totals[niche]['free_downloads']+=int(count or 0)-(0 if aid in samples else int(paid or 0))
            totals[niche]['paid_sales']+=0 if aid in samples else int(paid or 0)
    return totals


def report(db_path, since=None):
    return '\n'.join(niche.replace('_',' ')+': Free downloads '+str(values['free_downloads'])+
                     ', paid sales '+str(values['paid_sales']) for niche,values in sorted(metrics(db_path,since).items()))


def evening_line(db_path=None, now=None):
    """CUE-2: one evening line when free samples went live today through the guarded autolist ('' otherwise)."""
    import gumroad_autolist as auto
    day=auto.local_day(now)
    attempts=auto.records(db_path)
    live=[r for r in rows(db_path) if (attempts.get(r['aid']) or {}).get('state')=='listed'
          and (attempts.get(r['aid']) or {}).get('day')==day]
    if not live:return ''
    return f'Free sample live: {len(live)} (free, /unlist N tho teeyochu)'
