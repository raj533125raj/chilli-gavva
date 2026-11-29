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
        payload=json.loads(request.data) if request.data and method!='PUT' else {}
        result={'success':True}
        if url.hostname=='storage.example.com':
            require(request.get_header('Authorization') is None,'Storage got private API credentials')
            require(request.data.startswith(b'PK'),'Upload is not the real buyer ZIP')
            self.uploads.append(bytes(request.data))
        elif url.hostname=='api.gumroad.com':
            require(request.get_header('Authorization')=='Bearer fixture-gumroad','Gumroad token missing')
            if path=='/v2/user':result['user']={'id':'owner'}
            elif path=='/v2/files/presign':
                result.update(upload_id='upload',key='key',parts=[{'part_number':1,'presigned_url':'https://storage.example.com/zip'}])
            elif path=='/v2/files/complete':result['file_url']='https://files.example.com/zip'
            elif path=='/v2/products' and method=='POST':
                require(payload['published']=='false','Create must remain unpublished')
                pid='product-'+str(len(self.calls))
                self.products[pid]=dict(payload,id=pid,published=False,url='https://gumroad.com/l/'+pid)
                result['product']=self.products[pid]
            elif path=='/v2/sales':result['sales']=self.sales
            elif path.startswith('/v2/products/'):
                pid=path.split('/')[3]
                require(pid in self.products,'Unknown product')
                if path.endswith('/enable'):self.products[pid]['published']=True
                elif path.endswith('/disable'):self.products[pid]['published']=False
                elif method=='DELETE':self.deleted.append(pid);del self.products[pid]
                elif method=='GET':result['product']=self.products[pid]
                else:raise AssertionError('Unexpected product operation')
            else:raise AssertionError('Unexpected Gumroad endpoint')
        elif url.hostname=='api.pinterest.com':
            if path=='/v5/boards' and method=='GET':result={'items':[]}
            elif path=='/v5/boards' and method=='POST':result={'id':'board-fixture'}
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


def rehearse():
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
    world=OfflineAPI();sent=[]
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
        for aid,kind in ((51,'sheets'),(52,'resume')):
            spec=spec_for(kind)
            with guardrails.connect(str(db)) as conn:
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,'public_draft',?,?,'approved')",
                             (aid,start.isoformat(),spec.get('name',kind),json.dumps(spec)))
            folder=builder.build_product(spec,aid,out_dir=str(products))
            builder._record(str(db),aid,'built',folder)
            verdict=builder.truth_check_folder(aid,folder,db_path=str(db),out_dir=str(products),notify_fn=send)
            require(verdict['verdict']=='ready','Buyer pack did not pass the real gates')
            (products/'upload'/folder/listing_builder.PROFILE).write_text(json.dumps({'price_cents':int('2'+'00')}))
        with patch.dict(os.environ,{'GUMROAD_ACCESS_TOKEN':''}):
            require(not auto.maybe_start(str(db),products,start,send=send),'Token-free robot enabled itself')
        client=gumroad_api.Client('fixture-gumroad',opener=world.open)
        with patch.dict(os.environ,{'GUMROAD_ACCESS_TOKEN':'fixture-gumroad'}):
            require(auto.maybe_start(str(db),products,start,client,send),'Token probe did not arm automatic listings')
        require(len(world.deleted)==1,'Unpublished probe was not deleted')
        require(auto.enabled(str(db)),'Autolist is not ON')
        paid=auto.run(str(db),products,start,client,send)
        require(set(paid)=={51,52},'First day did not list two actual paid packs')
        require(auto.run(str(db),products,start,client,send)==[],'Daily cap allowed a third listing')
        require(auto.listed_today(str(db),start)==2,'First-day ledger lost the two listings')
        # Next day uses the same two slots for actual three-page free samples.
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
        pid=auto.records(str(db))[51]['product_id']
        world.sales=[{'id':'sale-rehearsal','product_id':pid,'created_at':next_day.isoformat()}]
        require(gumroad_sales.watch(str(db),next_day,client,send)==1,'Sale did not reach the private ledger')
        require(sum(t.startswith('Sale vachindi') for t in sent)==1,'Sale did not send one immediate owner receipt')
        evening=next_day.replace(hour=14);current[0]=evening
        require(message_diet.scheduled(send,str(db),evening),'Evening card did not reach Telegram')
        require('Sales 1' in sent[-1],'Evening card does not contain the real sale count')
        saved=save_restore(root,db,products,secrets.token_urlsafe(32))
        current[0]=next_day+dt.timedelta(days=1)
        require(auto.listed_today(str(db),start)==2 and auto.listed_today(str(db),next_day)==2,'Saved listing numbers lost')
        require(sum(row['sales'] for row in gumroad_sales.counts(str(db)))==1,'Saved sale number lost')
        before=len(sent)
        require(gumroad_sales.watch(str(db),current[0],client,send)==0,'Restored sale replayed')
        require(len(sent)==before,'Restored sale sent another message')
        require(auto.run(str(db),products,current[0],client,send)==[],'Restored robot relisted existing packs')
        result=dict(paid_listings=len(paid),free_listings=len(samples),pins=len(pins),sales=1,
                    encrypted_saved_sha=saved,restored=True,evening_lines=len(sent[-1].splitlines()))
    return result


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    result=rehearse()
    print('SELL REHEARSAL: '+json.dumps(result,sort_keys=True),flush=True)
    print('SELL REHEARSAL: PASS',flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
