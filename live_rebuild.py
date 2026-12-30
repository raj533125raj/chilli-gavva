"""Private, bounded live-pack refreshes in the existing product cycle.

Only the files offered by /files and /autofiles change. Listing text and live API state never do.
T1-I: a live spreadsheet pack is rebuilt at today's depth from its own approved draft and its own tab names. Richer
files wait in new-files/<pack>/ beside the old ones; the robot's folder (and with it every listing text and picture)
moves to them only after the store has confirmed the new ZIP (adopt). A pack that would lose something a buyer was
promised is never offered: it is retained privately as a handoff.
"""
import copy
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

REVISION = 'x25-polish-1'
DEEP_REVISION = 't1-deep-1'          # spreadsheet packs only: a planner PDF has nothing new to offer its buyers
DOC_REVISION = 't2-docs-1'           # the seven live document packs whose new files chat T2 wrote (live_doc_packs.py)
THIN_REVISION = 'y0-thin-1'          # any other live planner, resume kit or workspace under the minimum of doc_depth
SHELF_REVISION = 'y0-shelf-1'        # a finished pack that is not in the shop yet and was held because it is thin
SHELF_PER_DAY = 6                    # the shop takes two new products a day
MAX_PER_DAY = 3                      # the shop takes three changed products a day (listing_repairs), so three are made
# Whose page promises most what the old files do not hold comes first: 57 sold a social media toolkit and held a resume,
# 42 is called a time planner and 110 a shop pack (one tab each: Income Log), 35 an event budget (one tab: Vendor List).
FIRST = (57, 42, 110, 35, 89, 90, 56, 58, 30, 22)


def turn(aid):
    """The place of a pack in the queue for new files (building and uploading)."""
    return FIRST.index(int(aid)) if int(aid) in FIRST else len(FIRST)


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('''CREATE TABLE IF NOT EXISTS live_rebuilds (
        aid INTEGER, revision TEXT, day TEXT, state TEXT, reason TEXT,
        PRIMARY KEY(aid, revision))''')
    columns = {r[1] for r in conn.execute('PRAGMA table_info(live_rebuilds)')}
    if 'reported' not in columns:
        conn.execute('ALTER TABLE live_rebuilds ADD COLUMN reported INTEGER DEFAULT 0')
    return conn


def contract(folder):
    """Compare inspected buyer facts, including every PDF and workbook variant."""
    import truth_check
    folder = Path(folder)
    facts = truth_check.facts(str(folder))
    result = {key: facts[key] for key in ('kind', 'pages', 'titles', 'headings', 'sheets',
                                         'formulas', 'charts', 'validations', 'csv')}
    result['files'] = sorted(p.name for p in folder.iterdir()
                             if p.suffix.lower() in ('.pdf', '.xlsx', '.docx', '.zip'))
    result['pdfs'] = {p.name: len(truth_check._pdf_pages(str(p))) for p in folder.glob('*.pdf')}
    return result


NEW_FILES = 'new-files'


def staged(aid, root):
    """The upload folder of a richer pack that the store does not have yet, or None."""
    found = [p for p in (Path(root) / NEW_FILES / str(int(aid)) / 'upload').glob(f'{int(aid)}-*')
             if p.is_dir() and not p.is_symlink() and (p / 'product.zip').is_file()]
    return found[0] if len(found) == 1 else None


def adopt(aid, root):
    """The store has the new ZIP: the robot's own folders now become the new ones. True when something moved."""
    root, new = Path(root), staged(aid, root)
    if new is None:
        return False
    home = new.parent.parent
    if not (home / new.name).is_dir():           # a bundle: gumroad_bundles keeps its own folder, only the ZIP travelled
        shutil.rmtree(home, ignore_errors=True)
        return True
    with tempfile.TemporaryDirectory(prefix='.replaced-', dir=root) as temp:
        for number, (source, target) in enumerate(((home / new.name, root / new.name), (new, root / 'upload' / new.name))):
            previous = Path(temp) / str(number)
            if not source.is_dir() or target.is_symlink():
                continue
            if target.exists():
                os.replace(target, previous)
            try:
                os.replace(source, target)
            except OSError:
                if previous.exists():
                    os.replace(previous, target)
                raise
            _keep_private(previous, target)
    shutil.rmtree(home, ignore_errors=True)
    return True


