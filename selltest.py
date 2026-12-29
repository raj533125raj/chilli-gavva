"""Private, owner-controlled fourteen-day sales experiment. No store API calls."""
from owner_titles import owner_title

import datetime as dt
from contextlib import contextmanager, closing
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFERRED = ('sheets', 'biz_sheets', 'planner', 'resume', 'notion', 'digital_planner')
DAYS = 14


def products_root(products_dir=None):
    return Path(products_dir) if products_dir is not None else ROOT/'exported_content'/'products'


def _db(db_path=None):
    import guardrails
    return str(db_path or guardrails.DB_PATH)


@contextmanager
def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(_db(db_path))
    conn.execute('CREATE TABLE IF NOT EXISTS sell_test (id INTEGER PRIMARY KEY CHECK(id=1), start_day TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS sell_test_packs (slot INTEGER PRIMARY KEY, approval_id INTEGER UNIQUE NOT NULL, '
                 'title TEXT NOT NULL, folder TEXT NOT NULL, format TEXT NOT NULL, listing_score INTEGER NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS sell_test_pack_starts (approval_id INTEGER PRIMARY KEY, start_day TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS sell_test_auto_stats (approval_id INTEGER NOT NULL, day TEXT NOT NULL, '
                 'views INTEGER, sales INTEGER NOT NULL DEFAULT 0, views_known INTEGER NOT NULL DEFAULT 0, '
                 'source TEXT NOT NULL DEFAULT "gumroad", ts TEXT NOT NULL, PRIMARY KEY(approval_id,day))')
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def active(db_path=None):
    """Read existing membership without creating a database or starting another experiment."""
    path = Path(_db(db_path))
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test'").fetchone():
            return None
        row = conn.execute('SELECT start_day FROM sell_test WHERE id=1').fetchone()
        if not row:
            return None
        packs = conn.execute('SELECT slot,approval_id,title,folder,format,listing_score FROM sell_test_packs ORDER BY slot').fetchall()
        starts = dict(conn.execute('SELECT approval_id,start_day FROM sell_test_pack_starts')) if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name='sell_test_pack_starts'").fetchone() else {}
    keys = ('slot','id','title','folder','format','listing_score')
    return {'start_day': row[0], 'packs': [dict(zip(keys,p), start_day=starts.get(p[1],row[0])) for p in packs]}


def day_number(run, now=None, pack=None):
    import post_planner
    return (post_planner.owner_today(now)-dt.date.fromisoformat((pack or {}).get('start_day') or run['start_day'])).days+1


def running(run, now=None):
    return bool(run and any(1 <= day_number(run, now, pack) <= DAYS for pack in run['packs']))


def sync_ready(db_path=None, products_dir=None, now=None):
    """Add newly READY packs to an existing running experiment, never auto-start one."""
    import post_planner
    run = active(db_path)
    if not running(run, now) or len(run['packs']) >= 8:
        return run
    choices = candidates(db_path, products_dir, now)
    with _connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        ids = {r[0] for r in conn.execute('SELECT approval_id FROM sell_test_packs')}
        slot = conn.execute('SELECT COALESCE(MAX(slot),0) FROM sell_test_packs').fetchone()[0]
        for pack in choices:
            if len(ids) >= 8: break
            if pack['id'] in ids: continue
            slot += 1
            conn.execute('INSERT INTO sell_test_packs VALUES(?,?,?,?,?,?)',
                         (slot, pack['id'], pack['title'], pack['folder'], pack['format'], pack['listing_score']))
            conn.execute('INSERT OR REPLACE INTO sell_test_pack_starts VALUES(?,?)',
                         (pack['id'], post_planner.owner_today(now).isoformat()))
            ids.add(pack['id'])
    return active(db_path)


