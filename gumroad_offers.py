"""Private, one-time launch offers with server-enforced seven-day validity."""
import datetime as dt
import json
from pathlib import Path
import sqlite3
import gumroad_autolist as auto
from gumroad_api import APIError, Client
import listing_builder
import tg_listed


def moment(value):
    stamp=dt.datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if stamp.tzinfo is None:raise ValueError('UTC offset required')
    return stamp.astimezone(dt.timezone.utc)


def schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_launch_offers (aid INTEGER PRIMARY KEY, '
                 'product_id TEXT, name TEXT, start TEXT, expires TEXT, offer_id TEXT, state TEXT)')


def sync(db_path=None, products_dir=None, now=None, client=None, send=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):return []
    if client is None and not auto.configured_token():return []
    client=client or Client(auto.configured_token())
    receipts={r['id']:r for r in tg_listed.all_listed(db_path)}
    attempts=auto.records(db_path);done=[]
    for pack in auto.choices(db_path,products_dir,now):
        row=attempts.get(pack.aid)
        if pack.sample_parent or pack.price<=0 or not row or row['state']!='listed' or pack.aid not in receipts:continue
        try:
            profile=json.loads((pack.pack/listing_builder.PROFILE).read_text())
            percent=profile.get('launch_percent_off')
            if type(percent) is not int or not 1<=percent<100:continue
            start=moment(receipts[pack.aid]['listed_ts']);expires=start+dt.timedelta(days=7)
            name='launch'+str(pack.aid)
            with auto.connect(db_path) as conn:
                schema(conn)
                saved=conn.execute('SELECT start,expires,offer_id,state FROM gumroad_launch_offers WHERE aid=?',(pack.aid,)).fetchone()
                if saved:
                    start,expires=moment(saved[0]),moment(saved[1])
                    if saved[3] in ('active','expired'):continue
                if now>=expires:continue
                if not saved:
                    conn.execute('INSERT INTO gumroad_launch_offers VALUES(?,?,?,?,?,NULL,?)',
                                 (pack.aid,row['product_id'],name,start.isoformat(),expires.isoformat(),'working'))
            codes=client.list_offer_codes(row['product_id'])
            if not isinstance(codes,list):raise APIError('Offer codes response sari ledu')
            code=next((c for c in codes if isinstance(c,dict) and c.get('name',c.get('code'))==name),None)
            if code is None:
                if saved:
                    # A previous ambiguous POST must never be repeated automatically.
                    continue
                if not auto.enabled(db_path) or not auto.guardrails.automation_allowed(db_path):break
                code=client.create_offer_code(row['product_id'],name,percent,start.isoformat(),expires.isoformat())
            try:
                valid=(isinstance(code,dict) and code.get('id') and code.get('percent_off')==percent
                       and code.get('universal') in (False,'false')
                       and moment(code.get('valid_at'))==start and moment(code.get('expires_at'))==expires)
            except (ValueError,TypeError):
                valid=False
            if not valid:
                if isinstance(code,dict) and code.get('id'):client.delete_offer_code(row['product_id'],code['id'])
                raise APIError('Seven-day launch offer confirm kaaledu')
            with auto.connect(db_path) as conn:
                conn.execute("UPDATE gumroad_launch_offers SET offer_id=?,state='active' WHERE aid=?",(code['id'],pack.aid))
                auto.notice(conn,'launch:'+str(pack.aid),f'Pack #{pack.aid}: launch offer ready; 7 rojulu Store lo untundi.\nNext: /autolist status')
            done.append(pack.aid)
        except (APIError,OSError,ValueError,TypeError,sqlite3.Error):
            # No amount or API payload enters owner/public copy; server expiry is mandatory.
            with auto.connect(db_path) as conn:
                schema(conn)
                auto.notice(conn,'launch-check:'+str(pack.aid),f'Pack #{pack.aid}: launch offer confirm kaaledu; Store lo check cheyandi.\nNext: /autolist status')
    auto.flush_notices(db_path,send)
    return done


def active(aid, db_path=None, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    path=Path(db_path or auto.guardrails.DB_PATH)
    if not path.is_file():return None
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_launch_offers'").fetchone():return None
        row=conn.execute("SELECT name,start,expires FROM gumroad_launch_offers WHERE aid=? AND state='active'",(int(aid),)).fetchone()
    if row and moment(row[1])<=now<moment(row[2]):return row[0]
    return None


def mention(aid, db_path=None, now=None):
    import newyear_offer   # T5-I-1: while the one shop code runs, buyers see only that code
    shop=newyear_offer.mention(db_path,now)
    if shop:return shop
    code=active(aid,db_path,now)
    return 'Launch offer: use code '+code+' on the full version page.' if code else ''
