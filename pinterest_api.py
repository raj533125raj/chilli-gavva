"""Official Pinterest v5 image Pins, enabled only by owner-supplied credentials."""
import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from gumroad_api import APIError, NoRedirect
import gumroad_autolist as auto


class Client:
    def __init__(self,token,board_id,opener=None):
        self._token,self.board_id=str(token or '').strip(),str(board_id or '').strip()
        self._open=opener or urllib.request.build_opener(NoRedirect()).open

    def create_pin(self,title,description,link,image_path):
        if not self._token or not self.board_id:raise APIError('Pinterest token/board ID ledu; OFF lo undi')
        import tg_listed
        import sell_ready
        import secret_guard
        clean,_=tg_listed.validate_url(link)
        if not clean:raise APIError('Pin Gumroad link sari ledu')
        # Only the robot's known public tracking fields may leave the private plan.
        link=clean+'?utm_source=pinterest&utm_campaign=selltest'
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


def run(db_path=None,products_dir=None,now=None,env=None,client=None,send=None):
    env=os.environ if env is None else env
    token,board=env.get('PINTEREST_ACCESS_TOKEN','').strip(),env.get('PINTEREST_BOARD_ID','').strip()
    if not token or not board or not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):return []
    import post_planner
    import tg_listed
    import selltest
    client=client or Client(token,board)
    day=auto.local_day(now);products=selltest.products_root(products_dir)
    post_planner.refresh_ready_plan(products,now=now,db_path=db_path)
    plan_path=post_planner.plan_path_for(products);plan=post_planner.load_plan(plan_path)
    listed={r['id']:r['url'] for r in tg_listed.all_listed(db_path)}
    day_rows=[r for r in plan if r.get('date')==day]
    with auto.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
    posted=[]
    for index,row in enumerate(day_rows,1):
        if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
        if row.get('channel')!='pinterest' or row.get('status')!='todo' or row.get('ready') is not True:continue
        aid=str(row.get('pack_id','')).split('-')[0]
        if not aid.isdigit() or int(aid) not in listed:continue
        clean,_=tg_listed.validate_url(row.get('link'))
        if clean!=listed[int(aid)]:continue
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
            if conn.execute('SELECT COUNT(*) FROM pinterest_daily WHERE day=?',(day,)).fetchone()[0]>=5:break
            conn.execute('INSERT INTO pinterest_daily VALUES(?,?)',(day,key))
            conn.execute("INSERT OR REPLACE INTO pinterest_posts VALUES(?,?,'working',NULL)",(key,day))
        try:
            if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
            pin_id=client.create_pin(row.get('title',''),row.get('description',''),row['link'],image)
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
    return posted