def candidates(db_path=None, products_dir=None, now=None, include=None):
    """Only database-approved, built, held-free packs that pass the real readiness and listing gates."""
    import product_counts
    import listing_lint
    import store_kits
    view = product_counts.snapshot(_db(db_path), products_root(products_dir), now=now,include=include)
    choices = []
    for aid, title, pack, evaluation in (view or {}).get('packs', []):
        if Path(pack).is_symlink():
            continue
        quality = listing_lint.quality_report(pack)
        if not quality['ok']:
            continue
        kind = store_kits.gumroad_product_type(Path(pack), store_kits.parse_listing_file(Path(pack)/'listing.txt'))
        choices.append({'id':aid, 'title':title, 'folder':Path(pack).name, 'format':kind,
                        'listing_score':quality['score'], 'ready_score':evaluation['score']})
    rank = lambda p: (-p['listing_score'], PREFERRED.index(p['format']) if p['format'] in PREFERRED else len(PREFERRED),
                      -p['ready_score'], p['id'])
    return sorted(choices,key=rank)


def start(db_path=None, products_dir=None, now=None):
    import post_planner
    existing = active(db_path)
    if existing:
        return sync_ready(db_path, products_dir, now)
    packs = candidates(db_path,products_dir,now)[:8]
    if not packs:
        raise ValueError('Kanisam 1 READY Pack kavali; /ready lo fixes chudandi.')
    with _connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if not conn.execute('SELECT 1 FROM sell_test WHERE id=1').fetchone():
            conn.execute('INSERT INTO sell_test VALUES(1,?)',(post_planner.owner_today(now).isoformat(),))
            conn.executemany('INSERT INTO sell_test_packs VALUES(?,?,?,?,?,?)',
                [(i,p['id'],p['title'],p['folder'],p['format'],p['listing_score']) for i,p in enumerate(packs,1)])
            conn.executemany('INSERT INTO sell_test_pack_starts VALUES(?,?)',
                [(p['id'],post_planner.owner_today(now).isoformat()) for p in packs])
    return active(db_path)


def start_listed(aid, db_path=None, products_dir=None, now=None):
    """Explicit listing starts this READY pack once; duplicate links never restart its day."""
    import post_planner
    pack = next((p for p in candidates(db_path, products_dir, now, include={aid}) if p['id'] == aid), None)
    if pack is None:
        return 'READY Pack kavali; /ready lo fixes chudandi.'
    day = post_planner.owner_today(now).isoformat()
    with _connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('CREATE TABLE IF NOT EXISTS sell_test_listing_starts (approval_id INTEGER PRIMARY KEY, start_day TEXT NOT NULL)')
        if conn.execute('SELECT 1 FROM sell_test_listing_starts WHERE approval_id=?', (aid,)).fetchone():
            return 'Sell test day mundu start ayyindi; malli reset cheyaledu.'
        member = conn.execute('SELECT 1 FROM sell_test_packs WHERE approval_id=?', (aid,)).fetchone()
        if not member and conn.execute('SELECT COUNT(*) FROM sell_test_packs').fetchone()[0] >= 8:
            return 'Sell test lo 8 packs unnayi; /selltest swap A B tho owner selection marchandi.'
        conn.execute('INSERT OR IGNORE INTO sell_test VALUES(1,?)', (day,))
        if not member:
            slot = conn.execute('SELECT COALESCE(MAX(slot),0)+1 FROM sell_test_packs').fetchone()[0]
            conn.execute('INSERT INTO sell_test_packs VALUES(?,?,?,?,?,?)',
                         (slot, aid, pack['title'], pack['folder'], pack['format'], pack['listing_score']))
        conn.execute('INSERT OR REPLACE INTO sell_test_pack_starts VALUES(?,?)', (aid, day))
        conn.execute('INSERT INTO sell_test_listing_starts VALUES(?,?)', (aid, day))
    # CNF-1: no Gumroad stats sync here. start_listed runs INSIDE the autolist loop; a sales-API hiccup there
    # (gumroad_sales.watch on 401) switched autolist OFF after the first listing. Stats sync in their own step.
    return 'Ee Pack sell test Day 1 start chesanu; Gumroad numbers auto sync chestanu. /selltest list lo results chudochu.'


