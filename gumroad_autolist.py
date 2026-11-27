"""Guarded owner-authorized Gumroad automation; durable state lives in the private DB."""
import argparse
from contextlib import contextmanager
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import hashlib
import zipfile

import guardrails
from gumroad_api import APIError, Client
import listing_builder
import selltest

ROOT = Path(__file__).resolve().parent


def configured_token():
    value = os.environ.get('GUMROAD_ACCESS_TOKEN', '').strip()
    if value:
        return value
    try:
        config = json.loads((ROOT/'config.json').read_text())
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
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def get(key, default=None, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute('SELECT value FROM gumroad_settings WHERE key=?', (key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO gumroad_settings VALUES(?,?)', (key, json.dumps(value)))


def report(text, send=None):
    if send is None:
        import notify
        send = notify.send
    send(text)
    return text


def choices(db_path=None, products_dir=None, now=None):
    products = selltest.products_root(products_dir)
    ready = []
    for pack in selltest.candidates(db_path, products, now):
        try:
            ready.append(listing_builder.build(products/'upload'/pack['folder'], db_path, products))
        except (OSError, ValueError, KeyError, RuntimeError, sqlite3.Error, zipfile.BadZipFile):
            continue
    return ready


def probe(db_path=None, products_dir=None, now=None, client=None, send=None):
    client = client or Client(configured_token())
    # A new probe never arms automatic publishing. Owner must explicitly turn it on.
    put('enabled', False, db_path)
    product_id = None
    ok = False
    keys = []
    try:
        client.check_token()
        pending = get('probe_cleanup', None, db_path)
        if pending:
            client.delete(pending)
            put('probe_cleanup', None, db_path)
        packs = choices(db_path, products_dir, now)
        if not packs:
            raise APIError('SELLABLE Pack leda private listing profile ledu; /ready chudandi')
        pack = min(packs, key=lambda p: (p.zip_path.stat().st_size, p.aid))
        file_url = client.upload_file(pack.zip_path)
        product = client.create_product(**pack.create_args(file_url))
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
                reason = 'Probe draft cleanup kaaledu; Store drafts chusi probe malli run cheyandi'
                ok = False
    stamp = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    put('probe', {'ok': ok, 'reason': reason, 'at': stamp, 'product_keys': keys}, db_path)
    report(reason + '\nNext: ' + ('/autolist on' if ok else 'Gumroad setup sari chesi probe malli run cheyandi.'), send)
    return ok


def enabled(db_path=None):
    return get('enabled', False, db_path) is True and get('probe', {}, db_path).get('ok') is True


def local_day(now=None):
    import post_planner
    return post_planner.owner_today(now).isoformat()


def records(db_path=None):
    with connect(db_path) as conn:
        return {row[0]: dict(zip(('aid','tries','day','state','product_id','url','kind','title'), row))
                for row in conn.execute('SELECT aid,tries,day,state,product_id,url,kind,title FROM gumroad_attempts')}


def listed_today(db_path=None, now=None):
    day = local_day(now)
    return sum(row['state'] == 'listed' and row['day'] == day for row in records(db_path).values())


def available(db_path=None, products_dir=None, now=None):
    import tg_listed
    listed = set(tg_listed.listed_ids(db_path))
    rows = records(db_path)
    # Prefer niches with fewer historical robot listings, then rotate within this run.
    counts = {}
    for row in rows.values():
        if row['state'] in ('listed','disabled'):
            counts[row['kind']] = counts.get(row['kind'], 0) + 1
    packs = [p for p in choices(db_path,products_dir,now) if p.aid not in listed and
             (p.aid not in rows or rows[p.aid]['state'] == 'failed' and rows[p.aid]['tries'] < 2 and rows[p.aid]['day'] < local_day(now))]
    return sorted(packs, key=lambda p: (counts.get(p.kind,0),p.aid))


def final_buyer_check(pack, url, db_path=None, products_dir=None):
    import free_sample
    import buyer_check
    products = selltest.products_root(products_dir)
    free_sample.build(pack.aid,products,db_path,member_spec={'id':pack.aid,'folder':pack.pack.name,
                      'title':pack.name,'format':pack.kind},paid_url=url)
    result = buyer_check.prepare(pack.pack,pack.kind,pack.aid,db_path,products,paid_url=url)
    if result['after']['score'] != 100 or not all(result['after']['checks'].values()):
        raise APIError('Buyer check full pass kaaledu; /buyercheck chudandi')


def run(db_path=None, products_dir=None, now=None, client=None, send=None, only_id=None):
    import tg_listed
    if not enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    client = client or Client(configured_token())
    day = local_day(now)
    results, niches = [], set()
    while enabled(db_path):
        packs = available(db_path,products_dir,now)
        packs.sort(key=lambda p: (p.kind in niches,))
        if only_id is not None:
            packs = [p for p in packs if p.aid == only_id]
        if not packs:
            break
        pack = packs[0]
        with connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            # Persist a reservation before network calls; a crash can never reuse it.
            if conn.execute('SELECT COUNT(*) FROM gumroad_daily WHERE day=?',(day,)).fetchone()[0] >= 2:
                break
            prior = conn.execute('SELECT tries,day,state,product_id FROM gumroad_attempts WHERE aid=?',(pack.aid,)).fetchone()
            if prior and (prior[0] >= 2 or prior[1] >= day or prior[2] != 'failed'):
                break
            if conn.execute("SELECT 1 FROM gumroad_attempts WHERE state IN ('working','uncertain')").fetchone():
                break
            conn.execute('INSERT INTO gumroad_daily VALUES(?,?)',(day,pack.aid))
            conn.execute('INSERT OR REPLACE INTO gumroad_attempts VALUES(?,?,?,?,?,?,?,?)',
                         (pack.aid,(prior[0] if prior else 0)+1,day,'working',prior[3] if prior else None,None,pack.kind,pack.name))
        product_id = prior[3] if prior else None
        uncertain = False
        try:
            digest = hashlib.sha256(pack.zip_path.read_bytes()).digest()
            if product_id:
                if get(f'upload_digest_{pack.aid}',None,db_path) != digest.hex():
                    raise APIError('Uploaded Pack maarindi; Store draft owner chudandi')
                product = client.get_product(product_id)
            else:
                file_url = client.upload_file(pack.zip_path)
                put(f'upload_digest_{pack.aid}',digest.hex(),db_path)
                uncertain = True
                product = client.create_product(**pack.create_args(file_url))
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
            else:
                report(f'Pack #{pack.aid}: Public cover URL ledu; Store lo cover pettandi.\nNext: /autolist status',send)
            fresh = listing_builder.build(pack.pack,db_path,products_dir)
            if fresh != pack or hashlib.sha256(pack.zip_path.read_bytes()).digest() != digest:
                raise APIError('Pack maarindi; malli check cheyali')
            final_buyer_check(pack,url,db_path,products_dir)
            if not enabled(db_path) or not guardrails.automation_allowed(db_path):
                raise APIError('Autolist OFF leda robot pause ayyindi')
            client.enable(product_id)
            saved = tg_listed.set_listed(pack.aid,url,db_path,now)
            if not saved['ok']:
                raise APIError('Listed record save kaaledu; /doctor chudandi')
            selltest.start_listed(pack.aid,db_path,products_dir,now)
            with connect(db_path) as conn:
                conn.execute("UPDATE gumroad_attempts SET state='listed',url=? WHERE aid=?",(url,pack.aid))
            results.append(pack.aid);niches.add(pack.kind)
            report(f'Gumroad lo pettanu ✅ {pack.name}\n{url}\nUndo: /unlist {pack.aid}\nNext: /autolist status',send)
        except (APIError, OSError, ValueError, RuntimeError, sqlite3.Error, zipfile.BadZipFile) as exc:
            safe = exc.reason if isinstance(exc,APIError) else 'Pack check fail ayindi; /ready chudandi'
            state = 'uncertain' if uncertain else 'failed'
            if product_id:
                try:
                    client.disable(product_id)
                    tg_listed.remove_listed(pack.aid,db_path)
                except (APIError, sqlite3.Error):
                    state = 'uncertain'
                    safe = 'Draft disable confirm kaaledu; Store owner chudandi'
            with connect(db_path) as conn:
                conn.execute('UPDATE gumroad_attempts SET state=? WHERE aid=?',(state,pack.aid))
            if state == 'uncertain' or isinstance(exc,APIError) and exc.status in (401,403,404):
                put('enabled',False,db_path)
                put('probe',{'ok':False,'reason':safe},db_path)
            report(f'Pack #{pack.aid}: {safe}\nNext: /autolist status',send)
        if only_id is not None:
            break
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['probe','run'])
    parser.add_argument('--db')
    parser.add_argument('--products')
    args = parser.parse_args(argv)
    if args.action == 'probe':
        return 0 if probe(args.db, args.products) else 1
    run(args.db,args.products)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
