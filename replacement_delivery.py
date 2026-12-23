"""Deliver an existing gated replacement ZIP and record honest owner confirmation."""
import hashlib
import re
from pathlib import Path
from urllib.parse import urlsplit, quote
import gumroad_autolist as auto


def pending(aid, db):
    import pack_upgrade
    import live_rebuild
    with pack_upgrade.connect(db) as conn:
        upgraded = conn.execute("SELECT 1 FROM pack_upgrades WHERE aid=? AND state='upgraded'", (aid,)).fetchone()
    with live_rebuild.connect(db) as conn:
        rebuilt = conn.execute("SELECT 1 FROM live_rebuilds WHERE aid=? AND state='ready'", (aid,)).fetchone()
    return bool(upgraded or rebuilt)


def live(aid, db):
    import design_review
    return next((r for r in design_review.live_packs(db) if r[0] == aid), None)


def _pack(aid, folder, ctx):
    """The folder to send from: a richer pack that waits for the store first, else the ready pack."""
    import live_rebuild
    import tg_files
    products = tg_files._get_base_dirs(ctx)[0]
    return live_rebuild.staged(aid, products) or folder


def deliver(aid, folder, ctx):
    db = ctx.get('db_path')
    row = live(aid, db)
    if not row or not pending(aid, db):
        return None
    import tg_files
    path = Path(_pack(aid, folder, ctx))/'product.zip'
    if path.is_symlink() or not path.is_file() or not tg_files._is_safe_exported_path(path, ctx):
        return {'text': 'Kotha ZIP safe ga dorakaledu.\nNext: /files '+str(aid)}
    import file_upgrade
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if file_upgrade.confirmed(aid, digest, db):     # T1-H-3: the store already has this file: no upload steps any more
        return None
    size = path.stat().st_size
    if size > tg_files.MAX_ZIP_SIZE_BYTES:
        return {'text': 'Kotha ZIP Telegram size limit kanna peddadi; pampaledu.\nNext: /files '+str(aid)}
    slug = urlsplit(row[2]).path.rstrip('/').rsplit('/', 1)[-1]
    if not re.fullmatch(r'[A-Za-z0-9_-]+', slug):
        return {'text': 'Exact Product edit link confirm kaaledu.\nNext: /listed'}
    send = ctx.get('send_document')
    if not callable(send) or send(str(path), caption=f'Pack #{aid} kotha buyer ZIP') is False:
        return {'text': 'Kotha ZIP send avvaledu; row open ga undi.\nNext: /files '+str(aid)}
    auto.put('replacement_delivery_'+str(aid), dict(product_id=row[1], digest=digest, name=path.name, size=size), db)
    return {'text': f'Pack #{aid} kotha ZIP pampanu.\nhttps://gumroad.com/products/'+quote(slug, safe='')+'/edit\n1. Content tab nokkandi.\n2. Paata file replace chesi ee ZIP upload cheyandi.\n3. Save changes nokki, ikkada Done nokkandi.',
            'keyboard': {'inline_keyboard': [[{'text': 'Done', 'callback_data': f'Files done {aid} {digest[:12]}'}]]}}


def confirm(aid, version, ctx):
    db = ctx.get('db_path')
    saved = auto.get('replacement_delivery_'+str(aid), {}, db)
    row = live(aid, db)
    if not saved or not row or row[1] != saved.get('product_id') or saved.get('digest', '')[:12] != version:
        return {'text': 'Ee ZIP confirmation paatadi; current ZIP teesukondi.\nNext: /files '+str(aid)}
    import tg_files
    folder = _pack(aid, tg_files.find_ready_pack_dir(aid, ctx), ctx)
    path = Path(folder)/'product.zip' if folder else None
    if not path or path.is_symlink() or not tg_files._is_safe_exported_path(path, ctx) or hashlib.sha256(path.read_bytes()).hexdigest() != saved['digest']:
        return {'text': 'Kotha ZIP maarindi; current file malli teesukondi.\nNext: /files '+str(aid)}
    client = ctx.get('gumroad_client')
    if client is None:
        token = auto.configured_token()
        client = auto.Client(token) if token else None
    product = None
    if client is not None:
        try:
            product = client.get_product(row[1])
        except auto.APIError:
            return {'text': 'Gumroad API check avvaledu; row open ga undi.\nNext: /files '+str(aid)}
    files = product.get('files') if isinstance(product, dict) else None
    checked = False
    if isinstance(files, list) and files and all(isinstance(f, dict) and 'name' in f and 'size' in f for f in files):
        checked = any(f['name'] == saved['name'] and f['size'] == saved['size'] for f in files)
        if not checked:
            return {'text': 'Gumroad file name/size match kaaledu; row open ga undi.\nNext: /files '+str(aid)}
    import owner_todo
    import live_rebuild
    owner_todo.mark_done('upgrade', aid, db, ctx.get('now'))
    with live_rebuild.connect(db) as conn:
        conn.execute("UPDATE live_rebuilds SET reported=1 WHERE aid=? AND state='ready'", (aid,))
    auto.put('replacement_confirmed_'+str(aid), dict(digest=saved['digest'], checked=checked), db)
    live_rebuild.adopt(aid, tg_files._get_base_dirs(ctx)[0])
    detail = 'API lo file name/size match ayyayi; file bytes check cheyalenu.' if checked else 'API file details ivvaledu; meeru Done annaru ani close chesanu, file verify cheyalenu.'
    return {'text': detail+'\nNext: /todo'}