def swap(old_id, new_id, db_path=None, products_dir=None, now=None):
    import post_planner
    run = active(db_path)
    if not running(run,now):
        raise ValueError('Active 14-day Sell test kavali; /selltest list chudandi.')
    old = next((p for p in run['packs'] if p['id']==old_id),None)
    if old is None or any(p['id']==new_id for p in run['packs']):
        raise ValueError('A test lo unna Pack number; B vere READY Pack number ivvandi.')
    new = next((p for p in candidates(db_path,products_dir,now) if p['id']==new_id),None)
    if new is None:
        raise ValueError('Kotha Pack READY kaadu; /ready lo fixes chudandi.')
    with _connect(db_path) as conn:
        changed = conn.execute('UPDATE sell_test_packs SET approval_id=?,title=?,folder=?,format=?,listing_score=? '
                              'WHERE slot=? AND approval_id=?',
            (new['id'],new['title'],new['folder'],new['format'],new['listing_score'],old['slot'],old_id)).rowcount
        if not changed:
            raise ValueError('Pack selection maarindi; /selltest list malli chudandi.')
        conn.execute('INSERT OR REPLACE INTO sell_test_pack_starts VALUES(?,?)',
                     (new_id, post_planner.owner_today(now).isoformat()))
    return active(db_path)


def results(run, db_path=None, now=None):
    """R1-D-2: {pack id: 'Keep' | 'Change' | 'Drop'} for the packs whose own 14 days are over.

    A real sale always means Keep; else the robot's saved day-14 decision; else the same rule on the saved numbers.
    """
    import selltest_auto
    done = [p for p in run['packs'] if day_number(run, now, p) > DAYS]
    if not done:
        return {}
    rows = stats(db_path, now, refresh=False)
    with selltest_auto.connect(db_path) as conn:
        saved = dict(conn.execute("SELECT aid, action FROM selltest_decisions WHERE checkpoint=14 AND state='done'"))
    out = {}
    for pack in done:
        mine = [r for r in rows if r['id'] == pack['id'] and r['day'] >= pack['start_day']]
        sales = sum(r['sales'] for r in mine)
        known = [r['views'] for r in mine if not r.get('views_unknown')]
        out[pack['id']] = ('Keep' if sales else saved.get(pack['id'])
                           or selltest_auto.decide(14, sum(known) if known else None, 0)[0])
    return out


def _ids(numbers, limit=8):
    return ' '.join(f'#{n}' for n in numbers[:limit]) + (f' +{len(numbers) - limit}' if len(numbers) > limit else '')


def result_text(run, db_path=None, now=None, listed=()):
    """R1-D-2: five lines once any pack finished: never 'day 22/14', never /upload for a pack already in the store."""
    import selltest_auto
    done = results(run, db_path, now)
    going = [p for p in run['packs'] if p['id'] not in done]
    lines = [f"14-day Sell test poorthi ✅ ({len(done)} packs, start {run['start_day']})" if not going else
             f"14-day Sell test: {len(done)} packs poorthi ✅, {len(going)} inka jarugutunnayi"]
    meaning = {'Keep': 'alage unchandi', 'Change': 'title/cover marchali', 'Drop': 'aapeyali'}
    lines.append('Result: ' + '; '.join(f"{action} ({meaning[action]}) {_ids([a for a in done if done[a] == action])}"
                                        for action in meaning if action in done.values()))
    if going:
        lines.append('Jarugutunnavi: ' + ', '.join(f"#{p['id']} day {max(day_number(run, now, p), 1)}/14" for p in going))
    missing = [p['id'] for p in run['packs'] if p['id'] not in listed]
    if missing:
        lines.append('Store lo inka levu: ' + _ids(missing))
    if any(a != 'Keep' for a in done.values()):
        step = '/selltest auto' if selltest_auto.is_on(db_path) else '/selltest auto on'
    else:
        step = '/listnext' if missing else '/traffic'
    return '\n'.join(lines + ['Next: ' + step])