def _keep_private(previous, target):
    """What the robot stored beside the old files (the private price profile, design candidates) stays with the pack."""
    import listing_builder
    if not previous.is_dir():
        return
    for item in previous.iterdir():
        old_product_file = item.is_file() and item.suffix.lower() in ('.xlsx', '.csv', '.pdf', '.docx', '.zip', '.md', '.txt')
        kept = target / item.name
        if item.is_symlink() or old_product_file or (kept.exists() and item.name != listing_builder.PROFILE):
            continue
        if item.is_dir():
            shutil.copytree(item, kept, dirs_exist_ok=True)
        else:
            shutil.copy2(item, kept)


def _plain_tab(name):
    return re.sub(r' \d$', '', name).strip().lower()             # "Dashboard 2" was only a second copy of "Dashboard"


def broken_promises(before, after):
    """T1-I-1: what a buyer had before and would miss now ([] = the new files only add). More tabs, rows, formulas,
    charts, pages or paper sizes are welcome; a tab, a file, a format or a page that goes away is not."""
    tabs = {_plain_tab(n) for n in after['sheets']}
    if 'start here' in tabs:                                     # the same page under its new name
        tabs.add('instructions')
    lost = [f'tab "{name}"' for name in before['sheets'] if _plain_tab(name) not in tabs]
    lost += [f'page "{name}"' for name in before['titles'] if name not in after['titles']]
    for suffix in sorted({Path(n).suffix.lower() for n in before['files']}):
        had, has = (sum(Path(n).suffix.lower() == suffix for n in side['files']) for side in (before, after))
        if has < had:
            lost.append(f'{suffix} files: {had} before, {has} now')
    if sum(after['pdfs'].values()) < sum(before['pdfs'].values()):
        lost.append('PDF pages')
    for key in ('formulas', 'charts', 'validations'):
        if _count(after[key]) < _count(before[key]):
            lost.append(f'{key}: {_count(before[key])} before, {_count(after[key])} now')
    if before['csv'] and not after['csv']:
        lost.append('CSV files')
    return lost


def _count(value):
    return value if isinstance(value, (int, float)) else len(value or ())


def old_tabs(folder):
    """[{'name', 'columns'}] of the workbook buyers have now, so the new one keeps every tab and column name."""
    import product_builder as pb
    import sheet_check
    books = sorted(p for p in Path(folder).glob('*.xlsx') if not p.stem.endswith('-letter'))
    if not books:
        return []
    book, tabs = sheet_check.Book(books[0]), []
    for name in book.sheets:
        if _plain_tab(name) in ('instructions', 'start here', 'dashboard', 'settings', 'example', 'read me'):
            continue
        rows = {}
        for (sheet, ref), cell in book.cells.items():
            place = re.fullmatch(r'([A-Z]+)(\d+)', ref)
            if sheet == name and place and int(place[2]) <= 12 and isinstance(cell['value'], str) and cell['value'].strip():
                rows.setdefault(int(place[2]), []).append(((len(place[1]), place[1]), cell['value'].strip()))
        head = next((sorted(cells) for _row, cells in sorted(rows.items()) if len(cells) > 1), [])
        columns = list(dict.fromkeys(text[:60] for _place, text in head))
        if len(columns) > 1:
            tabs.append(pb._norm_sheet({'name': name, 'columns': [
                {'name': c, 'type': 'money' if pb._MONEY_WORDS.search(c) else 'date' if pb._DATE_WORDS.search(c) else 'text'}
                for c in columns]}))
    return tabs


