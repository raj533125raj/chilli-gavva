"""Official Pinterest v5 image Pins, enabled only by owner-supplied credentials."""
import base64
import datetime as dt
import hashlib
import json
import os
import re
from urllib.parse import urlencode, urlsplit
from pathlib import Path
import urllib.error
import urllib.request

from gumroad_api import APIError, NoRedirect
import gumroad_autolist as auto


class Client:
    def __init__(self,token,board_id,opener=None):
        self._token,self.board_id=str(token or '').strip(),str(board_id or '').strip()
        self.site_base='';self.look_first=opener is None;self._seen={};self.now=None
        self._open=opener or urllib.request.build_opener(NoRedirect()).open

    def _request(self,method,path,payload=None):
        if not self._token:raise APIError('Pinterest token ledu')
        request=urllib.request.Request('https://api.pinterest.com/v5/'+path,
            data=json.dumps(payload).encode() if payload is not None else None,method=method,
            headers={'Authorization':'Bearer '+self._token,'Content-Type':'application/json','Accept':'application/json'})
        try:
            with self._open(request,timeout=30) as response:result=json.load(response)
        except urllib.error.HTTPError as exc:
            code=exc.code;exc.close()
            raise APIError('Pinterest board request fail ayindi; scope/board ownership check cheyandi',code) from None
        except (OSError,ValueError,urllib.error.URLError):
            raise APIError('Pinterest board result confirm kaaledu; next run board list check chestundi') from None
        if not isinstance(result,dict):raise APIError('Pinterest board response sari ledu')
        if method=='GET' and path.split('?')[0]=='boards':   # Y5-G-1: an answer in an unknown form never makes a second board
            import safety_shapes
            words=safety_shapes.guard('pinterest boards',result,first='bookmark=' not in path)
            if words:raise APIError(words)
        return result

    def ensure_board(self,niche,db_path=None):
        niche=re.sub('[^a-z0-9_-]+','-',str(niche).lower()).strip('-')[:60] or 'digital-downloads'
        scope=hashlib.sha256(self._token.encode()).hexdigest()[:16]+':'+niche
        cached=auto.get('pinterest_board:'+scope,'',db_path)
        if cached:return cached
        name='Chilli Gavva - '+niche.replace('_',' ').replace('-',' ').title()
        bookmark='';seen=set()
        for _ in range(20):
            result=self._request('GET','boards?'+urlencode(dict(page_size=100,**({'bookmark':bookmark} if bookmark else {}))))
            items=result.get('items')
            if not isinstance(items,list):raise APIError('Pinterest boards list sari ledu')
            match=next((row for row in items if isinstance(row,dict) and row.get('name')==name and row.get('id')),None)
            if match:
                board=str(match['id']);auto.put('pinterest_board:'+scope,board,db_path);return board
            bookmark=result.get('bookmark')
            if not bookmark:break
            if not isinstance(bookmark,str) or bookmark in seen:raise APIError('Pinterest boards pagination sari ledu')
            seen.add(bookmark)
        else:raise APIError('Pinterest boards list complete kaaledu; Board create cheyaledu')
        with auto.connect(db_path) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS pinterest_board_setup(scope TEXT PRIMARY KEY,state TEXT)')
            conn.execute('BEGIN IMMEDIATE')
            old=conn.execute('SELECT state FROM pinterest_board_setup WHERE scope=?',(scope,)).fetchone()
            if old and old[0] in ('working','uncertain'):
                raise APIError('Pinterest Board result confirm kaaledu; /pinterest guide chudandi')
            conn.execute("INSERT OR REPLACE INTO pinterest_board_setup VALUES(?,'working')",(scope,))
        try:
            result=self._request('POST','boards',{'name':name,'privacy':'PUBLIC','description':'Digital templates and printable packs for personal use.'})
            board=result.get('id')
            if not isinstance(board,str) or not board:raise APIError('Pinterest Board ID confirm kaaledu')
        except APIError as exc:
            with auto.connect(db_path) as conn:
                conn.execute('UPDATE pinterest_board_setup SET state=? WHERE scope=?',('failed' if exc.status else 'uncertain',scope))
            raise
        auto.put('pinterest_board:'+scope,board,db_path)
        with auto.connect(db_path) as conn:conn.execute("UPDATE pinterest_board_setup SET state='ready' WHERE scope=?",(scope,))
        return board

    def _made_today(self,title,description,link):
        """Y5: a run posted this Pin and died before it could save. Its id, or '' (also when the board can not tell)."""
        if self.board_id not in self._seen:
            self._seen[self.board_id]=[]
            try:
                items=self._request('GET','boards/'+self.board_id+'/pins?page_size=100').get('items')
                self._seen[self.board_id]=[row for row in items if isinstance(row,dict)] if isinstance(items,list) else []
            except APIError:pass
        now=self.now or dt.datetime.now(dt.timezone.utc)
        now=now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc)
        for row in self._seen[self.board_id]:
            try:made=dt.datetime.fromisoformat(str(row.get('created_at')).replace('Z','+00:00'))
            except ValueError:continue
            made=made if made.tzinfo else made.replace(tzinfo=dt.timezone.utc)
            fresh=abs(now-made)<dt.timedelta(hours=26)
            if fresh and (row.get('title'),row.get('description'),row.get('link'))==(title,description,link) and isinstance(row.get('id'),str) and row['id']:
                self._seen[self.board_id].remove(row)
                return row['id']
        return ''

    def create_pin(self,title,description,link,image_path):
        if not self._token or not self.board_id:raise APIError('Pinterest token/board ID ledu; OFF lo undi')
        import tg_listed
        import sell_ready
        import secret_guard
        clean,_=tg_listed.validate_url(link)
        if not clean and self.site_base:
            target=urlsplit(str(link));base=urlsplit(self.site_base)
            if (target.scheme=='https' and target.netloc==base.netloc and not target.query and not target.fragment
                    and re.fullmatch(re.escape(base.path.rstrip('/'))+r'/listed-[1-9][0-9]*/',target.path)):
                clean=target.geturl()
        if not clean:raise APIError('Pin listed Pack link sari ledu')
        # Only the robot's known public tracking fields may leave the private plan.
        import utm   # B12-B: Gumroad product links get the shared tags; our own site page keeps a plain source tag
        link=utm.tag(clean,'pins','selltest')
        if link==clean:link=clean+'?utm_source=pins&utm_campaign=selltest'
        if sell_ready.check_money_text(title+'\n'+description) or secret_guard.scan_text(title+'\n'+description):
            raise APIError('Pin public copy safe kaadu')
        path=Path(image_path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size>20*1024*1024:
            raise APIError('Pin PNG file sari ledu')
        data=path.read_bytes()
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):raise APIError('Pin PNG format kavali')
        try:
            from PIL import Image
            with Image.open(path) as image:image.verify()
        except (ImportError,OSError,ValueError):raise APIError('Pin image verify kaaledu') from None
        if self.look_first:
            made=self._made_today(title[:100],description[:800],link)
            if made:return made
        payload={'board_id':self.board_id,'title':title[:100],'description':description[:800],'link':link,
                 'media_source':{'source_type':'image_base64','content_type':'image/png','data':base64.b64encode(data).decode('ascii')}}
        request=urllib.request.Request('https://api.pinterest.com/v5/pins',data=json.dumps(payload).encode(),method='POST',headers={
            'Authorization':'Bearer '+self._token,'Content-Type':'application/json','Accept':'application/json'})
        try:
            # No retry of an ambiguous POST: a timeout may already have made the Pin.
            with self._open(request,timeout=30) as response:result=json.load(response)
        except urllib.error.HTTPError as exc:
            code=exc.code;exc.close()
            reason={401:'Pinterest token sari ledu (401)',403:'Pinterest trial-access limit leda scope ledu (403)',
                    429:'Pinterest rate limit vachindi (429)'}.get(code,'Pinterest API request fail ayindi')
            raise APIError(reason,code) from None
        except (OSError,ValueError,urllib.error.URLError):raise APIError('Pinterest timeout leda response sari ledu') from None
        if not isinstance(result,dict) or not isinstance(result.get('id'),str) or not result['id']:
            raise APIError('Pinterest Pin ID confirm kaaledu')
        return result['id']