def plan_text(run, now=None, listed=()):
    day = day_number(run,now)
    lines = [f"14-day Sell test: start {run['start_day']} | day {min(max(day,1),14)}/14",
             f"Ready {len(run['packs'])}/8 — kotha packs ready ayyaka auto ga add avutayi"]
    lines += [f"{p['slot']}. {owner_title(p)} | day {day_number(run,now,p)}/14 | "
              + ('store lo undi ✅' if p['id'] in listed else f"/upload {p['id']}") for p in run['packs']]
    lines.append('Next: /selltest list; Pack marchadaniki /selltest swap A B (Pack numbers).')
    return '\n'.join(lines)


def save_stats(aid, views, sales, db_path=None, now=None):
    """Owner optional override: replace this pack's daily totals."""
    import post_planner
    run = active(db_path)
    pack = next((p for p in (run or {}).get('packs', []) if p['id'] == aid), None)
    if not pack or not 1 <= day_number(run, now, pack) <= DAYS:
        raise ValueError('Ee Pack active Sell test lo ledu leda 14 rojulu poorthi ayyayi.')
    if any(type(n) is not int or not 0 <= n <= 999999999 for n in (views, sales)) or sales > views:
        raise ValueError('Views, Sales positive whole numbers leda zero ivvandi; Sales Views ni minchakudadhu.')
    day = post_planner.owner_today(now).isoformat()
    with _connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS sell_test_stats (approval_id INTEGER NOT NULL, day TEXT NOT NULL, '
                     'views INTEGER NOT NULL CHECK(views>=0), sales INTEGER NOT NULL CHECK(sales>=0 AND sales<=views), '
                     'PRIMARY KEY(approval_id,day))')
        conn.execute('INSERT INTO sell_test_stats VALUES(?,?,?,?) ON CONFLICT(approval_id,day) '
                     'DO UPDATE SET views=excluded.views,sales=excluded.sales', (aid, day, views, sales))
    return day


def _auto_stat_rows(db_path=None):
    path = Path(_db(db_path))
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test_auto_stats'").fetchone():
            return []
        return [dict(zip(('id', 'day', 'views', 'sales', 'views_known', 'source'), row)) for row in
                conn.execute('SELECT approval_id,day,views,sales,views_known,source FROM sell_test_auto_stats ORDER BY day,approval_id')]


