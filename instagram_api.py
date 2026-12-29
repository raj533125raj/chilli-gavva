"""Official Instagram Login carousel API, owner switch OFF by default, one publish per day."""
import datetime as dt
import json
import os
import re
import urllib.request
import guardrails
import gumroad_autolist as auto


class Client:
    def __init__(self, opener=None):
        self.token=os.environ.get('INSTAGRAM_ACCESS_TOKEN','')
        self.account=os.environ.get('INSTAGRAM_ACCOUNT_ID','')
        self.open=opener or urllib.request.build_opener(__import__('gumroad_api').NoRedirect()).open
        if not self.token or not re.fullmatch(r'\d+',self.account):raise ValueError('Instagram Secrets inka levu')
    def call(self, path, data=None):
        if not re.fullmatch(r'[0-9]+(?:/(?:media|media_publish))?(?:\?fields=status_code)?',path):raise ValueError('API path refused')
        request=urllib.request.Request('https://graph.instagram.com/v27.0/'+path,
            data=json.dumps(data).encode() if data is not None else None,
            headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
        with self.open(request,timeout=20) as response:return json.load(response)
    def child(self,url):return self.call(self.account+'/media',dict(image_url=url,is_carousel_item=True))['id']
    def parent(self,children,caption):return self.call(self.account+'/media',dict(media_type='CAROUSEL',children=','.join(children),caption=caption))['id']
    def status(self,container):return self.call(str(container)+'?fields=status_code').get('status_code')
    def publish(self,container):return self.call(self.account+'/media_publish',dict(creation_id=container))['id']


def enabled(db_path=None):return auto.get('instagram_enabled',False,db_path) is True


def connect(db_path=None):
    conn=guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS instagram_posts(aid INTEGER PRIMARY KEY,state TEXT,container TEXT,media TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS instagram_daily(day TEXT PRIMARY KEY,aid INTEGER)')
    return conn


def publish(aid, urls, caption, db_path=None, now=None, client=None, products_dir=None, fetch=None):
    import design_review
    import selltest_site
    import cubes
    def allowed():
        return (enabled(db_path) and guardrails.automation_allowed(db_path)
                and cubes.get_cube_state('instagram-team',db_path,default='on')!='off'
                and int(aid) in {a for a,_,_ in design_review.live_packs(db_path)})
    if not allowed():return False
    day=auto.local_day(now)
    with connect(db_path) as conn:
        if conn.execute('SELECT 1 FROM instagram_daily WHERE day=?',(day,)).fetchone():return False
        state=conn.execute('SELECT state FROM instagram_posts WHERE aid=?',(int(aid),)).fetchone()
        if state and state[0]!='pending':return False
    import instagram_drafts
    import hashlib
    pack=design_review.pack_folder(aid,products_dir)
    if pack is None:return False
    draft=instagram_drafts.build(aid,pack,products_dir,db_path)
    if not draft or (draft/'caption.txt').read_text()!=caption:return False
    base=selltest_site.base_url(db_path).rstrip('/')+'/instagram/'+str(int(aid))+'/'
    if urls != [base+f'slide{i}.jpg' for i in range(1,6)] or not caption or len(caption)>2200:return False
    def get(url):
        with urllib.request.build_opener(__import__('gumroad_api').NoRedirect()).open(url,timeout=15) as response:
            return response.read(8*1024*1024+1)
    hashes=json.loads((draft/'draft.json').read_text())['files']
    for url in urls:
        if hashlib.sha256((fetch or get)(url)).hexdigest()!=hashes[url.rsplit('/',1)[1]]:return False
    client=client or Client()
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM instagram_daily WHERE day=?',(day,)).fetchone():return False
        row=conn.execute('SELECT state,container FROM instagram_posts WHERE aid=?',(int(aid),)).fetchone()
        if row and row[0]!='pending':return False
        if not row:conn.execute("INSERT INTO instagram_posts VALUES(?,'creating',NULL,NULL)",(int(aid),))
    if not row:
        children=[]
        for url in urls:
            if not allowed():return False
            child=str(client.child(url))
            if client.status(child)!='FINISHED':return False
            children.append(child)
        if not allowed():return False
        container=str(client.parent(children,caption))
        with connect(db_path) as conn:conn.execute("UPDATE instagram_posts SET state='pending',container=? WHERE aid=?",(container,int(aid)))
    else:container=row[1]
    ready=client.status(container)
    if ready in ('EXPIRED','ERROR'):      # Y6-D: a container lives 24 hours (Instagram help, read 30 Dec 2026); a dead one blocked every later post
        with connect(db_path) as conn:conn.execute("UPDATE instagram_posts SET state='creating' WHERE aid=? AND state='pending'",(int(aid),))
        raise ValueError('container '+ready)
    if ready!='FINISHED' or not allowed():return False
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM instagram_daily WHERE day=?',(day,)).fetchone():return False
        conn.execute('INSERT INTO instagram_daily VALUES(?,?)',(day,int(aid)))
        conn.execute("UPDATE instagram_posts SET state='publishing' WHERE aid=?",(int(aid),))
    if not allowed():return False
    media=str(client.publish(container))
    with connect(db_path) as conn:conn.execute("UPDATE instagram_posts SET state='posted',media=? WHERE aid=?",(media,int(aid)))
    import message_diet
    message_diet.enqueue(f'Instagram lo post pettanu: Pack #{int(aid)}\nNext: /instagram off',db_path,now,group='post')
    return True


def run(db_path=None,products_dir=None,now=None):
    if not enabled(db_path):return []
    import instagram_drafts,design_review,selltest_site,switch_board
    if not switch_board.keys('instagram',os.environ,db_path):return []      # said once by the board, not swallowed
    if switch_board.tried_today('instagram',db_path,now):return []          # one try a day, a good or a bad one
    posted=[]
    with connect(db_path) as conn:
        if conn.execute('SELECT 1 FROM instagram_daily WHERE day=?',(auto.local_day(now),)).fetchone():return []
        held={r[0] for r in conn.execute("SELECT aid FROM instagram_posts WHERE state!='pending'")}
    for aid,_pid,_url in design_review.live_packs(db_path):
        if aid in held:continue
        folder=instagram_drafts.root(products_dir)/str(aid)
        if not (folder/'caption.txt').is_file():continue
        base=selltest_site.base_url(db_path).rstrip('/')+'/instagram/'+str(aid)+'/'
        try:
            if publish(aid,[base+f'slide{i}.jpg' for i in range(1,6)],(folder/'caption.txt').read_text(),db_path,now,
                       products_dir=products_dir):posted.append(aid)
        except (OSError,ValueError,KeyError) as exc:
            why=str(getattr(exc,'code','') or type(exc).__name__)
        else:why='' if aid in posted else 'not ready'
        with connect(db_path) as conn:
            row=conn.execute('SELECT state,media FROM instagram_posts WHERE aid=?',(aid,)).fetchone()
            # Nothing is public before media_publish: a half-made container is thrown away and made again another day.
            if row and row[0]=='creating':conn.execute('DELETE FROM instagram_posts WHERE aid=?',(aid,))
        if row and row[0]!='pending' or why not in ('','not ready'):switch_board.note('instagram',aid,'ok' if aid in posted else 'fail',str(row[1]) if aid in posted else why,db_path,now)
        break  # one bounded posting attempt per run; unresolved writes are never repeated
    return posted