def deeper_pack(spec, aid, folder, source, staging):
    """Build the pack from its draft; when that would drop a tab buyers have, build it again around their own tabs.
    Returns (candidate folder, what is still lost)."""
    import product_builder as pb
    before, lost = contract(source), []
    kept = old_tabs(source)
    tries = [spec]
    if kept:
        named = {_plain_tab(t['name']) for t in kept}
        more = [t for t in spec.get('sheets') or [] if _plain_tab(str(t.get('name'))) not in named]
        plain = {k: v for k, v in spec.items() if k != 'format'}
        tries += [dict(plain, kind='sheets', sheets=kept + more), dict(plain, kind='sheets', sheets=kept)]
    for number, attempt in enumerate(tries):
        target = Path(staging) / str(number)
        target.mkdir()
        try:
            name = pb.build_product(copy.deepcopy(attempt), aid, str(target), folder_name=folder)
        except (ValueError, KeyError) as exc:
            lost = [f'cannot be built ({type(exc).__name__})']
            continue
        lost = broken_promises(before, contract(target / name))
        if not lost:
            return target / name, []
    return None, lost


def _stage(spec, aid, folder, source, pack, root, promised=True):
    """Build, check and park a richer pack. The published files stay as they are. promised=False: nobody bought the old files, so
    no buyer can miss anything in the new ones."""
    import product_builder as pb
    import product_pipeline as pipeline
    import sell_ready
    import stage_gate
    import store_kits
    import truth_check
    waiting = root / NEW_FILES
    waiting.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.live-rebuild-', dir=root) as temp:
        if promised:
            candidate, lost = deeper_pack(spec, aid, folder, source, temp)
        else:
            (Path(temp) / 'fresh').mkdir()
            name = pb.build_product(copy.deepcopy(spec), aid, str(Path(temp) / 'fresh'), folder_name=folder)
            candidate, lost = Path(temp) / 'fresh' / name, []
        if lost:
            handoff = root / 'rebuild-handoffs'
            handoff.mkdir(exist_ok=True)
            (handoff / f'{aid}.json').write_text(json.dumps({'aid': aid, 'lost': lost}, indent=2), encoding='utf-8')
            return 'listing_handoff', 'Buyers would lose ' + lost[0]
        if truth_check.check(str(candidate), with_images=False)['verdict'] != 'ready':
            return 'blocked', 'New files failed truth checks'
        new_pack = pipeline.prepare_upload(folder, str(candidate.parent))
        if sell_ready.evaluate_pack(new_pack)['status'] != sell_ready.STATUS_SELLABLE:
            return 'blocked', 'Replacement ZIP failed sell-ready checks'
        kind = store_kits.gumroad_product_type(new_pack, store_kits.parse_listing_file(new_pack / 'listing.txt'))
        deep, why = stage_gate.deep_pack(new_pack, kind)
        if not deep:
            return 'blocked', 'Not deep enough: ' + why[0]
        home = waiting / str(aid)
        if home.is_symlink():
            return 'blocked', 'Unsafe folder'
        if home.exists():
            os.replace(home, Path(temp) / 'older')
        os.replace(candidate.parent, home)
    return 'ready', ''


def has_new_documents(aid, folder):
    """True for one of the seven live document packs, and only when this really is that pack (its folder name says so)."""
    import live_doc_packs
    if int(aid) not in live_doc_packs.NUMBERS:
        return False
    words = lambda text: {w for w in re.split(r'[^a-z]+', str(text).lower()) if len(w) > 3}
    return bool(words(folder) & words(live_doc_packs.spec(aid)['short_name']))


def documents_waiting(aid, db_path=None):
    """The waiting files of this pack are T2's documents (their own checks decided), or a thin pack nobody has bought was made new: no
    page-by-page comparison with the old files."""
    with connect(db_path) as conn:
        rows = {r[0] for r in conn.execute("SELECT revision FROM live_rebuilds WHERE aid=? AND state='ready'", (int(aid),))}
    return DOC_REVISION in rows or THIN_REVISION in rows and not _has_buyers(aid, db_path)