def refresh_auto_stats(db_path=None, now=None, client=None):
    """Pull sell-test stats from official Gumroad API; owner manual totals stay as overrides.

    Sales: from Gumroad sales ledger (official list_sales sync). Views: from product endpoint
    when the API exposes a numeric count; otherwise unknown (never guessed as 0).
    """
    import gumroad_autolist as auto
    import gumroad_sales
    run = active(db_path)
    if not run:
        return {'status': 'no_run', 'updated': 0}

    try:
        gumroad_sales.watch(db_path=db_path, now=now, client=client, tell=False)
        api_status = 'ok'
    except Exception as exc:
        api_status = getattr(exc, 'reason', 'api_unavailable')

    rows_by_id = {r['aid']: r for r in auto.records(db_path).values() if r.get('product_id')}
    if client is None and (not auto.configured_token() or not auto.get('probe', {}, db_path).get('ok')):
        client = None
    else:
        client = client or auto.Client(auto.configured_token())

    sales_by_pack_day = {}
    for row in gumroad_sales.counts(db_path):
        sales_by_pack_day.setdefault(row['id'], {})[row['day']] = int(row.get('sales', 0) or 0)

    updates = []
    for pack in (run or {}).get('packs', []):
        rec = rows_by_id.get(pack['id'])
        views = None
        views_known = False
        if client and rec:
            try:
                product = client.get_product(rec['product_id'])
                for key in ('page_views_count', 'views_count', 'product_views', 'views'):
                    raw_views = product.get(key)
                    if type(raw_views) is int and raw_views >= 0:
                        views = raw_views
                        views_known = True
                        break
            except Exception as exc:
                api_status = getattr(exc, 'reason', api_status or 'api_unavailable')
        updates.append((pack['id'], views, views_known))

    day = __import__('post_planner').owner_today(now).isoformat()
    ts = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
    with _connect(db_path) as conn:
        for aid, views, views_known in updates:
            sales_count = int(sales_by_pack_day.get(aid, {}).get(day, 0))
            old = conn.execute('SELECT views,sales,views_known,source FROM sell_test_auto_stats WHERE approval_id=? AND day=?',
                               (aid, day)).fetchone()
            if api_status != 'ok' and not old and aid not in sales_by_pack_day:
                continue
            conn.execute('INSERT INTO sell_test_auto_stats (approval_id,day,views,sales,views_known,source,ts) VALUES (?,?,?,?,?,?,?) '
                         'ON CONFLICT(approval_id,day) DO UPDATE SET views=excluded.views,sales=excluded.sales,'
                         'views_known=excluded.views_known,source=excluded.source,ts=excluded.ts',
                         (aid, day, views, sales_count, int(views_known), 'gumroad_api', ts))
    return {'status': api_status, 'updated': len(updates), 'day': day}


def stats(db_path=None, now=None, refresh=True):
    if refresh:
        try:
            refresh_auto_stats(db_path=db_path, now=now)
        except Exception:
            pass
    path = Path(_db(db_path))
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path)) as conn:
        manual = [dict(zip(('id', 'day', 'views', 'sales'), row)) for row in
                  conn.execute('SELECT approval_id,day,views,sales FROM sell_test_stats ORDER BY day,approval_id')] if conn.execute(
                      "SELECT 1 FROM sqlite_master WHERE name='sell_test_stats'").fetchone() else []
        auto_rows = _auto_stat_rows(db_path)

    # Y6-E: the shop gives a RUNNING total; added up over days it made 60 visits out of 20. A day's visits are what the total grew by.
    running = {}
    for row in auto_rows:
        if row.get('views_known'):
            total = int(row['views'] or 0)
            row['views'] = max(0, total - running.get(row['id'], 0))
            running[row['id']] = total
    merged = {}
    # Auto stats are baseline (official). Manual stats override when owner explicitly entered them.
    for row in auto_rows:
        key = (row['id'], row['day'])
        if not row.get('views_known') and not int(row['sales'] or 0):
            # CNF-1: an API row with unknown views and no sale carries no number: it is missing data, not
            # "0 views" (KMB made such rows look like zero traffic -> wrong 'traffic fix' advice).
            continue
        item = {'id': row['id'], 'day': row['day'], 'sales': int(row['sales'])}
        if row.get('views_known'):
            item['views'] = int(row['views'] or 0)
        else:
            item['views'] = 0
            item['views_unknown'] = True
        merged[key] = item
    for row in manual:
        merged[(row['id'], row['day'])] = {'id': row['id'], 'day': row['day'], 'views': int(row['views']), 'sales': int(row['sales']), 'source': 'manual'}

    # Fallback: if auto rows missing but gumroad_sales has sales, use them with unknown views.
    import gumroad_sales
    for sale in gumroad_sales.counts(db_path):
        key = (sale['id'], sale['day'])
        if key in merged:       # Y6-A: the ledger knows about money that went back later; only the owner's own number may be higher
            merged[key]['sales'] = max(int(merged[key]['sales']), int(sale['sales'])) if merged[key].get('source') == 'manual' else int(sale['sales'])
        elif sale['sales']:
            merged[key] = dict(sale, views=0, views_unknown=True)
    return sorted(merged.values(), key=lambda r: (r['day'], r['id']))


