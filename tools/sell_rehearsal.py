"""Real buyer packs, official API clients and encrypted Git save/restore, offline.

Only HTTP and Telegram delivery are fake. No source checkout is copied; the
temporary Git repository contains exclusively the rehearsal's encrypted state.
"""
import argparse
from contextlib import ExitStack
import datetime as dt
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))


def require(value, reason):
    if not value:raise AssertionError(reason)


class OfflineAPI:
    """Stateful HTTP service; unexpected calls fail instead of reaching a host."""
    def __init__(self):
        self.products={};self.sales=[];self.pins=[];self.calls=[];self.uploads=[];self.deleted=[]

    def open(self,request,timeout=30):
        url=urlsplit(request.full_url);method=request.get_method();path=url.path
        self.calls.append((method,url.hostname,path))
        payload=json.loads(request.data) if request.data and url.hostname!='storage.example.com' else {}
        result={'success':True}
        if url.hostname=='storage.example.com':
            require(request.get_header('Authorization') is None,'Storage got private API credentials')
            if path=='/zip':
                require(request.data.startswith(b'PK'),'Upload is not the real buyer ZIP')
                self.uploads.append(bytes(request.data))
            else:
                from PIL import Image
                with Image.open(io.BytesIO(request.data)) as image:image.verify()
        elif url.hostname=='api.gumroad.com':
            require(request.get_header('Authorization')=='Bearer fixture-gumroad','Gumroad token missing')
            if path=='/v2/user':result['user']={'id':'owner'}
            elif path=='/v2/categories':
                result['categories']=[dict(id=41,path='business/spreadsheets'),dict(id=42,path='design/social-media/templates'),
                                      dict(id=43,path='career/resume'),dict(id=44,path='productivity/planners')]
            elif path=='/v2/direct_uploads':
                require(payload['blob']['byte_size']>0,'Image bytes missing')
                result.update(signed_id='fixture-image-'+str(len(self.calls)),
                              direct_upload=dict(url='https://storage.example.com/image',headers={'Content-Type':payload['blob']['content_type']}))
            elif path=='/v2/files/presign':
                result.update(upload_id='upload',key='key',parts=[{'part_number':1,'presigned_url':'https://storage.example.com/zip'}])
            elif path=='/v2/files/complete':result['file_url']='https://files.example.com/zip'
            elif path=='/v2/products' and method=='GET':result['products']=list(self.products.values())
            elif path=='/v2/products' and method=='POST':
                require(payload['published']=='false','Create must remain unpublished')
                pid='product-'+str(len(self.calls))
                self.products[pid]=dict(payload,id=pid,published=False,url='https://gumroad.com/l/'+pid)
                result['product']=self.products[pid]
            elif path=='/v2/sales':result['sales']=self.sales
            elif path.startswith('/v2/products/'):
                pid=path.split('/')[3]
                require(pid in self.products,'Unknown product')
                if path.endswith('/covers') and method=='POST':
                    require(payload.get('signed_blob_id'),'Image attachment missing')
                    covers=self.products[pid].setdefault('covers',[])
                    covers.append(dict(id='cover-'+str(len(covers)),url='https://public-files.gumroad.com/'+pid+'/'+str(len(covers))+'.png',type='image'))
                    result['covers']=covers
                elif path.endswith('/thumbnail') and method=='POST':
                    require(payload.get('signed_blob_id'),'Thumbnail attachment missing')
                    self.products[pid]['thumbnail_url']='https://public-files.gumroad.com/'+pid+'/thumbnail.png'
                    result['thumbnail']=dict(url=self.products[pid]['thumbnail_url'])
                elif method=='PUT' and path=='/v2/products/'+pid:
                    require(set(payload)<={'name','description','tags','taxonomy_id'},'Maintenance changed protected fields')
                    self.products[pid].update(payload)
                    categories={41:'business/spreadsheets',42:'design/social-media/templates',43:'career/resume',44:'productivity/planners'}
                    if 'taxonomy_id' in payload:self.products[pid]['category']=categories[payload['taxonomy_id']]
                    result['product']=self.products[pid]
                elif path.endswith('/enable'):self.products[pid]['published']=True
                elif path.endswith('/disable'):self.products[pid]['published']=False
                elif method=='DELETE':self.deleted.append(pid);del self.products[pid]
                elif method=='GET':result['product']=self.products[pid]
                else:raise AssertionError('Unexpected product operation')
            else:raise AssertionError('Unexpected Gumroad endpoint')
        elif url.hostname=='api.pinterest.com':
            if path=='/v5/boards' and method=='GET':result={'items':[]}
            elif path=='/v5/boards' and method=='POST':result={'id':'board-fixture'}
            elif path.startswith('/v5/boards/') and path.endswith('/pins') and method=='GET':result={'items':self.pins}
            elif path=='/v5/pins' and method=='POST':
                require(payload['media_source']['source_type']=='image_base64','Pin image missing')
                self.pins.append(payload);result={'id':'pin-'+str(len(self.pins))}
            else:raise AssertionError('Unexpected Pinterest endpoint')
        else:raise AssertionError('Unexpected network host')
        response=io.BytesIO(json.dumps(result).encode())
        response.headers={'ETag':'"fixture-upload"'}
        return response


