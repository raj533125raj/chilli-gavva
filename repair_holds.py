"""CC-BIG-11 A-1: which packs the daily repair is holding, why, and the one owner button.

The daily repair (product_repair, Codex) holds a pack after 2 failed rounds a day and the card only said
"Repair: 3 hold." This module reads the same saved facts (read-only SQL on product_builds / product_repair_log)
and names each held pack (#N + reason) for /fixes and the evening card.

auto_resolve(): once a day per held pack, a read-back with the real Truth Checker; when the files now pass,
the existing guarded recording path (product_builder.truth_check_folder) marks the pack READY. Nothing else.
retry(): the owner's button "Malli try N" runs ONE repair round (product_repair.repair_product) now, at most
once per pack per day and never while the robot is paused.
"""
import os
import re

import guardrails


def _table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (name,)).fetchone() is not None


def _connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS repair_hold_actions(aid INTEGER, day TEXT, kind TEXT, '
                 'PRIMARY KEY(aid,day,kind))')
    return conn


def _reason(note, last_log):
    text = str(note or '')
    text = text[len('held:'):].strip() if text.startswith('held:') else text
    if 'avvaledu:' in text:
        text = text.split('avvaledu:', 1)[1]
    elif last_log:
        text = last_log
    text = re.sub(r'\s+', ' ', text).strip(' ;:.') or 'truth check pass kaaledu'
    first = text.split(' | ')[0].split('; ')[0]
    return first if len(first) <= 70 else first[:69].rsplit(' ', 1)[0] + '…'


def _name(folder):
    slug = str(folder or '').split('-', 1)[1] if '-' in str(folder or '') else str(folder or '')
    return ' '.join(w.capitalize() for w in slug.replace('_', '-').split('-') if w)[:40] or 'Pack'


def held(db_path=None):
    """[{aid, folder, name, reason, since}] for packs the daily repair holds now, oldest hold first."""
    with guardrails.connect(db_path) as conn:
        if not _table(conn, 'product_builds'):
            return []
        rows = conn.execute("SELECT approval_id, folder, note FROM product_builds "
                            "WHERE status='needs_fix' AND note LIKE 'held:%' ORDER BY approval_id").fetchall()
        out = []
        for aid, folder, note in rows:
            since, last = '', ''
            if _table(conn, 'product_repair_log'):
                ready = conn.execute("SELECT MAX(day) FROM product_repair_log WHERE approval_id=? AND verdict='ready'",
                                     (aid,)).fetchone()[0] or ''
                since = conn.execute('SELECT MIN(day) FROM product_repair_log WHERE approval_id=? AND day>?',
                                     (aid, ready)).fetchone()[0] or ''
                row = conn.execute('SELECT reason FROM product_repair_log WHERE approval_id=? '
                                   'ORDER BY day DESC, round DESC LIMIT 1', (aid,)).fetchone()
                last = row[0] if row else ''
            out.append({'aid': int(aid), 'folder': folder or '', 'name': _name(folder),
                        'reason': _reason(note, last), 'since': since})
    return sorted(out, key=lambda h: (h['since'] or '9999', h['aid']))


def _day(now=None):
    import notification_hours
    return notification_hours.local_now(now).date().isoformat()


def _once(aid, kind, db_path, now):
    """Reserve today's single action of this kind for this pack; False when it was already used today."""
    import sqlite3
    with _connect(db_path) as conn:
        try:
            conn.execute('INSERT INTO repair_hold_actions(aid,day,kind) VALUES(?,?,?)', (int(aid), _day(now), kind))
        except sqlite3.IntegrityError:
            return False
    return True


def _out_dir(out_dir=None):
    if out_dir:
        return out_dir
    import product_builder
    return product_builder.PRODUCTS_DIR


def auto_resolve(db_path=None, out_dir=None, now=None):
    """Read-back once a day per held pack; returns the aids the existing guarded path marked READY."""
    if not guardrails.automation_allowed(db_path):
        return []
    out_dir = _out_dir(out_dir)
    resolved = []
    for item in held(db_path):
        folder = os.path.join(out_dir, item['folder'])
        if not item['folder'] or not os.path.isdir(folder) or not _once(item['aid'], 'readback', db_path, now):
            continue
        try:
            import truth_check
            if truth_check.check(folder).get('verdict') != 'ready':
                continue
            import product_builder
            result = product_builder.truth_check_folder(item['aid'], item['folder'], db_path=db_path,
                                                        out_dir=out_dir, notify_fn=lambda msg: True)
        except Exception:   # a broken folder stays held; the owner still sees it in /fixes
            continue
        if result.get('verdict') == 'ready':
            resolved.append(item['aid'])
    return resolved


def retry(aid, db_path=None, out_dir=None, now=None):
    """Owner button 'Malli try N': one repair round now (guarded, once per pack per day)."""
    item = next((h for h in held(db_path) if h['aid'] == int(aid)), None)
    if item is None:
        return f'Pack #{aid} ippudu hold lo ledu.\nNext: /fixes'
    if not guardrails.automation_allowed(db_path):
        return 'Robot pause lo undi; emi maarchaledu.\nNext: /resume tarvata malli nokkandi.'
    if not _once(aid, 'retry', db_path, now):
        return f'Pack #{aid} ki ee roju okasari try chesanu. Repu malli try cheyochu.\nNext: /files {aid}'
    import product_repair
    try:
        result = product_repair.repair_product(int(aid), item['folder'], db_path=db_path,
                                               out_dir=_out_dir(out_dir), now=now)
    except Exception as exc:
        return f'Pack #{aid} try fail ayyindi ({type(exc).__name__}). Pack hold lone undi.\nNext: /files {aid}'
    if result.get('verdict') == 'ready':
        return f'Pack #{aid} {item["name"]} ippudu READY ✅\nNext: /ready {aid}'
    problems = result.get('problems') or [item['reason']]
    return (f'Pack #{aid} inka hold: {_reason("", str(problems[0]))}\n'
            f'Next: /files {aid} lo file chudandi; robot repu malli try chestundi.')


def card_line(db_path=None):
    """'Repair hold: #12 (reason), #13 … — /fixes' ('' when nothing is held)."""
    items = held(db_path)
    if not items:
        return ''
    names = ', '.join(f"#{h['aid']}" for h in items[:3]) + (f' +{len(items) - 3}' if len(items) > 3 else '')
    return f'Repair hold {len(items)}: {names} — /fixes'


def fixes_block(db_path=None):
    """(lines, keyboard) for /fixes: each held pack with its reason and one button."""
    items = held(db_path)
    if not items:
        return [], []
    lines = ['Repair hold (robot fix cheyyalekapoyindi):']
    lines += [f"#{h['aid']} {h['name']} — hold ki karanam: {h['reason']}" + (f" ({h['since']} nunchi)" if h['since'] else '')
              for h in items[:5]]
    if len(items) > 5:
        lines.append(f'+{len(items) - 5} inka; mundu ee 5 chudandi.')
    return lines, [[f"Malli try {h['aid']}"] for h in items[:5]]
