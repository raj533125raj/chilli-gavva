"""file_upgrade.py - T1-H: a better, checked ZIP reaches a live product by itself.

run() is called once a day by gumroad_autolist (DAILY_PLUGS). It takes packs whose rebuilt ZIP is ready
(live_rebuild / pack_upgrade), checks the new files again, replaces the one file of the same product and keeps a receipt.

Rules
  * the owner's switch /autofiles is OFF until the owner turns it on; /autolist and the robot pause count too;
  * at most 3 changed products a day in the shared ledger (listing_repairs.used_products), a product already changed
    today first;
  * only the file changes: name, text, price, link and "published" are compared before and after;
  * never the owner's own product, never a product with more than one file (the write replaces the whole list);
  * a lost answer is never repeated: the product is only read again later (settle).
"""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import zipfile

import gumroad_autolist as auto
from gumroad_api import APIError, has_file
import listing_repairs

SWITCH = 'autofiles'                    # None = never asked, True, False
STUCK = 'autofiles_bundles_stuck'       # {bundle number: why it could not be made again today}
OWNER_CODES = ('lbfcae',)               # the owner's own product: the robot never touches it
FILE_NAME = 'product.zip'
MAX_PER_DAY = 3
MAX_TRIES = 3
WAIT_HOURS = 6


def connect(db_path=None):
    conn = listing_repairs.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS file_upgrades (aid INTEGER, product_id TEXT, old_hash TEXT, new_hash TEXT, '
                 'old_size INTEGER, new_size INTEGER, old_file TEXT, day TEXT, stamp TEXT, state TEXT, reason TEXT, '
                 'tries INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(aid, new_hash))')
    return conn


def enabled(db_path=None):
    return auto.get(SWITCH, None, db_path) is True


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def receipts(db_path=None):
    with connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute('SELECT * FROM file_upgrades ORDER BY stamp, aid')]


def confirmed(aid, new_hash, db_path=None):
    """True when the store already has exactly this ZIP: replaced by the robot, or by the owner's own hands."""
    if (auto.get(f'replacement_confirmed_{int(aid)}', {}, db_path) or {}).get('digest') == new_hash:
        return True
    with connect(db_path) as conn:
        return bool(conn.execute("SELECT 1 FROM file_upgrades WHERE aid=? AND new_hash=? AND state='done'",
                                 (int(aid), new_hash)).fetchone())


def waiting(db_path=None, products_dir=None):
    """[(aid, product_id, url, pack folder, hash)] of live packs whose checked new ZIP is not on the store yet."""
    import design_review
    import live_rebuild
    import replacement_delivery
    out = []
    for aid, product_id, url in design_review.live_packs(db_path):
        if not replacement_delivery.pending(aid, db_path):
            continue
        folder = live_rebuild.staged(aid, auto.selltest.products_root(products_dir)) or _upload_folder(aid, products_dir)
        if folder is None:
            continue
        new_hash = digest(folder / FILE_NAME)
        if not confirmed(aid, new_hash, db_path):
            out.append((aid, product_id, url, folder, new_hash))
    return out


def refresh_bundles(db_path=None, products_dir=None):
    """T1-I: a listed bundle holds copies of its members. When a member's new files are on the store, the bundle ZIP is
    made again from the members' current files and waits in new-files/ like any other pack. Returns the bundle numbers."""
    import gumroad_bundles
    import live_rebuild
    import shutil
    root, ready, stuck = auto.selltest.products_root(products_dir), [], {}
    listed = {aid for aid, row in auto.records(db_path).items() if row['state'] == 'listed'}
    busy = {p[0] for p in waiting(db_path, products_dir)}
    fresh = {r['aid'] for r in receipts(db_path) if r['state'] == 'done'}
    for row in gumroad_bundles.rows(db_path):
        aid, members = row['aid'], set(row['members'])
        if aid not in listed or not members & fresh or members & busy or aid in busy:
            continue                                  # members first: every one of them must be settled
        if any(live_rebuild.due(m, db_path, root) for m in members):
            continue                                  # one upload of the bundle, after its last member
        key = f'bundle_files_{aid}'
        parts = [_upload_folder(m, products_dir) for m in sorted(members)]
        if any(part is None for part in parts):
            stuck[str(aid)] = 'a member has no files here'
            continue
        now_inside = [digest(part / FILE_NAME) for part in parts]
        if auto.get(key, None, db_path) == now_inside:
            continue
        try:
            pack = gumroad_bundles.rebuild(aid, db_path, products_dir)
        except (OSError, ValueError, RuntimeError, KeyError, StopIteration, zipfile.BadZipFile) as exc:
            stuck[str(aid)] = str(exc)[:120] or type(exc).__name__      # tomorrow again; /autofiles status names it
            continue
        target = root / live_rebuild.NEW_FILES / str(aid) / 'upload' / f'{aid}-{row["buyer"]}-bundle'
        target.mkdir(parents=True, exist_ok=True)
        for name in (FILE_NAME, 'listing.txt', 'cover.png'):
            shutil.copy2(Path(pack.pack) / name, target / name)
        with live_rebuild.connect(db_path) as conn:
            conn.execute("INSERT OR REPLACE INTO live_rebuilds(aid,revision,day,state,reason) VALUES(?,?,?,'ready','bundle')",
                         (aid, 'bundle:' + hashlib.sha256(''.join(now_inside).encode()).hexdigest()[:12], ''))
        auto.put(key, now_inside, db_path)
        ready.append(aid)
    auto.put(STUCK, stuck, db_path)
    return ready


