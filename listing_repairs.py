"""Durable, at-most-three-product maintenance through the guarded Gumroad client."""
import contextvars
import hashlib
import html
import json
from pathlib import Path
import sqlite3

import guardrails
import gumroad_autolist as auto
from gumroad_api import APIError
import listing_audit as audit

RENDERED = contextvars.ContextVar("shop_report_rows", default=None)


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS listing_repairs '
                 '(key TEXT PRIMARY KEY, product_id TEXT, day TEXT, state TEXT, expected TEXT)')
    if 'reported' not in {row[1] for row in conn.execute('PRAGMA table_info(listing_repairs)')}:
        conn.execute('ALTER TABLE listing_repairs ADD COLUMN reported INTEGER NOT NULL DEFAULT 0')
    return conn


def used_products(conn, day):
    used = {r[0] for r in conn.execute('SELECT product_id FROM listing_repairs WHERE day=?', (day,))}
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_retitles'").fetchone():
        used.update(r[0] for r in conn.execute('SELECT product_id FROM listing_retitles WHERE day=?', (day,)))
    return used


def allowed(db_path):
    return auto.enabled(db_path) and guardrails.automation_allowed(db_path)


def sample_url(aid, db_path):
    with auto.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test_sample_links'").fetchone():
            return ''
        row = conn.execute('SELECT url FROM sell_test_sample_links WHERE approval_id=?', (aid,)).fetchone()
    from gumroad_api import https_url
    return row[0] if row and https_url(row[0]) else ''


def image_paths(pack):
    """Use the checked kit's actual cover and previews; never fabricate preview pages."""
    from PIL import Image
    folder = Path(pack)
    paths = [folder/'cover.png'] + [next((folder/name for name in (f'preview-{i}.png',f'preview_{i}.png') if (folder/name).is_file()), folder/f'preview-{i}.png') for i in range(1,4)]
    for p in paths:
        if p.is_symlink() or not p.is_file():
            raise ValueError('Real preview image missing')
        with Image.open(p) as image:
            image.verify()
    return paths


def repair_plan(product, pack, db_path, client=None, catalog=None):
    checks = audit.audit_product(product, pack.pack)['checks']
    fields, images = {}, []
    if not checks['title']:
        fields['name'] = pack.name
    description = str(product.get('description') or '')
    if any(not checks[key] for key in audit.SECTIONS):
        description += '\n' + pack.description
    if not checks['sample']:
        link = sample_url(pack.aid, db_path)
        if link:
            description += '<p><a href="' + html.escape(link, quote=True) + '">Free sample</a></p>'
    if description != str(product.get('description') or ''):
        fields['description'] = description
    if not checks['tags']:
        fields['tags'] = audit.clean_tags(list(product.get('tags') or []) + list(pack.tags))
    if not checks['cover'] or not checks['previews']:
        paths = image_paths(pack.pack)
        count = len(audit.image_urls(product))
        images = paths if not count else paths[1:1 + max(0, 4-count)]
    thumb = None
    if not checks['thumbnail']:
        # Derive the thumbnail from the verified real cover; keep it outside buyer files.
        thumb = Path(pack.pack)/'cover.png'
    if client is not None and catalog is not None:
        import listing_discovery
        try:
            fields.update(listing_discovery.fields(product, pack, client, rows=catalog))
        except (APIError, AttributeError, TypeError, ValueError):
            pass  # Catalog outage leaves the category gap for the next guarded run.
    return fields, images, thumb


def repairable(product, folder, db_path, catalog=None):
    """Cheap evidence first; re-run full gates only for a change we can actually make."""
    checks = audit.audit_product(product,folder)['checks']
    if any(not ok for key,ok in checks.items() if key not in ('sample','price')):
        return True
    if catalog is not None:
        from types import SimpleNamespace
        import listing_discovery
        try:
            profile = json.loads((folder/auto.listing_builder.PROFILE).read_text())
        except (OSError,ValueError):
            profile = {}
        profile = profile if isinstance(profile,dict) else {}
        subject = SimpleNamespace(pack=folder,taxonomy_id=profile.get('taxonomy_id',''))
        if listing_discovery.category_fields(product,subject,catalog):
            return True
    aid = int(folder.name.split('-',1)[0])
    return (not checks['sample'] and bool(sample_url(aid,db_path))
            or not product.get('taxonomy_id') or not product.get('category'))


def invariant(product):
    result = {key: product.get(key) for key in ('id', 'short_url', 'url', 'price', 'currency', 'published')}
    result['files'] = [{k: f.get(k) for k in ('id','name','size','filetype')} for f in product.get('files') or []]
    return result


