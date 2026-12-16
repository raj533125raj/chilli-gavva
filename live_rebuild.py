"""Private, bounded live-pack refreshes in the existing product cycle.

Only the ZIP offered by /files changes. Listing text and live API state never do.
A changed file contract is retained privately as a handoff for listing maintenance.
"""
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import tempfile

REVISION = 'x25-polish-1'
MAX_PER_DAY = 2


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


def _reserve(aid, day, db_path, limit, revision=REVISION):
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM live_rebuilds WHERE aid=? AND revision=?', (aid, revision)).fetchone():
            return False
        if conn.execute('SELECT COUNT(*) FROM live_rebuilds WHERE day=?', (day,)).fetchone()[0] >= limit:
            return False
        conn.execute('INSERT INTO live_rebuilds(aid,revision,day,state,reason) VALUES(?,?,?, ?, ?)', (aid, revision, day, 'building', ''))
    return True


def run_daily(db_path=None, products_dir=None, now=None, limit=MAX_PER_DAY):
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
    for aid, _pid, _url in design_review.live_packs(db_path):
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
        revision = f'edition-{stale[aid]}' if aid in stale else REVISION
        if not pipeline._allowed(db_path) or not _reserve(aid, day, db_path, min(MAX_PER_DAY, max(0, limit)), revision):
            continue
        state, reason = 'blocked', ''
        try:
            niche = pb.niche_for_draft(saved['title'], saved['payload'])
            spec, why = pb.fallback_spec(niche, saved['payload'])
            if spec is None:
                raise ValueError(why)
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
        with connect(db_path) as conn:
            conn.execute('UPDATE live_rebuilds SET state=?,reason=? WHERE aid=? AND revision=?',
                         (state, reason, aid, revision))
            if aid in stale:
                conn.execute('UPDATE dated_rebuild_queue SET state=? WHERE aid=? AND year=?', (state, aid, stale[aid]))
        results.append({'id': aid, 'state': state, 'reason': reason})
    return results


def evening_line(db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT aid FROM live_rebuilds WHERE state='ready' AND reported=0 ORDER BY day DESC,aid LIMIT 1").fetchone()
    return f'Pack #{row[0]} kotha ZIP ready; /files {row[0]} lo teesukondi' if row else ''


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE live_rebuilds SET reported=1 WHERE state='ready'")