def bundle_problems(aid, folder, db_path=None, products_dir=None):
    """A bundle is right when it holds exactly its members' current files."""
    import gumroad_bundles
    import types
    row = next((r for r in gumroad_bundles.rows(db_path) if r['aid'] == aid), None)
    if row is None:
        return ['bundle record is missing']
    members = tuple(row['members'])
    pack = types.SimpleNamespace(aid=aid, bundle_members=members, zip_path=Path(folder) / FILE_NAME, price=1)
    try:
        gumroad_bundles.check(pack, db_path, products_dir)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        return [str(exc)[:120] or 'bundle cannot be checked']
    return []


def _is_bundle(aid, db_path=None):
    import gumroad_bundles
    return any(r['aid'] == aid for r in gumroad_bundles.rows(db_path))


def _upload_folder(aid, products_dir=None):
    found = [p for p in (auto.selltest.products_root(products_dir) / 'upload').glob(f'{int(aid)}-*')
             if p.is_dir() and not p.is_symlink()]
    if len(found) != 1:
        return None
    archive = found[0] / FILE_NAME
    return found[0] if archive.is_file() and not archive.is_symlink() else None


def problems(folder, old=None):
    """Why these new files may not go to buyers ([] = fine): truth, depth and what buyers were promised."""
    import depth_gate
    import live_rebuild
    import sell_ready
    folder = Path(folder)
    report = sell_ready.evaluate_pack(folder)
    if report['status'] != sell_ready.STATUS_SELLABLE:
        return ['new files are not ready to sell']
    ok, why = depth_gate.check(folder)
    if not ok:
        return why
    if old and Path(old).is_file():
        with tempfile.TemporaryDirectory() as temp:
            pair = []
            for name, archive in (('old', old), ('new', folder / FILE_NAME)):
                target = Path(temp) / name
                target.mkdir()
                with zipfile.ZipFile(archive) as source:
                    for item in source.infolist():       # flat names only: nothing can land outside the folder
                        if not item.is_dir():
                            (target / Path(item.filename).name).write_bytes(source.read(item))
                pair.append(live_rebuild.contract(target))
            return ['buyers would lose ' + lost for lost in live_rebuild.broken_promises(*pair)]
    return []


def _untouched(product):
    """Everything that must be the same before and after."""
    kept = listing_repairs.invariant(product)
    kept.pop('files')
    kept.update({k: product.get(k) for k in ('name', 'description', 'custom_permalink')})
    return kept


def _is_owners(product, url=''):
    links = [product.get('short_url'), product.get('url'), product.get('custom_permalink'), url]
    return any(code in str(link or '') for code in OWNER_CODES for link in links)


def _set(aid, new_hash, db_path, **values):
    with connect(db_path) as conn:
        conn.execute('UPDATE file_upgrades SET ' + ','.join(f'{k}=?' for k in values) + ' WHERE aid=? AND new_hash=?',
                     (*values.values(), int(aid), new_hash))


