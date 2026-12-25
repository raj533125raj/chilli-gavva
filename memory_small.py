"""memory_small.py - keeps the robot's database small (Y1-E-2). Default OFF: /dbcare small on.

  python3 memory_small.py            what would be shortened or removed today (changes nothing)
  python3 memory_small.py undo 2027-01-04      put back what was changed on that day

Once a day long texts that nobody reads again become short, and old rows of pure logs go.
Never touched: approvals, sales, listings, owner choices, used ideas (the robot must not repeat them), money, settings.
Until now nobody cleaned the database on GitHub at all: maintenance.py only runs in the old Mac mode. Its rule "delete every
finished task" is not used here, because niche_topics.py reads the used ideas from those rows.
Everything that is changed goes first into memory_undo (squeezed), in the same transaction.
"""
import contextlib
import datetime as dt
import json
import sqlite3
import sys
import zlib

SWITCH, UNDO_DAYS, AT_ONCE, PAGE = 'memory_small', 14, 20000, 1024


def cut(length):
    return lambda text: text if text is None or len(str(text)) <= length else str(text)[:length - 1] + '…'


def only_topic(text):
    """A finished task keeps what later runs ask for: which idea it was and which approval it belongs to."""
    try:
        data = json.loads(text or '{}')
    except ValueError:
        return '{}'
    if not isinstance(data, dict):
        return '{}'
    kept = {k: v for k, v in data.items() if k in ('topic', 'approval_id')}
    if isinstance(kept.get('topic'), str):
        from niche_topics import split_topic
        parts = split_topic(kept['topic'])
        if parts:                                       # the long order to the writer behind the idea is not needed again
            short = f'[{parts[0]}] {parts[1]}, sold on Gumroad'
            if (split_topic(short) or ())[:2] == parts[:2] and len(short) < len(kept['topic']):
                kept['topic'] = short
    return json.dumps(kept, ensure_ascii=False)


def only_released(text):
    return '{"released": true}' if '"released": true' in (text or '') else ''


DONE = "status IN ('done','failed','cancelled')"
NEWEST = 'id NOT IN (SELECT MAX(id) FROM {table} GROUP BY approval_id{more})'
# (table, column with the day, older than days, more conditions, None = remove the row | {column: new text})
RULES = (
    ('tasks', 'finished_ts', 30, DONE, {'payload': only_topic, 'result': only_released, 'error': cut(120)}),
    ('tasks', 'finished_ts', 60, DONE + " AND kind NOT IN ('research','draft')", None),
    # Of the steps of one idea the last one says everything: it was used, or it was given back.
    ('tasks', 'finished_ts', 60, DONE + " AND json_valid(payload) AND id NOT IN (SELECT MAX(id) FROM tasks WHERE kind IN ('research','draft') "
     "AND json_valid(payload) GROUP BY json_extract(payload,'$.topic'))", None),
    # The kit was sent to the owner when it was made; what the owner approved stays, and the row stays so that no new kit is made.
    ('marketing_kits', 'ts', 30, "status='draft'", {f'{c}_draft': cut(1) for c in ('pinterest', 'instagram', 'youtube', 'telegram', 'seo', 'calendar')}),
    ('council_debates', 'ts', 45, NEWEST.format(table='council_debates', more=''), {'reasons': cut(160), 'top_fix': cut(160)}),
    # niche_scout.py counts every RETRY and REJECT of a draft, so those rows stay.
    ('council_debates', 'ts', 120, "verdict NOT IN ('RETRY','REJECT') AND " + NEWEST.format(table='council_debates', more=', stage'), None),
    ('council_prechecks', 'ts', 60, NEWEST.format(table='council_prechecks', more=''), None),
    ('trend_items', 'day', 60, 'approval_id IS NULL', None),
    ('scout_ideas', 'ts', 90, '1', {'why_sells': cut(80), 'why_pass': cut(80), 'reason': cut(80), 'audience': cut(80)}),
    ('doctor_cases', 'ts', 60, '1', {'error_message': cut(120), 'last_5_actions': cut(120), 'diagnosis': cut(120), 'remedy': cut(120)}),
    ('doctor_cases', 'ts', 180, "category NOT IN ('doctor_heal','weekly_summary')", None),        # doctor.py counts those two for ever
    ('media_items', 'ts', 90, '1', {'raw_text': cut(300)}),
    ('sheet_audits', 'day', 60, '1', None),
    ('design_scores', 'day', 60, 'EXISTS (SELECT 1 FROM design_scores n WHERE n.aid=design_scores.aid AND n.day>design_scores.day)', None),
    ('button_receipts', 'received_ts', 60, 'answered_ts IS NOT NULL', None),
    ('prompt_guard_log', 'ts', 90, '1', None),          # the last two tables are written and never read
    ('claim_removals', 'at', 90, '1', None),
)
NEVER = frozenset(('approvals', 'sales', 'sales_ledger', 'niche_topics', 'control', 'gumroad_settings', 'product_deliveries'))