def save_restore(root,db,products,key):
    """Commit genuine encrypted parts, discard plaintext, restore the committed pair."""
    from scripts import db_crypt
    import state_store
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.PIPE).decode().strip()
    git('init','-q')
    git('config','user.name','sell rehearsal');git('config','user.email','name@example.com')
    fake={'DB_KEY':key}
    archive=root/state_store.ARCHIVE
    db_crypt.pack_products(str(products),str(archive),environ=fake)
    state_store.prepare_save(root,client=None)
    db_crypt.encrypt(str(db),str(root/'agent_data.db.enc'),environ=fake)
    git('add','agent_data.db.enc','products.version','products.tar.gz.enc.parts')
    git('commit','-qm','Sell rehearsal encrypted save')
    saved=git('rev-parse','HEAD')
    require('agent_data.db' not in git('ls-files').splitlines(),'Plaintext committed')
    db.unlink();shutil.rmtree(products);archive.unlink()
    # Restore exactly the committed bytes; this is not an in-memory DB copy.
    for name in git('ls-files').splitlines():
        data=subprocess.check_output(['git','show',saved+':'+name],cwd=root)
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    require(state_store.restore_archive(root)=='parts','Committed parts did not restore')
    db_crypt.decrypt(str(root/'agent_data.db.enc'),str(db),environ=fake)
    db_crypt.unpack_products(str(archive),str(products),environ=fake)
    return saved