def run(db_path=None, products_dir=None, now=None, client=None):
    if not allowed(db_path) or (client is None and not auto.configured_token()):
        return []
    client = client or auto.Client(auto.configured_token())
    import gumroad_retitle
    import tempfile
    try:
        live = gumroad_retitle.live_products(client)
        details = [client.get_product(str(p['id'])) for p in live]
        # An ambiguous write is never blindly repeated, including after a process restart.
        with connect(db_path) as conn:
            pending = conn.execute("SELECT key,product_id,expected FROM listing_repairs WHERE state='reserved'").fetchall()
            for key, pid, value in pending:
                expected = json.loads(value)
                actual = next((p for p in details if str(p['id']) == pid), {})
                if invariant(actual) == expected['before'] and all(actual.get(k) == v for k,v in expected['fields'].items()) and len(audit.image_urls(actual)) >= expected['covers'] and (not expected['thumbnail'] or actual.get('thumbnail_url')):
                    conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
                else:
                    return []
        import listing_discovery
        try:
            catalog = listing_discovery.categories(client)
        except (APIError,AttributeError,TypeError,ValueError):
            catalog = None
        changed = []
        for product in details:
            if product.get('published') not in (True, 'true') or product.get('deleted'):
                continue
            folder = audit.local_pack(product, db_path, auto.selltest.products_root(products_dir))
            if folder is None:
                continue
            try:
                with connect(db_path) as conn:
                    used = used_products(conn,auto.local_day(now))
                if str(product['id']) not in used and len(used)>=3:
                    continue
                if not repairable(product,folder,db_path,catalog):
                    continue
                pack = auto.listing_builder.build(folder, db_path, products_dir)
                fields, images, thumb = repair_plan(product, pack, db_path, client, catalog)
                if not fields and not images and thumb is None:
                    continue
                if fields.get('name'):
                    gumroad_retitle.require_unique(fields['name'], client, db_path, exclude_product=product['id'], exclude_aid=pack.aid)
                expected = dict(before=invariant(product), fields=fields,
                                covers=len(audit.image_urls(product))+len(images), thumbnail=bool(thumb))
                key = str(product['id']) + ':' + hashlib.sha256(json.dumps(expected,sort_keys=True).encode()).hexdigest()
                with connect(db_path) as conn:
                    conn.execute('BEGIN IMMEDIATE')
                    used = used_products(conn, auto.local_day(now))
                    if str(product['id']) not in used and len(used) >= 3:
                        break
                    if conn.execute('SELECT 1 FROM listing_repairs WHERE key=?', (key,)).fetchone():
                        continue
                    conn.execute('INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)',
                                 (key,str(product['id']),auto.local_day(now),'reserved',json.dumps(expected)))
                def check_switch():
                    if not allowed(db_path):
                        raise APIError('Autolist OFF leda robot pause ayyindi')
                check_switch()
                if fields:
                    client.update_listing(str(product['id']), **fields)
                for image in images:
                    check_switch()
                    client.upload_image(str(product['id']), image)
                if thumb:
                    from PIL import Image, ImageOps
                    with tempfile.TemporaryDirectory() as tmp:
                        target = Path(tmp)/'thumbnail.jpg'
                        with Image.open(thumb) as image:
                            ImageOps.fit(image.convert('RGB'), (600,600)).save(target, quality=90)
                        check_switch()
                        client.upload_image(str(product['id']), target, thumbnail=True)
                actual = client.get_product(str(product['id']))
                if invariant(actual) != invariant(product) or any(actual.get(k) != v for k,v in fields.items()) or len(audit.image_urls(actual)) < expected['covers'] or (thumb and not actual.get('thumbnail_url')):
                    break
                with connect(db_path) as conn:
                    conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
                changed.append(str(product['id']))
                product.update(actual)
            except (APIError, OSError, ValueError, KeyError, sqlite3.Error, ImportError):
                break
        # Snapshot only counts actually read and confirmed. No hardcoded live product count.
        rows = [audit.audit_product(p, audit.local_pack(p, db_path, auto.selltest.products_root(products_dir))) for p in details]
        auto.put('shop_check', dict(total=len(rows),ready=sum(r['ready'] for r in rows),day=auto.local_day(now)), db_path)
        return changed
    except (APIError, OSError, ValueError, KeyError, sqlite3.Error):
        return []


def evening_line(db_path=None, now=None):
    facts = auto.get('shop_check', {}, db_path)
    day = auto.local_day(now)
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return ''
    with connect(db_path) as conn:
        rows = conn.execute("SELECT key,day FROM listing_repairs WHERE state='done' AND reported=0").fetchall()
        fixed = conn.execute("SELECT COUNT(DISTINCT product_id) FROM listing_repairs WHERE state='done' AND day=?", (day,)).fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM listing_repairs WHERE state='reserved'").fetchone()[0]
    if facts.get('day') != day and not rows and not pending:
        return ''
    rendered = RENDERED.get()
    if rendered is not None:
        rendered.update(key for key,stamp in rows)
    line = (f"Shop check: {facts['ready']}/{facts['total']} ready, {fixed} ee roju sari chesanu"
            if facts.get('day') == day else 'Shop check: paata check' + (f'; {fixed} ee roju sari chesanu' if fixed else ''))
    older = len({key for key,stamp in rows if stamp != day})
    if older:
        line += f'; {older} paata updates sari ayyayi'
    if pending:
        line += f'; {pending} update confirm kaaledu'
    return line


def mark_reported(keys, db_path=None):
    if not keys:
        return
    with connect(db_path) as conn:
        conn.executemany("UPDATE listing_repairs SET reported=1 WHERE key=? AND state='done'", [(key,) for key in keys])