def _has_buyers(aid, db_path=None):
    """Did anybody buy this pack? When the robot cannot tell, the answer is yes (the careful one)."""
    import sqlite3
    import gumroad_sales
    try:
        with connect(db_path) as conn:
            gumroad_sales.schema(conn)
            return bool(conn.execute('SELECT 1 FROM gumroad_sales WHERE aid=? LIMIT 1', (int(aid),)).fetchone())
    except (sqlite3.Error, ValueError):
        return True


def _stage_documents(aid, folder, pack, root, db_path=None):
    """Lead push139: build and prove T2's new files, then park them where file_upgrade and /files look for them."""
    import live_doc_packs
    import product_pipeline as pipeline
    import sell_ready
    # Old file names matter only to somebody who already has the old files.
    made = live_doc_packs.build(aid, root, pack / 'product.zip' if _has_buyers(aid, db_path) else None)
    if made['state'] not in ('ready', 'confirmed'):
        return 'blocked', 'New files are not ready: ' + str((made.get('problems') or ['unknown'])[0])
    source = root / 'next' / str(aid) / made['folder']
    waiting = root / NEW_FILES
    waiting.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.live-rebuild-', dir=root) as temp:
        fresh = Path(temp) / 'fresh'
        fresh.mkdir()
        shutil.copytree(source, fresh / folder)
        new_pack = pipeline.prepare_upload(folder, str(fresh))
        if sell_ready.evaluate_pack(new_pack)['status'] != sell_ready.STATUS_SELLABLE:
            return 'blocked', 'Replacement ZIP failed sell-ready checks'
        home = waiting / str(aid)
        if home.is_symlink():
            return 'blocked', 'Unsafe folder'
        if home.exists():
            os.replace(home, Path(temp) / 'older')
        os.replace(fresh, home)
    shutil.rmtree(root / 'next' / str(aid), ignore_errors=True)      # it waits in new-files/ now; one copy is enough
    return 'ready', ''


def _reserve(aid, day, db_path, limit, revision=REVISION):
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM live_rebuilds WHERE aid=? AND revision=?', (aid, revision)).fetchone():
            return False
        same = '=' if revision == SHELF_REVISION else '!='        # packs on the shelf and live packs have their own daily numbers
        if conn.execute(f'SELECT COUNT(*) FROM live_rebuilds WHERE day=? AND revision{same}?', (day, SHELF_REVISION)).fetchone()[0] >= limit:
            return False
        conn.execute('INSERT INTO live_rebuilds(aid,revision,day,state,reason) VALUES(?,?,?, ?, ?)', (aid, revision, day, 'building', ''))
    return True


def _done(aid, revision, state, reason, stale, db_path):
    with connect(db_path) as conn:
        conn.execute('UPDATE live_rebuilds SET state=?,reason=? WHERE aid=? AND revision=?', (state, reason, aid, revision))
        if aid in stale:
            conn.execute('UPDATE dated_rebuild_queue SET state=? WHERE aid=? AND year=?', (state, aid, stale[aid]))


def _thin_document(pack):
    """True for a live planner, resume kit or workspace under today's minimum (spreadsheets have their own rebuild)."""
    import stage_gate
    import store_kits
    try:
        kind = store_kits.gumroad_product_type(pack, store_kits.parse_listing_file(pack / 'listing.txt'))
        return kind in stage_gate.DEEP_DOCUMENTS and not stage_gate.deep_pack(pack, kind)[0]
    except (OSError, ValueError, KeyError):
        return False