def morning(root,live_shape,start):
    """Approved rows and real packs that passed the real gates, in this folder. Returns the owner messages it sent."""
    import guardrails
    import listing_builder
    import notify
    import product_builder as builder
    from tools.sell_proof import spec_for
    products,db,sent=root/'products',root/'agent_data.db',[]
    def send(text):return notify.send(text,str(db),start)
    kinds=((51,'sheets'),(52,'resume'))
    if live_shape:
        kinds=tuple((51+i,('sheets','resume')[i%2]) for i in range(12))
        # Real production tables, no copied owner data or credentials.
        with guardrails.connect(str(db)) as conn:
            for aid in range(51,109):
                spec=spec_for(('sheets','resume')[(aid-51)%2])
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,?,'approved')",
                    (aid,start.isoformat(),spec.get('name','Buyer Pack'),json.dumps(spec)))
    with patch.object(builder,'PRODUCTS_DIR',str(products)),patch.object(guardrails,'DB_PATH',str(db)), \
            patch.object(guardrails,'KILL_FILE',str(root/'KILL_SWITCH')), \
            patch.object(notify,'_post',side_effect=lambda token,chat,text:sent.append(str(text)) or True):
        for index,(aid,kind) in enumerate(kinds):
            spec=spec_for(kind)
            if not live_shape:
                with guardrails.connect(str(db)) as conn:
                    conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,?,'approved')",
                                 (aid,start.isoformat(),spec.get('name',kind),json.dumps(spec)))
            folder=builder.build_product(spec,aid,out_dir=str(products))
            builder._record(str(db),aid,'built',folder)
            verdict=builder.truth_check_folder(aid,folder,db_path=str(db),out_dir=str(products),notify_fn=send)
            require(verdict['verdict']=='ready','Buyer pack did not pass the real gates')
            (products/'upload'/folder/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
            if live_shape and index==9:
                require(len(builder.builds(str(db)))==10,'Initial ten real packs missing')
                print('BIG-16 DAY: initial 58 approved rows + 10 actual packs',flush=True)
                with guardrails.connect(str(db)) as conn:
                    require(conn.execute("SELECT COUNT(*) FROM approvals WHERE status='approved'").fetchone()[0]==58,'Initial schema shape changed')
    return sent


def prepared(root,live_shape,start):
    """The same morning for every rehearsal of one test run: really built and checked once, then copied."""
    if os.environ.get('CHILLI_TEST')!='1':
        return morning(root,live_shape,start)
    import test_cache
    files,sent=test_cache.keep(['sell_rehearsal.morning',live_shape,start.isoformat()],lambda folder:morning(Path(folder),live_shape,start))
    test_cache.copy(files,root)
    return list(sent)


def files_of(folder):
    return {str(path.relative_to(folder)):path.read_bytes() for path in sorted(Path(folder).rglob('*')) if path.is_file()}


def rehearse(live_shape=False, test_timeout=False, buyerready=False, played=None):
    """played: the result of the same day without the timeout. A timeout day that is proven to start from the very same
    database, product files and program is the same day; it is then not played a second time."""
    import daily_receipts
    import guardrails
    import gumroad_api
    import gumroad_autolist as auto
    import gumroad_sales
    import gumroad_samples
    import listed_site
    import listing_builder
    import message_diet
    import notify
    import pin_ready
    import pinterest_api
    import product_builder as builder
    import tg_listed
    from tools.sell_proof import spec_for
    start=dt.datetime(2026,11,29,7,tzinfo=dt.timezone.utc)
    world=OfflineAPI();sent=[];public_posts=[];fallback_mode="current"
    with tempfile.TemporaryDirectory(prefix='sell-rehearsal-state-') as tmp,ExitStack() as stack:
        root=Path(tmp);products=root/'products';db=root/'agent_data.db'
        stack.enter_context(patch.object(builder,'PRODUCTS_DIR',str(products)))
        stack.enter_context(patch.object(guardrails,'DB_PATH',str(db)))
        stack.enter_context(patch.object(guardrails,'KILL_FILE',str(root/'KILL_SWITCH')))
        stack.enter_context(patch.object(notify,'_telegram_configured',return_value=(True,'fixture','owner')))
        stack.enter_context(patch.object(notify,'_post',side_effect=lambda token,chat,text:sent.append(str(text)) or True))
        original=daily_receipts.message_claim
        stack.enter_context(patch.object(daily_receipts,'message_claim',
            side_effect=lambda day,digest,kind,db_path,env=None:original(day,digest,kind,db_path,env={})))
        # Bind every notification to this real rehearsal day, even in a clock sweep.
        current=[start]
        def send(text):return notify.send(text,str(db),current[0])
        sent+=prepared(root,live_shape,start)
        if buyerready:auto.put('buyer_ready_on', True, str(db))
        if live_shape:
            auto.put('public_channel','@buyer_packs',str(db))
            import telegram_inbox
            stack.enter_context(patch.object(telegram_inbox,'send_photo',
                side_effect=lambda token,target,path,caption='':public_posts.append((target,path,caption)) or True))
        if live_shape:print('BIG-16 DAY: two new real packs and kits built',flush=True)
        before_day=root/'before-day.db'
        shutil.copy2(db,before_day)
        if test_timeout:
            from tools import last_green, run_tests_chunked
            import cycle_safety
            import runpy
            files_before=files_of(products) if played else None
            code=root/'cycle_entry.py'
            code.write_text('from gumroad_autolist import run as run_cycle\n')
            def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.PIPE).decode().strip()
            git('init','-q');git('config','user.name','rehearsal');git('config','user.email','name@example.com')
            git('add','cycle_entry.py');git('commit','-qm','Saved cycle entry')
            baseline=git('rev-parse','HEAD')
            code.write_text('raise RuntimeError("Candidate cannot run")\n')
            git('commit','-qam','Broken candidate cycle entry')
            snapshot=root/'code-snapshot'
            safety=root/'cycle-safety.json'
            stack.enter_context(patch.object(cycle_safety,'path_for',return_value=safety))
            last_green.prepare(root,snapshot)
            def timed_out(*args,**kwargs):
                db.write_bytes(b'interrupted test state')
                raise subprocess.TimeoutExpired(args[0],1)
            result=run_tests_chunked.run_chunk(['tests.rehearsal_timeout'],runner=timed_out,timeout=1,log_func=lambda _:None)
            require(result['timed_out'],'Fault did not time out the real chunk controller')
            fallback_mode=last_green.select(root,snapshot,'failure',baseline)
            require(fallback_mode=='fallback','Timeout did not select saved code')
            selected_run=runpy.run_path(str(code))['run_cycle']
            require(db.read_bytes()==before_day.read_bytes(),'Fallback did not restore pre-test DB')
            if played:
                require(played.get('live_shape')==live_shape and played.get('buyerready')==buyerready,'The played day was another kind of day')
                require(selected_run is auto.run,'Fallback chose another program than the played day')
                require(files_of(products)==files_before,'The timeout changed product files')
                return dict(played,fallback=fallback_mode)
        else:
            selected_run=auto.run
        with patch.dict(os.environ,{'GUMROAD_ACCESS_TOKEN':''}):
            require(not auto.maybe_start(str(db),products,start,send=send),'Token-free robot enabled itself')
        client=gumroad_api.Client('fixture-gumroad',opener=world.open)
        with patch.dict(os.environ,{'GUMROAD_ACCESS_TOKEN':'fixture-gumroad'}):
            require(auto.maybe_start(str(db),products,start,client,send),'Token probe did not arm automatic listings')
        require(len(world.deleted)==1,'Unpublished probe was not deleted')
        require(auto.enabled(str(db)),'Autolist is not ON')
        paid=selected_run(str(db),products,start,client,send)
        if live_shape:print('BIG-16 DAY: two paid listings via official API client; mode='+fallback_mode,flush=True)
        require(len(paid)==2 and (live_shape or set(paid)=={51,52}),'First day did not list two actual paid packs')
        require(auto.run(str(db),products,start,client,send)==[],'Daily cap allowed a third listing')
        require(auto.listed_today(str(db),start)==2,'First-day ledger lost the two listings')
        if live_shape:
            same_day_samples=gumroad_samples.choices(str(db),products,start)
            require(same_day_samples,'No actual free sample built during the first day')
            require(len(public_posts)==2,'New paid listings did not reach public Channel')
            pages=listed_site.prepare(str(db),products)
            require(len(pages)==2,'First-day Site missing')
            pid=auto.records(str(db))[paid[0]]['product_id']
            world.sales=[{'id':'sale-rehearsal','product_id':pid,'created_at':start.isoformat()}]
            require(gumroad_sales.watch(str(db),start,client,send)==1,'First-day sale ledger missing')
            require(message_diet.scheduled(send,str(db),start),'First-day morning card missing')
            evening=start.replace(hour=14);current[0]=evening
            require(message_diet.scheduled(send,str(db),evening),'First-day evening card missing')
            evening_card=sent[-1]
            require('Sales 1' in evening_card,'First-day evening sale count missing')
            first_day_messages=list(sent)

        # Next day uses the same two slots for actual three-page free samples.
        day_two_start=len(sent)
        next_day=start+dt.timedelta(days=1);current[0]=next_day
        samples=auto.run(str(db),products,next_day,client,send)
        require(len(samples)==2,'Next day did not list two free samples')
        sample_rows=gumroad_samples.rows(str(db))
        require({s['aid'] for s in sample_rows}==set(samples),'Sample receipts missing')
        require(auto.listed_today(str(db),next_day)==2,'Samples bypassed shared daily slots')
        pages=listed_site.prepare(str(db),products)
        require(len(pages)==2,'Listed landing pages missing')
        for parent in paid:
            link=gumroad_samples.lead_link(parent,str(db));require(link,'Sample lead link missing')
            page=(products/'listed-site'/f'listed-{parent}'/'index.html').read_text()
            require(link in page,'Landing page does not lead to the sample')
            folder=next((products/'upload').glob(str(parent)+'-*'))
            pin_ready.make_campaign_pins(folder,products/'marketing'/folder.name/'pinterest',
                next_day,tg_listed.get_listed(parent,str(db))['url'])
        pins=pinterest_api.run(str(db),products,next_day,
            {'PINTEREST_ACCESS_TOKEN':'fixture-pin','PINTEREST_BOARD_ID':'board-fixture'},
            pinterest_api.Client('fixture-pin','board-fixture',world.open),send)
        require(pins,'No actual checked Pin reached the official API client')
        require(all(any(gumroad_samples.lead_link(aid,str(db)) in row['link'] for aid in paid) for row in world.pins),
                'Pins did not lead to the free sample')
        if not live_shape:
            pid=auto.records(str(db))[paid[0]]['product_id']
            world.sales=[{'id':'sale-rehearsal','product_id':pid,'created_at':next_day.isoformat()}]
            require(gumroad_sales.watch(str(db),next_day,client,send)==1,'Sale did not reach the private ledger')
            evening=next_day.replace(hour=14);current[0]=evening
            require(message_diet.scheduled(send,str(db),evening),'Evening card did not reach Telegram')
            evening_card=sent[-1]
        require(sum(t.startswith('Sale vachindi') for t in sent)==1,'Sale did not send one immediate owner receipt')
        require('Sales 1' in evening_card,'Evening card does not contain the real sale count')
        if live_shape:
            require(all('https://t.me/buyer_packs' in row['description'] for row in world.pins),'Pins missing Channel link')
            require(all('https://t.me/buyer_packs' in (products/'listed-site'/f'listed-{aid}'/'index.html').read_text() for aid in paid),'Site missing Channel link')
        if test_timeout:
            last_green.restore_code(root,snapshot)
        saved=save_restore(root,db,products,secrets.token_urlsafe(32))
        if live_shape:print('BIG-16 DAY: encrypted parts/pointer commit + plaintext discard/restore passed',flush=True)
        if test_timeout:
            cycle_safety.record_save('success',fallback_mode,path=safety,send=lambda _:None)
            require(cycle_safety.read(safety)['save_failures']==0,'Fallback did not save successfully')
        current[0]=next_day if live_shape else next_day+dt.timedelta(days=1)
        require(auto.listed_today(str(db),start)==2 and auto.listed_today(str(db),next_day)==2,'Saved listing numbers lost')
        require(sum(row['sales'] for row in gumroad_sales.counts(str(db)))==1,'Saved sale number lost')
        before=len(sent)
        require(gumroad_sales.watch(str(db),current[0],client,send)==0,'Restored sale replayed')
        require(len(sent)==before,'Restored sale sent another message')
        require(auto.run(str(db),products,current[0],client,send)==[],'Restored robot relisted existing packs')
        if live_shape:
            saved_db=root/'saved-replay.db';shutil.copy2(db,saved_db)
            before=len(sent)
            replay=[(text,start) for text in first_day_messages]+[(text,next_day) for text in sent[day_two_start:]]
            for _ in range(3):
                shutil.copy2(before_day,db)
                for text,moment in replay:
                    kind=('evening' if text.startswith('Ee roju em ayyindi') else
                          'morning' if text.startswith('Ee roju') else 'urgent')
                    message_diet.dispatch(text,lambda value:sent.append(value) or True,str(db),moment,kind)
            shutil.copy2(saved_db,db)
            require(len(sent)==before,'Stale failed-save replay repeated owner messages')
        result=dict(paid_listings=len(paid),free_listings=len(samples),pins=len(pins),sales=1,
                    encrypted_saved_sha=saved,restored=True,evening_lines=len(evening_card.splitlines()))
        result.update(live_shape=live_shape,buyerready=buyerready)
        if live_shape:result.update(approved=58,old_packs=10,new_built=2,day_one_free_samples=len(same_day_samples),
            channel_posts=len(public_posts),fallback=fallback_mode,stale_replay_messages=0)
    return result


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    result=rehearse()
    print('SELL REHEARSAL: '+json.dumps(result,sort_keys=True),flush=True)
    print('SELL REHEARSAL: PASS',flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