@contextlib.contextmanager
def _open(db_path):
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def _columns(conn, table):
    return [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')]


def clean(conn, now, dry=True):
    """{(table, 'shorter'|'removed'): (rows, letters saved)} for one day; the caller's transaction holds everything together.
    The dry run does the whole work and takes it back, so its numbers are exactly the ones of the real run."""
    conn.execute('SAVEPOINT memory_small')
    try:
        found = _clean(conn, now)
    except BaseException:
        dry = True
        raise
    finally:
        if dry:
            conn.execute('ROLLBACK TO memory_small')
        conn.execute('RELEASE memory_small')
    return found


def _clean(conn, now):
    found, kept = {}, []
    for table, day, days, more, change in RULES:
        names = _columns(conn, table)
        if day not in names:
            continue
        limit = (now - dt.timedelta(days=days)).strftime('%Y-%m-%d')
        rows = conn.execute(f'SELECT rowid, * FROM "{table}" WHERE substr("{day}",1,10) < ? AND {more} LIMIT {AT_ONCE}', (limit,)).fetchall()
        count = saved = 0
        for row in rows:
            old = dict(zip(names, tuple(row)[1:]))
            if change is None:
                fresh, less = None, sum(len(str(v)) for v in old.values() if v is not None)
            else:
                fresh = {c: f(old[c]) for c, f in change.items() if c in old and old[c] not in (None, '') and f(old[c]) != old[c]}
                if not fresh:
                    continue
                less = sum(len(str(old[c])) - len(fresh[c]) for c in fresh)
                old = {c: old[c] for c in fresh}
            count, saved = count + 1, saved + less
            kept.append([table, row[0], old, fresh])
            if fresh is None:
                conn.execute(f'DELETE FROM "{table}" WHERE rowid=?', (row[0],))
            else:
                conn.execute(f'UPDATE "{table}" SET ' + ', '.join(f'"{c}"=?' for c in fresh) + ' WHERE rowid=?', (*fresh.values(), row[0]))
        if count:
            key = table, 'removed' if change is None else 'shorter'
            found[key] = tuple(a + b for a, b in zip(found.get(key, (0, 0)), (count, saved)))
    conn.execute('CREATE TABLE IF NOT EXISTS memory_undo (id INTEGER PRIMARY KEY, day TEXT, rows INTEGER, data BLOB)')
    if kept:
        conn.execute('INSERT INTO memory_undo (day, rows, data) VALUES (?,?,?)',
                     (f'{now:%Y-%m-%d}', len(kept), zlib.compress(json.dumps(kept, ensure_ascii=False).encode(), 9)))
    conn.execute('DELETE FROM memory_undo WHERE day < ?', ((now - dt.timedelta(days=UNDO_DAYS)).strftime('%Y-%m-%d'),))
    return found


def undo(day, db_path=None):
    """Put back what was changed on that day; a row that somebody changed since then stays as it is. Returns the rows put back."""
    back = 0
    with _open(db_path) as conn:
        if 'data' not in _columns(conn, 'memory_undo'):
            return 0
        for number, data in conn.execute('SELECT id, data FROM memory_undo WHERE day=? ORDER BY id DESC', (day,)).fetchall():
            for table, rowid, old, fresh in reversed(json.loads(zlib.decompress(data))):
                names = [c for c in old if c in _columns(conn, table)]
                if fresh is None:
                    done = conn.execute(f'INSERT OR IGNORE INTO "{table}" (' + ', '.join(f'"{c}"' for c in names) + ') VALUES (' + ', '.join('?' * len(names)) + ')',
                                        [old[c] for c in names])
                else:
                    done = conn.execute(f'UPDATE "{table}" SET ' + ', '.join(f'"{c}"=?' for c in names) + ' WHERE rowid=? AND ' +
                                        ' AND '.join(f'"{c}"=?' for c in names), [old[c] for c in names] + [rowid] + [fresh[c] for c in names])
                back += done.rowcount
            conn.execute('DELETE FROM memory_undo WHERE id=?', (number,))
    return back


def is_on(db_path=None):
    with _open(db_path) as conn:
        row = conn.execute('SELECT value FROM control WHERE key=?', (SWITCH,)).fetchone()
        return bool(row) and row[0] == 'on'


def switch(on, db_path=None):
    with _open(db_path) as conn:
        conn.execute('INSERT INTO control (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (SWITCH, 'on' if on else 'off'))


def run(db_path=None, now=None):
    """The daily work, only when switched on. The file gives its empty places back when a fifth of it is empty."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if not is_on(db_path):
        return {}
    with _open(db_path) as conn:
        if conn.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            return {}
        found = clean(conn, now, dry=False)
    with contextlib.closing(sqlite3.connect(_path(db_path))) as conn:
        size = conn.execute('PRAGMA page_size').fetchone()[0]
        if size != PAGE or conn.execute('PRAGMA freelist_count').fetchone()[0] * 5 > conn.execute('PRAGMA page_count').fetchone()[0]:
            conn.execute(f'PRAGMA page_size={PAGE}')     # more than 200 small tables: with pages of 4096 most of the file is air
            conn.execute('VACUUM')
    return found


def _path(db_path):
    import guardrails
    return guardrails._effective_db(db_path)


def plan(db_path=None, now=None):
    with _open(db_path) as conn:
        return clean(conn, now or dt.datetime.now(dt.timezone.utc), dry=True)


def words(found, on):
    rows, letters = sum(n for n, _s in found.values()), sum(s for _n, s in found.values())
    return (f"Robot memory chinnaga unchadam: {'ON ✅' if on else 'OFF'}\nEe roju: {rows} paatha rows, {letters / 1e6:.2f} MB takkuva avutundi.\n"
            "Sales, approvals, listings, mee choices eppudu alage untayi.\n" +
            ('Next: /dbcare small off ante aagipotundi.' if on else 'Next: /dbcare small on'))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ['undo'] and len(args) == 2:
        print(f'{undo(args[1])} row(s) put back.')
        return 0
    for (table, what), (rows, letters) in plan().items():
        print(f'{table}: {rows} rows {what}, {letters / 1000:.0f} KB')
    print('Dry run: nothing was changed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
