"""Factory edition rollover; December prepares the following calendar year."""
import copy
import datetime as dt
import re


def edition_year(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.year + int(now.month == 12)


def refresh(spec, now=None):
    result = copy.deepcopy(spec)
    name = str(result.get('name') or result.get('title') or '')
    dated = (result.get('kind') in ('dated_planner', 'digital_planner') or result.get('year')
             or result.get('dated_pages') or re.search(r'\b20\d{2}\b', name))
    if not dated:
        return result
    year = max(edition_year(now), int(result.get('year') or 0))
    def fresh(value):
        if isinstance(value, str):
            return re.sub(r'(?<!\d)20\d{2}(?!\d)', lambda m: str(year) if int(m[0]) < year else m[0], value)
        if isinstance(value, list):
            return [fresh(v) for v in value]
        if isinstance(value, dict):
            return {k: year if k == 'year' else fresh(v) for k, v in value.items()}
        return value
    result = fresh(result)
    result['year'] = year
    result['edition_year_only'] = True
    return result


def queue_stale(db_path=None, products_dir=None, now=None):
    """Queue restored stale dated packs for live_rebuild; never edit a listing."""
    import design_review
    import guardrails
    import product_builder as pb
    import truth_check
    from pathlib import Path
    year = edition_year(now)
    root = Path(products_dir or pb.PRODUCTS_DIR)
    rows = {r['approval_id']: r for r in pb.builds(db_path)}
    queued = []
    with guardrails.connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS dated_rebuild_queue(aid INTEGER,year INTEGER,state TEXT,PRIMARY KEY(aid,year))')
        for aid, _, _ in design_review.live_packs(db_path):
            row = rows.get(aid)
            if not row or not row['folder'] or Path(row['folder']).name != row['folder'] or pb.is_held(aid, db_path):
                continue
            source = root / row['folder']
            if not source.is_dir() or source.is_symlink():
                continue
            if any(p.is_symlink() for p in source.rglob('*')):
                continue
            facts = truth_check.facts(str(source))
            text = ' '.join(facts['texts'] + facts['sheets'])
            if (source / 'README.md').is_file():
                text += ' ' + (source / 'README.md').read_text(encoding='utf-8', errors='replace')
            if not re.search(r'\b(?:20\d{2})\b', text):
                continue
            old = {int(y) for y in re.findall(r'\b(20\d{2})\b', text) if int(y) < year}
            if not old:
                continue
            if conn.execute("INSERT OR IGNORE INTO dated_rebuild_queue VALUES(?,?,'queued')", (aid, year)).rowcount:
                queued.append(aid)
    return queued