def _finish(aid, new_hash, db_path, products_dir, now):
    """The store shows the new file: close the owner's own upload step; the robot's folder becomes the new one."""
    import live_rebuild
    import owner_todo
    _set(aid, new_hash, db_path, state='done', reason='')
    owner_todo.mark_done('upgrade', aid, db_path, now)
    with live_rebuild.connect(db_path) as conn:
        conn.execute("UPDATE live_rebuilds SET reported=1 WHERE aid=? AND state='ready'", (int(aid),))
    live_rebuild.adopt(aid, auto.selltest.products_root(products_dir))


def settle(client, db_path=None, products_dir=None, now=None):
    """Read-only second look at every upload whose answer was lost. Returns the packs that turned out fine."""
    now = now or dt.datetime.now(dt.timezone.utc)
    fine = []
    for row in receipts(db_path):
        if row['state'] not in ('working', 'unclear'):
            continue
        waited = (now - dt.datetime.fromisoformat(row['stamp'])).total_seconds() / 3600
        if row['state'] == 'working' and waited < 1:            # another run may still be busy with it
            continue
        try:
            product = client.get_product(row['product_id'])
        except APIError:
            continue
        files = product.get('files')
        current = files[0] if isinstance(files, list) and len(files) == 1 and isinstance(files[0], dict) else {}
        changed = str(current.get('id')) != row['old_file'] or row['old_size'] != row['new_size']
        if has_file(product, FILE_NAME, row['new_size']) and changed:
            _finish(row['aid'], row['new_hash'], db_path, products_dir, now)
            fine.append(row['aid'])
        elif waited >= WAIT_HOURS:
            same = str(current.get('id')) == row['old_file'] and current.get('size') == row['old_size']
            _set(row['aid'], row['new_hash'], db_path, state='retry' if same and row['tries'] < MAX_TRIES else 'owner',
                 reason='store still has the old file' if same else 'store shows another file')
    return fine


def _reserve(pack, product, old_hash, day, now, db_path):
    """Take a place in the shared ledger and write the receipt, both or none."""
    aid, product_id, _url, folder, new_hash = pack
    current = product['files'][0]
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        used = listing_repairs.used_products(conn, day)
        if product_id not in used and len(used) >= MAX_PER_DAY:
            return False
        tries = conn.execute('SELECT tries FROM file_upgrades WHERE aid=? AND new_hash=?', (aid, new_hash)).fetchone()
        conn.execute('INSERT OR REPLACE INTO file_upgrades VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                     (aid, product_id, old_hash, new_hash, current.get('size'), (folder / FILE_NAME).stat().st_size,
                      str(current.get('id')), day, now.isoformat(), 'working', '', (tries[0] if tries else 0) + 1))
        # state 'file': counted by the shared daily limit, not by the listing-text report
        conn.execute('INSERT OR REPLACE INTO listing_repairs(key,product_id,day,state,expected,reported) VALUES(?,?,?,?,?,1)',
                     (f'file:{product_id}:{new_hash[:16]}', product_id, day, 'file', ''))
    return True


def _hold(pack, reason, day, now, db_path):
    aid, product_id, _url, _folder, new_hash = pack
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO file_upgrades(aid,product_id,new_hash,day,stamp,state,reason) '
                     "VALUES(?,?,?,?,?,'held',?)", (aid, product_id, new_hash, day, now.isoformat(), str(reason)[:200]))