def pins_posted(aid, day, products_dir=None):
    """Count only owner-confirmed Pins on the actual India posting date."""
    import post_planner
    plan = post_planner.load_plan(post_planner.plan_path_for(products_root(products_dir)))
    seen = set()
    for i,row in enumerate(plan):
        if row.get('status') != 'done' or row.get('channel') != 'pinterest':
            continue
        if str(row.get('pack_id','')).split('-')[0] != str(aid):
            continue
        posted_day = row.get('date')
        if row.get('posted_at'):
            try:
                stamp = dt.datetime.fromisoformat(row['posted_at'].replace('Z','+00:00'))
                posted_day = post_planner.owner_today(stamp).isoformat()
            except (ValueError,TypeError):
                continue
        if posted_day == day:
            seen.add(row.get('post_id') or str(i))
    return len(seen)


def report_block(db_path=None, now=None, products_dir=None):
    import post_planner
    run = active(db_path)
    if not running(run,now):
        return ''
    day = post_planner.owner_today(now).isoformat()
    rows = {r['id']:r for r in stats(db_path) if r['day']==day}
    label = f"Sell test day {day_number(run,now)}/14" if len({p.get("start_day",run["start_day"]) for p in run["packs"]})==1 else "Sell test: prathi Pack own day"
    lines = [label+f" ({day})"]
    for pack in run['packs']:
        if not 1 <= day_number(run,now,pack) <= DAYS: continue
        row = rows.get(pack['id'])
        pins = pins_posted(pack['id'],day,products_dir)
        if row is None:
            numbers = 'Views - | Sales - | Conversion - (Gumroad sync inka ledu)'
        elif row.get('views_unknown'):
            numbers = f"Views ? | Sales {row['sales']} (Gumroad) | Conversion -"
        else:
            conversion = 100 * row['sales'] / row['views'] if row['views'] else 0
            numbers = f"Views {row['views']} | Sales {row['sales']} | Conversion {conversion:.1f}%"
        lines.append(f"#{pack['id']}: day {day_number(run,now,pack)}/14 | {numbers} | Pins posted {pins}")
    lines.append('Next: /selltest list chudandi; kavali ante /selltest stats N views 120 sales 1 (override) pampandi.')
    return '\n'.join(lines)


def review(db_path=None, now=None):
    """Conservative day-7/day-14 decisions from Gumroad sales and owner totals, with missing data explicit.

    Views the API does not expose are unknown, never zero.
    Any sale -> keep; zero measured traffic -> improve traffic; traffic without sales -> change
    listing/title/cover/price positioning. Only day 14 with at least 200 measured views and no
    sales recommends dropping from the next rotation. No product is deleted or published.
    """
    import post_planner
    run = active(db_path)
    if not run:
        return []
    today = post_planner.owner_today(now).isoformat()
    rows = stats(db_path)
    decisions=[]
    for pack in run['packs']:
        day = day_number(run,now,pack)
        if day not in (7,14): continue
        entries=[r for r in rows if r['id']==pack['id'] and pack.get('start_day',run['start_day']) <= r['day'] <= today]
        views=sum(r['views'] for r in entries);sales=sum(r['sales'] for r in entries)
        views_unknown=bool(entries) and all(r.get('views_unknown') for r in entries)
        if not entries:
            action,reason='Change','Numbers mundu record cheyandi; result inka teliyadu.'
        elif sales:
            action,reason='Keep','Sales unnayi; ade Pack ki traffic konasaginchandi.'
        elif views_unknown:
            action,reason='Unknown','Gumroad API lo views count ledu; traffic cheppalem ledu. Owner numbers pampandi.'
        elif views==0:
            action,reason='Change','Traffic problem: keyword Pins, boards, link check cheyandi.'
        elif day==14 and views>=200 and len(entries)>=7:
            action,reason='Drop','Views unna Sales levu; next rotation nunchi pakkana pettandi.'
        else:
            action,reason='Change','Listing problem: Title, Cover, benefits, Price positioning review cheyandi.'
        decisions.append(dict(pack,action=action,reason=reason,views=views,sales=sales,
                              views_unknown=views_unknown,entered_days=len(entries),missing_days=day-len(entries)))
    return decisions


