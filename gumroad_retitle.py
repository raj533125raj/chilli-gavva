"""Copy-only repair of live robot listings, under the owner's autolist switch."""
import html
import contextvars
import re
from pathlib import Path
import sqlite3

import guardrails
import gumroad_autolist as auto
from gumroad_api import APIError
import title_tournament

RENDERED = contextvars.ContextVar("retitle_report_rows", default=None)


def live_products(client):
    products = client.list_products()
    if not isinstance(products,list) or any(not isinstance(row,dict) for row in products):
        raise APIError('Live listings chadavaledu; listing aagindi')
    return [p for p in products if p.get('published') in (True,'true') and not p.get('deleted')]


def connect(db_path=None):
    conn=guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS listing_retitles(product_id TEXT PRIMARY KEY, aid INTEGER, day TEXT, '
                 'old_title TEXT, new_title TEXT, description TEXT, url TEXT, state TEXT)')
    if 'reported' not in {row[1] for row in conn.execute('PRAGMA table_info(listing_retitles)')}:
        conn.execute('ALTER TABLE listing_retitles ADD COLUMN reported INTEGER NOT NULL DEFAULT 0')
    if 'again' not in {row[1] for row in conn.execute('PRAGMA table_info(listing_retitles)')}:   # S1-C-2
        conn.execute('ALTER TABLE listing_retitles ADD COLUMN again INTEGER NOT NULL DEFAULT 0')
    # S1-C-2: one receipt per rename with the whole old page text, so a rename can be undone word for word.
    conn.execute('CREATE TABLE IF NOT EXISTS listing_rename_receipts(id INTEGER PRIMARY KEY, product_id TEXT, aid INTEGER, '
                 'day TEXT, old_title TEXT, new_title TEXT, old_description TEXT, url TEXT, reason TEXT, state TEXT)')
    return conn


def shape_reasons(name):
    """S1-C-1: why a live name does not read like a person wrote it ([] = fine)."""
    import listing_truth
    return listing_truth.title_shape(str(name or ''))


def may_rename(conn, product, day):
    """A product is renamed once; once more on a later day only when its live name still fails the name check."""
    row = conn.execute('SELECT day,state,again FROM listing_retitles WHERE product_id=?', (str(product['id']),)).fetchone()
    return row is None or bool(row[1] == 'done' and not row[2] and str(row[0]) < day and shape_reasons(product.get('name')))


def fact_title(title, folder, taken):
    """The tournament title when the files back it and it passes the name check, else the true title made from the files."""
    import file_facts
    import listing_truth
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError):   # nothing to compare with: only the already gated tournament title may pass
        return title if title and not listing_truth.title_shape(title) else ''
    if title and all(title_overlap(title, other) < 0.8 for other in taken) and not (listing_truth.wrong_words(title, facts) or listing_truth.title_shape(title)
                      or listing_truth.topic_mismatch(title, facts)):
        return title
    return listing_truth.true_title(facts, taken)


def rename_receipts(db_path=None, limit=5):
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return []
    keys = ('product_id', 'day', 'old_title', 'new_title', 'old_description', 'url', 'reason')
    with connect(db_path) as conn:
        return [dict(zip(keys, row)) for row in conn.execute(
            f"SELECT {','.join(keys)} FROM listing_rename_receipts WHERE state='done' ORDER BY id DESC LIMIT ?", (limit,))]


def needs_retitle(product, live):
    import title_safety
    name=str(product.get('name') or '')
    # R1-F-1: a live name with a doubled word or a health condition word (ADHD ...) goes through this same guarded path.
    return bool(shape_reasons(name) or title_safety.doubled_words(name) or title_safety.condition_words(name)
                or re.search(r'(?i)organizing daily records|organizing job applications|\bwork spreadsheet\b',name)
                or sum(str(p.get('name','')).casefold()==name.casefold() for p in live)>1)


def title_mismatch(product, pack):
    """Reasons the live title does not tell what the pack's real files are ([] when it does)."""
    import title_truth
    try:
        return title_truth.truth_reasons(str(product.get('name') or ''), pack)
    except (OSError, ValueError):
        return []


def matching_aid(product, db_path):
    row=auto.one("SELECT aid FROM gumroad_attempts WHERE state='listed' AND product_id=? ORDER BY aid LIMIT 1",(str(product.get('id')),),db_path)
    if row is None:
        row=auto.one('SELECT approval_id FROM listed_packs WHERE store_url=?',(product.get('short_url') or product.get('url'),),db_path)
    return row[0] if row else None


