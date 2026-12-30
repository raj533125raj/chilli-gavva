"""phone_ready.py - which packs are ready, for ANSWERS only.

The real gate (sell_ready.evaluate_pack) reads every file of a pack; for 200 packs that takes ten seconds. Its result is remembered here per
pack until a file of the pack, its marketing folder or the gate itself changes. Nothing that lists or sells may use this memory.
"""
import hashlib
import json
import os
import time
from pathlib import Path

BUDGET = 1.0                      # seconds for packs that are new or changed; the others wait for the next robot run
KEEP = ('pack_name', 'title', 'status', 'score', 'top_fixes')
RULES = ('sell_ready.py', 'truth_check.py', 'product_qa_deep.py', 'listing_lint.py', 'listing_truth.py')


def _files(folder, deep=1):
    try:
        for item in sorted(os.scandir(folder), key=lambda i: i.name):
            info = item.stat()
            if item.is_dir():
                yield item.name
                if deep:
                    yield from _files(item.path, deep - 1)
            else:
                yield f'{item.name}|{info.st_size}|{info.st_mtime_ns}'
    except OSError:
        return


def _rules():
    root = Path(__file__).resolve().parent
    return '|'.join(f'{(root / name).stat().st_size}.{(root / name).stat().st_mtime_ns}' for name in RULES if (root / name).is_file())


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS phone_ready(folder TEXT PRIMARY KEY, stamp TEXT NOT NULL, result TEXT NOT NULL)')
    return conn


def evaluations(paths, marketing=None, db_path=None, budget=BUDGET):
    """([result or None for every path], how many were not looked at yet)."""
    import sell_ready
    marketing = Path(marketing) if marketing else None
    rules, until, out, new, late = _rules(), time.monotonic() + budget, [], [], 0
    with _connect(db_path) as conn:
        known = {folder: (stamp, result) for folder, stamp, result in conn.execute('SELECT folder,stamp,result FROM phone_ready')}
        for path in map(Path, paths):
            sale = sell_ready.find_marketing_dir(path, marketing)
            stamp = hashlib.sha256('\n'.join([rules, *_files(path), '#', *(_files(sale) if sale else ())]).encode()).hexdigest()
            if known.get(path.name, ('',))[0] == stamp:
                out.append(json.loads(known[path.name][1]))
            elif time.monotonic() > until:
                out.append(None)
                late += 1
            else:
                found = sell_ready.evaluate_pack(path, marketing)
                row = {name: found.get(name) for name in KEEP}
                new.append((path.name, stamp, json.dumps(row)))
                out.append(row)
        conn.executemany('INSERT OR REPLACE INTO phone_ready VALUES(?,?,?)', new)
    return out, late


def view(db_path, products_dir, marketing=None, now=None, budget=BUDGET):
    """{'built', 'upload_ready', 'packs': [(aid, title, path, result)], 'late'} like product_counts.snapshot, or None without a database."""
    import product_builder
    import product_counts
    import sell_ready
    counted = product_counts.snapshot(db_path, products_dir, marketing, now, include=())
    if counted is None:
        return None
    with _connect(db_path) as conn:
        allowed = dict(conn.execute("SELECT b.approval_id,b.folder FROM product_builds b JOIN approvals a ON a.id=b.approval_id WHERE b.status='built' AND a.status='approved'"))
    found = [(aid, title, path) for aid, title, path in sell_ready.find_all_ready_packs(products_dir)
             if allowed.get(aid) == path.name and not product_builder.is_held(aid, db_path)]
    results, late = evaluations([path for _a, _t, path in found], marketing or Path(products_dir) / 'marketing', db_path, budget)
    good = (sell_ready.STATUS_SELLABLE, sell_ready.STATUS_ALMOST)
    packs = [(aid, title, path, result) for (aid, title, path), result in zip(found, results) if result and result['status'] in good]
    return {'built': counted['built'], 'upload_ready': len(packs), 'packs': packs, 'late': late}


def next_pack(db_path, products_dir, now=None, skip=()):
    """The best ready pack that is not in `skip`. The memory only says where to look first; the real gate checks the pack he gets."""
    import listing_lint
    import selltest
    found = view(db_path, products_dir, now=now)
    if found is None:
        return next((p for p in selltest.candidates(db_path, products_dir, now) if p['id'] not in skip), None)
    rows = [row for row in found['packs'] if row[0] not in skip]
    for aid, _title, _path, _result in sorted(rows, key=lambda r: (-listing_lint.quality_report(r[2])['score'], -(r[3]['score'] or 0), r[0])):
        good = selltest.candidates(db_path, products_dir, now, include={aid})
        if good:
            return good[0]
    return None


def refresh(db_path=None, products_dir=None, budget=3.0):
    """Part of the robot run: look at the packs that nobody has looked at since they changed. Returns how many are left."""
    import product_builder
    import sell_ready
    root = Path(products_dir or os.environ.get('CHILLI_PRODUCTS_DIR') or product_builder.PRODUCTS_DIR)
    return evaluations([path for _a, _t, path in sell_ready.find_all_ready_packs(root)], root / 'marketing', db_path, budget)[1]


def late_line(count):
    return f'{count} packs inka chudaledu; robot next round lo chustundi.' if count else ''