def review_block(db_path=None, now=None):
    decisions=review(db_path,now)
    if not decisions:
        return ''
    run=active(db_path)
    lines=[f"Sell test day {day_number(run,now)} review (Gumroad sales + owner numbers)"]
    for p in decisions:
        lines.append(f"#{p['id']} day {day_number(run,now,p)}/14 {p['action']}: {'?' if p.get('views_unknown') else p['views']} Views, {p['sales']} Sales; {p['reason']} Missing days {p['missing_days']}.")
    lines.append('Next: Meeru decide cheyandi; /selltest list lo Packs chudandi.')
    return '\n'.join(lines)


def title_variant(aid, db_path=None):
    path=Path(_db(db_path))
    if not path.is_file():return 'A'
    with closing(sqlite3.connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test_titles'").fetchone():return 'A'
        row=conn.execute('SELECT variant FROM sell_test_titles WHERE approval_id=?',(aid,)).fetchone()
    return row[0] if row else 'A'


def swap_title(aid,db_path=None,products_dir=None,now=None):
    """Save the owner's choice of B from day seven; the owner updates the store."""
    import selltest_listings
    run=active(db_path)
    pack=next((p for p in (run or {}).get('packs',[]) if p['id']==aid),None)
    if pack and not 7<=day_number(run,now,pack)<=DAYS:raise ValueError('Day 7 nunchi day 14 lopala Title B enchukondi.')
    if pack is None:raise ValueError('Ee Pack active Sell test lo ledu.')
    if Path(pack['folder']).name!=pack['folder']:raise ValueError('Invalid Pack folder')
    folder=products_root(products_dir)/'upload'/pack['folder']
    copy=selltest_listings.make(folder,pack['format'],db_path)
    with _connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sell_test_titles (approval_id INTEGER PRIMARY KEY, variant TEXT NOT NULL CHECK(variant IN ('A','B')))")
        conn.execute("INSERT INTO sell_test_titles VALUES(?,'B') ON CONFLICT(approval_id) DO UPDATE SET variant='B'",(aid,))
    selltest_listings.write(aid,folder,folder/'gumroad-upload',db_path)
    return copy


SELL_TEST_STEPS = (
    '14-day Sell test: India rojulu; files, Store, posts meere review cheyandi.',
    'Day 0: /ready; /list; /view N chusi /approve N tho meere decide cheyandi.',
    'Day 1: /selltest pampandi; /selltest list lo selected Pack numbers chudandi.',
    'Prathi Pack: /upload N; listing-ab.txt nunchi Title A, Description, Tags copy cheyandi.',
    'Gumroad lo ZIP, Cover, Thumbnail, Previews add chesi meere Publish; /listed N <link>.',
    '/upload N sample; free listing meere chesi /selltest sample N <link> pampandi.',
    'Day 1-14: /post today; Pin images, captions, links tho meere post cheyandi.',
    'Post chesaka /posted N pampandi; ikkada N ee roju Post number.',
    'Views/Sales robot Gumroad API nunchi auto sync chestundi; kavali ante /selltest stats N views 120 sales 1 override.',
    'Day 7: /selltest swap-title N; /upload N lo Title B ni Store Name lo meere save cheyandi.',
    'Day 14: /selltest list lo Keep, Change, Drop reasons chudandi.',
    'Upload, listed, stats lo N Pack number; Price, Publish, next rotation meere decide cheyandi.',
    'Next: /selltest pampandi.',
)


def help_text():
    return '\n'.join(SELL_TEST_STEPS)