def run(db_path=None, products_dir=None, now=None, client=None):
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    if client is None and not auto.configured_token():
        return []
    client=client or auto.Client(auto.configured_token())
    try:
        live=live_products(client)
    except APIError:
        return []
    products=auto.selltest.products_root(products_dir)
    day=auto.local_day(now)
    with __import__('listing_repairs').connect(db_path) as conn:
        pass
    changed=[]
    with connect(db_path) as conn:
        pending=conn.execute("SELECT product_id,new_title,description,url FROM listing_retitles WHERE state='reserved'").fetchall()
        for pid,title,description,url in pending:
            remote=next((p for p in live if str(p.get('id'))==pid),{})
            if remote.get('name')==title and remote.get('description')==description and (remote.get('short_url') or remote.get('url'))==url:
                conn.execute("UPDATE listing_retitles SET state='done' WHERE product_id=?",(pid,))
                conn.execute("UPDATE listing_rename_receipts SET state='done' WHERE product_id=? AND new_title=?",(pid,title))
            else:
                # A previous write may have succeeded. Do not spend another slot or issue it twice.
                return changed
    import money_count
    busy=money_count.busiest(db_path,now)   # Y6-G-1: the pages people open most come first
    with connect(db_path) as conn:
        today=__import__('listing_repairs').used_products(conn,day)
    for product in sorted(live,key=lambda p:(str(p.get('id')) not in today,money_count.turn(matching_aid(p,db_path),busy) if busy else 0)):
        aid=matching_aid(product,db_path)
        if aid is None:
            continue  # No checked local buyer files: changing promises would be unsafe.
        paths=sorted((products/'upload').glob(f'{aid}-*'))
        if len(paths)!=1:
            continue
        # CSB-1: also a live title that does not name the pack's real contents (#57 'Applicants Resume Bundle
        # Pack' for social media templates, #32 'Families Budget Spreadsheet Template' for a subscription tracker).
        if not needs_retitle(product,live) and not title_mismatch(product,paths[0]):
            continue
        with connect(db_path) as conn:
            used=__import__('listing_repairs').used_products(conn,day)
        if len(used)>=3 and str(product['id']) not in used:   # today's places are taken: no title contest for nothing
            continue
        try:
            pack=auto.listing_builder.build(paths[0],db_path,products)
            excluded=[p.get('name','') for p in live]
            result=title_tournament.run(pack.pack,pack.kind,aid,pack.name,db_path,now=now,excluded_titles=excluded)
            title=fact_title(result.get('A'),paths[0],[p.get('name','') for p in live if p is not product])
            if not title or title==product.get('name'):
                continue
            description='<p>'+html.escape(title)+'</p>\n'+pack.description
            url=product.get('short_url') or product.get('url')
            if not url:
                continue
            with connect(db_path) as conn:
                conn.execute('BEGIN IMMEDIATE')
                used=__import__('listing_repairs').used_products(conn,day)
                if len(used)>=3 and str(product['id']) not in used:   # Y6-G-1: name, file and pictures of one product are ONE of the three places
                    continue
                if not may_rename(conn,product,day):
                    continue
                conn.execute('INSERT INTO listing_retitles(product_id,aid,day,old_title,new_title,description,url,state) VALUES(?,?,?,?,?,?,?,?) '
                             'ON CONFLICT(product_id) DO UPDATE SET aid=excluded.aid, day=excluded.day, old_title=excluded.old_title, '
                             'new_title=excluded.new_title, description=excluded.description, url=excluded.url, state=excluded.state, '
                             'reported=0, again=1',
                             (str(product['id']),aid,day,product['name'],title,description,url,'reserved'))
                conn.execute('INSERT INTO listing_rename_receipts(product_id,aid,day,old_title,new_title,old_description,url,reason,state) '
                             'VALUES(?,?,?,?,?,?,?,?,?)',
                             (str(product['id']),aid,day,product['name'],title,str(product.get('description') or ''),url,
                              '; '.join(shape_reasons(product['name'])[:3]),'reserved'))
            if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
                break
            # Official update endpoint; copy fields only. Neither delete nor enable is called.
            client.update_product(str(product['id']),name=title,description=description)
            actual=client.get_product(str(product['id']))
            if actual.get('name')!=title or actual.get('description')!=description or (actual.get('short_url') or actual.get('url'))!=url or actual.get('published') not in (True,'true'):
                break
            with connect(db_path) as conn:
                conn.execute("UPDATE listing_retitles SET state='done' WHERE product_id=?",(str(product['id']),))
                conn.execute("UPDATE listing_rename_receipts SET state='done' WHERE product_id=? AND new_title=?",(str(product['id']),title))
            try:   # W6-C-1: bundles that hold this pack get their description queued for the guarded repair
                __import__('gumroad_bundles').queue_member_change(aid,db_path,now)
            except (OSError,ValueError,sqlite3.Error):
                pass
            with auto.connect(db_path) as conn:
                conn.execute('UPDATE gumroad_attempts SET title=? WHERE aid=?',(title,aid))
            product.update(name=title,description=description)
            changed.append(aid)
        except (APIError,OSError,ValueError,KeyError,sqlite3.Error):
            continue
    return changed


def evening_line(db_path=None,now=None):
    """Confirmed changes remain pending until an evening card really delivers them."""
    path=Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return ''
    with connect(db_path) as conn:
        rows=conn.execute("SELECT product_id FROM listing_retitles WHERE state='done' AND reported=0").fetchall()
    rendered=RENDERED.get()
    if rendered is not None:
        rendered.update(row[0] for row in rows)
    return f'{len(rows)} listings ki kotha title' if rows else ''


def mark_reported(product_ids,db_path=None):
    if not product_ids:
        return
    with connect(db_path) as conn:
        conn.executemany("UPDATE listing_retitles SET reported=1 WHERE product_id=? AND state='done'",[(pid,) for pid in product_ids])


def title_tokens(title):
    value=re.sub(r'(?i)organizing daily records|organizing job applications','',str(title))
    return set(re.findall(r'[a-z0-9]+',value.casefold()))


def title_overlap(left,right):
    a,b=title_tokens(left),title_tokens(right)
    return len(a & b)/max(len(a),len(b)) if a and b else 0


def require_unique(title,client,db_path=None,exclude_product=None,exclude_aid=None,live=None):
    """Fail closed if the live catalog cannot be checked before a publish. live: a catalog read moments ago."""
    titles=[p.get('name','') for p in (live_products(client) if live is None else live) if str(p.get('id'))!=str(exclude_product)]
    # Include this run's confirmed listings while the remote catalog catches up.
    titles += [row['title'] for aid,row in auto.records(db_path).items()
               if row['state']=='listed' and aid!=exclude_aid and row['product_id']!=exclude_product]
    if any(title_overlap(title,other)>=0.8 for other in titles):
        raise APIError('Title vere live listing laga undi; kotha specific title kavali')