def run(db_path=None, products_dir=None, now=None, client=None):
    """Replace the files of today's packs. Returns the pack numbers whose new file the store confirmed."""
    import live_rebuild
    now = now or dt.datetime.now(dt.timezone.utc)
    if client is None:
        if not auto.configured_token():
            return []
        client = auto.Client(auto.configured_token())
    done = settle(client, db_path, products_dir, now)
    if not enabled(db_path) or not listing_repairs.allowed(db_path):
        return done
    refresh_bundles(db_path, products_dir)
    day = auto.local_day(now)
    states = {(r['aid'], r['new_hash']): r for r in receipts(db_path)}
    with connect(db_path) as conn:
        used = listing_repairs.used_products(conn, day)
    packs = [p for p in waiting(db_path, products_dir)
             if states.get((p[0], p[4]), {}).get('state') in (None, 'retry')]
    import money_count
    busy = money_count.busiest(db_path, now)          # Y6-G-1: the pages people open most come first
    for pack in sorted(packs, key=lambda p: (p[1] not in used, money_count.turn(p[0], busy), live_rebuild.turn(p[0]), p[0])):
        aid, product_id, url, folder, new_hash = pack
        if not enabled(db_path) or not listing_repairs.allowed(db_path):
            break
        if product_id not in used and len(used) >= MAX_PER_DAY:
            continue
        published = _upload_folder(aid, products_dir)    # what buyers have now; the new files wait beside it
        old = published / FILE_NAME if published and published != folder else None
        try:
            # T2's documents were compared with the old pack while they were built (live_doc_packs.problems)
            why = (bundle_problems(aid, folder, db_path, products_dir) if _is_bundle(aid, db_path) else
                   problems(folder, None if live_rebuild.documents_waiting(aid, db_path) else old))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            why = [f'new files cannot be read ({type(exc).__name__})']
        try:
            product = client.get_product(product_id)
        except APIError:
            break                                     # the store does not answer: nothing was changed, tomorrow again
        files = product.get('files')
        if _is_owners(product, url):
            why = ["the owner's own product"]
        elif product.get('published') not in (True, 'true'):
            continue
        elif not isinstance(files, list) or len(files) != 1 or not isinstance(files[0], dict) or 'size' not in files[0]:
            why = why or ['the product does not have exactly one readable file']
        if why:
            _hold(pack, why[0], day, now, db_path)
            continue
        if not _reserve(pack, product, digest(old) if old else '', day, now, db_path):
            continue
        used.add(product_id)
        try:
            after = client.replace_files(product_id, folder / FILE_NAME, FILE_NAME)
        except APIError as exc:
            if getattr(exc, 'sent', False):
                _set(aid, new_hash, db_path, state='unclear', reason=exc.reason)
                break                                 # one unclear answer a day is enough
            tries = next((r['tries'] for r in receipts(db_path) if (r['aid'], r['new_hash']) == (aid, new_hash)), 1)
            _set(aid, new_hash, db_path, state='retry' if tries < MAX_TRIES else 'owner', reason=exc.reason)
            continue
        if _untouched(after) != _untouched(product):
            _set(aid, new_hash, db_path, state='owner', reason='more than the file changed on the store')
            auto.put(SWITCH, False, db_path)          # stop at once; the owner decides
            break
        _finish(aid, new_hash, db_path, products_dir, now)
        done.append(aid)
    if done:
        with auto.connect(db_path) as conn:
            auto.notice(conn, 'autofiles:' + day, _notice(done))
    return done


def _notice(done):
    return ('Kotha files Gumroad lo pettanu: ' + ', '.join(f'#{aid}' for aid in done)
            + '.\nPeru, price, link emi marchaledu.\nNext: /autofiles status')


def todo_rows(db_path=None):
    """ONE /todo row while packs wait and the owner never answered on or off (docs/T1-HANDOFF-owner_todo.patch shows it)."""
    if auto.get(SWITCH, None, db_path) is not None:
        return []
    count = len(waiting(db_path))
    if not count:
        return []
    import owner_todo
    return [owner_todo._item('autofiles', 'switch', 80, f'{count} packs ki kotha, better files ready',
                             'store lo inka paatha files unnayi', '/autofiles on', 'robot rojuki konni marustundi; peru, price, link marchadu',
                             '/autofiles off', 'meere /files tho marustaru')]


def status(db_path=None, products_dir=None):
    """Owner text: at most five lines."""
    rows = receipts(db_path)
    done = [r for r in rows if r['state'] == 'done']
    hand = [r for r in rows if r['state'] in ('owner', 'held')]
    look = [r for r in rows if r['state'] in ('working', 'unclear')]
    closed = {r['aid'] for r in hand + look}
    left = [p for p in waiting(db_path, products_dir) if p[0] not in closed]
    on = enabled(db_path)
    lines = [f"Files robot {'ON' if on else 'OFF'}: {len(done)} packs ki kotha file vellindi, {len(left)} waiting."]
    if look:
        lines.append(f'{len(look)} upload result inka teliyadu; malli chusi chepta.')
    if hand:
        lines.append(f"Meeru chudalsinavi: {', '.join('#' + str(r['aid']) for r in hand[:5])}.")
    stuck = auto.get(STUCK, {}, db_path) or {}
    if stuck:
        lines.append(f"Bundle {', '.join('#' + a for a in stuck)} ki kotha files cheyaledu: lopala oka pack ready kaadu.")
    if hand:
        lines.append(f"Next: /files {hand[0]['aid']}")
    else:
        lines.append('Next: /autofiles ' + ('off' if on else 'on'))
    return '\n'.join(lines)