def refresh_shelf(db_path=None, products_dir=None, now=None, limit=SHELF_PER_DAY):
    """Finished packs that the shop door held because they are thin are built again, from their own approved draft, at today's
    depth and under the same number and folder. Nobody bought them yet. Returns [{'id', 'state', 'reason'}]."""
    import gumroad_autolist as auto
    import guardrails
    import product_builder as pb
    import product_pipeline as pipeline
    import tg_listed
    if not pipeline._allowed(db_path):
        return []
    root = Path(products_dir or pb.PRODUCTS_DIR)
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    listed, tried, results = set(tg_listed.listed_ids(db_path)), auto.records(db_path), []
    for row in pb.builds(db_path):
        aid, folder = row['approval_id'], row['folder'] or ''
        held = (auto.get(f'truth_hold_{aid}', None, db_path) or {}).get('reasons') or []
        if aid in listed or (tried.get(aid) or {}).get('product_id') or not any(str(r).startswith('Depth:') for r in held):
            continue
        saved = guardrails.get_approval(aid, db_path)
        source, pack = root / folder, root / 'upload' / folder
        if (not saved or saved['status'] != 'approved' or pb.is_held(aid, db_path) or not folder or Path(folder).name != folder
                or folder in ('.', '..') or source.is_symlink() or pack.is_symlink() or not source.is_dir() or not pack.is_dir()):
            continue
        if not pipeline._allowed(db_path) or not _reserve(aid, day, db_path, limit, SHELF_REVISION):
            continue
        state, reason = 'blocked', ''
        try:
            spec, why = pb.fallback_spec(pb.niche_for_draft(saved['title'], saved['payload']), saved['payload'])
            if spec is None:
                raise ValueError(why)
            pipeline._inventory(str(source))                       # refuse linked files before anything is read or moved
            state, reason = _stage(spec, aid, folder, source, pack, root, promised=False)
            if state == 'ready':
                adopt(aid, root)
                pipeline.renewed(aid, folder, db_path, str(root))
                auto.put(f'truth_hold_{aid}', None, db_path)
                state = 'renewed'
        except Exception as exc:
            if pb.disk_full(exc):
                raise
            state, reason = 'blocked', str(exc)[:200] if isinstance(exc, ValueError) else type(exc).__name__
        _done(aid, SHELF_REVISION, state, reason, {}, db_path)
        results.append({'id': aid, 'state': state, 'reason': reason})
    return results


def due(aid, db_path=None, products_dir=None):
    """True while a live spreadsheet pack still waits for its one deep rebuild (a bundle that holds it waits too)."""
    import depth_gate
    import product_builder as pb
    folder = next((b['folder'] for b in pb.builds(db_path) if b['approval_id'] == int(aid)), '') or ''
    source = Path(products_dir or pb.PRODUCTS_DIR) / folder
    if not folder or not source.is_dir() or not depth_gate.is_sheet_pack(source) or pb.is_held(aid, db_path):
        return False
    with connect(db_path) as conn:
        return not conn.execute('SELECT 1 FROM live_rebuilds WHERE aid=? AND revision=?', (int(aid), DEEP_REVISION)).fetchone()