def is_on(db_path=None):
    """Y6-D: the token is the owner's first yes; /golive door 1 off (or three failures one after another) closes the door again."""
    return auto.get('pinterest_off',False,db_path) is not True


def set_on(on,db_path=None):
    auto.put('pinterest_off',not on,db_path)
    try:
        from marketing import team
        team.set_on('pinterest',bool(on),db_path)      # the Captain's Pinterest cube posts with the same token
    except (ImportError,ValueError):pass


def run(db_path=None,products_dir=None,now=None,env=None,client=None,send=None):
    env=os.environ if env is None else env
    token,board=env.get('PINTEREST_ACCESS_TOKEN','').strip(),env.get('PINTEREST_BOARD_ID','').strip()
    auto.put('optional:pinterest',bool(token and board),db_path)
    if not token or not board or not is_on(db_path) or not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):return []
    try:
        from marketing import captain,team
        if team.is_on('pinterest',db_path) and team.jobs(captain.today(now),db_path,cube='captain'):
            return []  # CXLC-1: today the marketing Captain's Pinterest cube posts (same tables, same 5/day cap)
    except ImportError:
        pass
    import post_planner
    import tg_listed
    import selltest
    client=client or Client(token,board)
    import selltest_site
    if isinstance(client,Client):client.site_base=selltest_site.base_url(db_path);client.look_first,client.now=True,now
    day=auto.local_day(now);products=selltest.products_root(products_dir)
    post_planner.refresh_ready_plan(products,now=now,db_path=db_path)
    plan_path=post_planner.plan_path_for(products);plan=post_planner.load_plan(plan_path)
    listed={r['id']:r['url'] for r in tg_listed.all_listed(db_path)}
    day_rows=[r for r in plan if r.get('date')==day]
    with auto.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
    posted=[];room=__import__('switch_board').room('pinterest',5,db_path,now)   # the first day of a new door: one
    for index,row in enumerate(day_rows,1):
        if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
        if row.get('channel')!='pinterest' or row.get('status')!='todo' or row.get('ready') is not True:continue
        aid=str(row.get('pack_id','')).split('-')[0]
        if not aid.isdigit() or int(aid) not in listed:continue
        if __import__('pin_designs')._hidden(int(aid),db_path):continue   # CUH-1: hidden products are held
        clean,_=tg_listed.validate_url(row.get('link'))
        import gumroad_samples
        lead=gumroad_samples.lead_link(int(aid),db_path)
        if clean not in {listed[int(aid)],lead}:continue
        image=Path(row.get('asset',''))
        if not image.is_absolute():image=auto.ROOT/image
        # A plan cannot upload arbitrary local/private images outside its products tree.
        try:
            if not image.resolve().is_relative_to(products.resolve()) or image.is_symlink():continue
            import pin_ready
            if pin_ready.check_pins(image.parent):continue
            metadata=json.loads((image.parent/pin_ready.META_FILE).read_text())
            match=next((p for p in metadata.get('pins',[]) if p.get('file')==image.name and
                        p.get('title')==row.get('title') and p.get('description')==row.get('description') and
                        tg_listed.validate_url(p.get('link'))[0]==clean),None)
            if match is None:continue
            key=hashlib.sha256((row.get('title','')+'\n'+row.get('description','')+'\n'+clean).encode()+image.read_bytes()).hexdigest()
        except (OSError,ValueError,TypeError):continue
        with auto.connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            old=conn.execute('SELECT day,state,pin_id FROM pinterest_posts WHERE asset_key=?',(key,)).fetchone()
            if old and old[1]=='posted':
                post_planner.mark_posted(plan,day,index,now);row['pin_id']=old[2]
                post_planner.save_plan(plan,plan_path)
                continue
            if old and (old[1]!='failed' or old[0]>=day):continue
            if conn.execute('SELECT COUNT(*) FROM pinterest_daily WHERE day=?',(day,)).fetchone()[0]>=room:break
            conn.execute('INSERT INTO pinterest_daily VALUES(?,?)',(day,key))
            conn.execute("INSERT OR REPLACE INTO pinterest_posts VALUES(?,?,'working',NULL)",(key,day))
        try:
            if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
            if callable(getattr(type(client),'ensure_board',None)):
                import product_builder
                item=auto.guardrails.get_approval(int(aid),db_path) or {}
                niche=product_builder.draft_format(item.get('title',''),item.get('payload','')) or 'digital-downloads'
                client.board_id=client.ensure_board(niche,db_path)
            if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
            link=row['link']
            import gumroad_samples
            sample_link=gumroad_samples.lead_link(int(aid),db_path)
            if sample_link:
                link=sample_link
            elif auto.get(f'pages-cover:{aid}:cover.png',None,db_path):
                link=selltest_site.base_url(db_path)+f'/listed-{aid}/'
            description=row.get('description','')
            launch=__import__('gumroad_offers').mention(int(aid),db_path,now)
            if launch:description=description[:max(0,799-len(launch))]+' '+launch
            description=__import__('public_channel').pin_description(description,db_path)
            pin_id=client.create_pin(row.get('title',''),description,link,image)
            with auto.connect(db_path) as conn:
                conn.execute("UPDATE pinterest_posts SET state='posted',pin_id=? WHERE asset_key=?",(pin_id,key))
                auto.notice(conn,'pin:'+pin_id,f'Pinterest Pin pettanu ✅ Pack #{aid}\nhttps://www.pinterest.com/pin/{pin_id}/\nNext: /today')
            post_planner.mark_posted(plan,day,index,now);row['pin_id']=pin_id
            post_planner.save_plan(plan,plan_path);posted.append(pin_id)
            auto.flush_notices(db_path,send)
        except APIError as exc:
            with auto.connect(db_path) as conn:
                conn.execute('UPDATE pinterest_posts SET state=? WHERE asset_key=?',('failed' if exc.status else 'uncertain',key))
            auto.report(exc.reason+'\nNext: Pinterest setup check chesi repu try cheyandi.',send)
            break
    try:   # CVG-1: the owner-approved A/B/C design Pins, same guards, same tables, same 5-a-day cap
        import pin_designs
        posted+=pin_designs.post_ready(db_path,client,now,limit=room)
        auto.flush_notices(db_path,send)
    except (ImportError,OSError,ValueError):
        pass
    return posted