def run_daily(db_path=None, products_dir=None, now=None, limit=MAX_PER_DAY):
    import depth_gate
    import design_review
    import guardrails
    import product_builder as pb
    import product_pipeline as pipeline
    import sell_ready
    import truth_check
    if not pipeline._allowed(db_path):
        return []
    root = Path(products_dir or pb.PRODUCTS_DIR)
    day = (now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    import product_year
    product_year.queue_stale(db_path, root, now)
    import year_fresh   # P1-E-1: also the product page and cover text, not only the files
    year_fresh.queue(db_path, root, now)
    with connect(db_path) as conn:
        stale = dict(conn.execute("SELECT aid,year FROM dated_rebuild_queue WHERE state='queued'"))
    results = []
    builds = {b['approval_id']: b for b in pb.builds(db_path)}
    import money_count
    busy = money_count.busiest(db_path, now)                          # Y6-G-1: the pages people open most come first
    for aid, _pid, _url in sorted(design_review.live_packs(db_path), key=lambda row: (money_count.turn(row[0], busy), turn(row[0]))):
        saved = guardrails.get_approval(aid, db_path)
        row = builds.get(aid)
        if not saved or saved['status'] != 'approved' or pb.is_held(aid, db_path) or not row:
            continue
        folder = row['folder'] or ''
        if not folder or Path(folder).name != folder or folder in ('.', '..'):
            continue
        source, pack = root / folder, root / 'upload' / folder
        if source.is_symlink() or pack.is_symlink() or not source.is_dir() or not (pack / 'product.zip').is_file():
            continue  # restored robot files are required; never guess from encrypted data
        sheet = depth_gate.is_sheet_pack(source)
        documents = not sheet and has_new_documents(aid, folder)      # also when its year is queued: the new files are of this year
        thin = not sheet and not documents and aid not in stale and _thin_document(pack)
        revision = (DOC_REVISION if documents else f'edition-{stale[aid]}' if aid in stale else
                    DEEP_REVISION if sheet else THIN_REVISION if thin else REVISION)
        if not pipeline._allowed(db_path) or not _reserve(aid, day, db_path, min(MAX_PER_DAY, max(0, limit)), revision):
            continue
        state, reason = 'blocked', ''
        try:
            if documents:
                pipeline._inventory(str(source))
                state, reason = _stage_documents(aid, folder, pack, root, db_path)
                _done(aid, revision, state, reason, stale, db_path)
                results.append({'id': aid, 'state': state, 'reason': reason})
                continue
            niche = pb.niche_for_draft(saved['title'], saved['payload'])
            spec, why = pb.fallback_spec(niche, saved['payload'])
            if spec is None:
                raise ValueError(why)
            if sheet or thin:
                pipeline._inventory(str(source))
                state, reason = _stage(spec, aid, folder, source, pack, root, promised=sheet or _has_buyers(aid, db_path))
                _done(aid, revision, state, reason, stale, db_path)
                results.append({'id': aid, 'state': state, 'reason': reason})
                continue
            with tempfile.TemporaryDirectory(prefix='.live-rebuild-', dir=root) as temp:
                staged = Path(temp)
                name = pb.build_product(spec, aid, str(staged), folder_name=folder)
                candidate = staged / name
                pipeline._inventory(str(source))  # refuse linked restored files before reading copy
                before, after = contract(source), contract(candidate)
                if before != after:
                    # This private handoff survives the temporary staging directory.
                    handoff = root / 'rebuild-handoffs'
                    handoff.mkdir(exist_ok=True)
                    (handoff / f'{aid}.json').write_text(json.dumps({'aid': aid, 'before': before, 'after': after},
                                                                  indent=2), encoding='utf-8')
                    state = 'listing_handoff'
                    raise ValueError('File facts changed; listing maintenance review required')
                # Retain the published copy and test the new files against its promises.
                for filename in ('listing.md', 'README.md'):
                    if (source / filename).is_file():
                        shutil.copy2(source / filename, candidate / filename)
                report = truth_check.check(str(candidate), with_images=False)
                if report['verdict'] != 'ready':
                    raise ValueError('New files failed truth checks')
                new_pack = pipeline.prepare_upload(folder, str(staged))
                shutil.copy2(pack / 'listing.txt', new_pack / 'listing.txt')
                report = sell_ready.evaluate_pack(new_pack)
                if report['status'] != sell_ready.STATUS_SELLABLE:
                    raise ValueError('Replacement ZIP failed sell-ready checks')
                replacement = pack / '.rebuilt-product.zip'
                try:
                    shutil.copy2(new_pack / 'product.zip', replacement)
                    os.replace(replacement, pack / 'product.zip')
                finally:
                    replacement.unlink(missing_ok=True)
                state = 'ready'
        except Exception as exc:
            if pb.disk_full(exc):
                raise
            reason = str(exc)[:200] if isinstance(exc, ValueError) else type(exc).__name__
        _done(aid, revision, state, reason, stale, db_path)
        results.append({'id': aid, 'state': state, 'reason': reason})
    return results


def evening_line(db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT aid FROM live_rebuilds WHERE state='ready' AND reported=0 ORDER BY day DESC,aid LIMIT 1").fetchone()
    return f'Pack #{row[0]} kotha ZIP ready; /files {row[0]} lo teesukondi' if row else ''


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE live_rebuilds SET reported=1 WHERE state='ready'")
