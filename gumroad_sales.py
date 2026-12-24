"""Incremental, paginated Gumroad sales with private ledger and durable owner notices."""
import datetime as dt
from pathlib import Path
import re
import sqlite3

import gumroad_autolist as auto
from gumroad_api import APIError, Client


def schema(conn):
    import sales_ledger
    sales_ledger.ensure_sales_schema(conn)
    import sale_sources
    sale_sources.schema(conn)
    conn.execute('CREATE TABLE IF NOT EXISTS gumroad_sales (sale_id TEXT PRIMARY KEY, aid INTEGER NOT NULL, '
                 'ts TEXT NOT NULL, day TEXT NOT NULL, ledger_id INTEGER NOT NULL, active INTEGER NOT NULL, '
                 'notified INTEGER NOT NULL DEFAULT 0)')


def counts(db_path=None):
    path = Path(db_path or auto.guardrails.DB_PATH)
    if not path.is_file():return []
    conn = sqlite3.connect(str(path))
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():return []
        where=' WHERE g.aid NOT IN (SELECT aid FROM gumroad_samples)' if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name='gumroad_samples'").fetchone() else ''
        attributed = conn.execute("SELECT 1 FROM sqlite_master WHERE name='sale_sources'").fetchone()
        join = ' LEFT JOIN sale_sources a ON a.sale_id=g.sale_id' if attributed else ''
        total = 'SUM(g.active*COALESCE(a.real,1))' if attributed else 'SUM(g.active)'
        return [dict(zip(('id','day','sales'),r)) for r in conn.execute(
            'SELECT g.aid,g.day,'+total+' FROM gumroad_sales g'+join+where+' GROUP BY g.aid,g.day')]
    finally:conn.close()


def watch(db_path=None, now=None, client=None, send=None):
    if send is None:
        import notify
        send = notify.send
    rows = auto.records(db_path)
    sample_ids={r["aid"] for r in __import__("gumroad_samples").rows(db_path)}
    if client is None and (not auto.configured_token() or not auto.get('probe',{},db_path).get('ok')):
        return deliver(db_path,rows,send,now)
    client = client or Client(auto.configured_token())
    mapping = {r['product_id']:r for r in rows.values() if r['product_id']}
    try:
        from marketing import analytics
        import selltest_site
        site_base=selltest_site.base_url(db_path)
    except (ImportError,ValueError):
        analytics=None;site_base=''
    prior = auto.get('sales_cursor',None,db_path)
    after = (dt.date.fromisoformat(prior[:10])-dt.timedelta(days=1)).isoformat() if prior else None
    # U6-K-1: 'after' hides older sales, so a refund of last week's sale was never seen once a newer sale came. The first read of
    # a day therefore goes back 60 days. The mark is set first: if that long read fails, the next run does the short one.
    today = auto.local_day(now)
    if after and auto.get('sales_deep_day', '', db_path) != today:
        auto.put('sales_deep_day', today, db_path)
        after = min(after, (dt.date.fromisoformat(today) - dt.timedelta(days=60)).isoformat())
    newest = prior
    page, seen = None, set()
    new_sale_callbacks = []
    with auto.connect(db_path) as conn:schema(conn)
    try:
        for _ in range(100):
            result = client.list_sales(after=after,page_key=page)
            for sale in result.get('sales',[]):
                if not isinstance(sale,dict):continue
                sid = sale.get('id');pid = sale.get('product_id')
                if not pid and isinstance(sale.get('product'),dict):pid=sale['product'].get('id')
                raw = sale.get('created_at')
                if not isinstance(sid,str) or not sid or not isinstance(raw,str):continue
                try:
                    stamp = dt.datetime.fromisoformat(raw.replace('Z','+00:00'))
                    if stamp.tzinfo is None:continue
                    stamp = stamp.astimezone(dt.timezone.utc)
                except ValueError:continue
                normalized=stamp.isoformat()
                newest=max(newest or normalized,normalized)
                if pid not in mapping:continue
                row=mapping[pid];active=not (sale.get('refunded') or (sale.get('disputed') and not sale.get('dispute_won'))
                                           or sale.get('chargebacked') or sale.get('chargedback'))
                price=sale.get('price');currency=sale.get('currency')
                amount=price/100 if type(price) is int and price>=0 else None
                currency=currency.upper() if isinstance(currency,str) and re.fullmatch('[A-Za-z]{3}',currency) else None
                with auto.connect(db_path) as conn:
                    conn.execute('BEGIN IMMEDIATE')
                    old=conn.execute('SELECT ledger_id FROM gumroad_sales WHERE sale_id=?',(sid,)).fetchone()
                    if old:
                        conn.execute('UPDATE gumroad_sales SET active=? WHERE sale_id=?',(int(active),sid))
                        conn.execute('UPDATE sales SET count=?,amount=?,currency=? WHERE id=?',
                                     (int(active and row["aid"] not in sample_ids),amount if active else None,currency,old[0]))
                        import sale_sources
                        _source, real = sale_sources.record(conn, sid, old[0], sale, site_base)
                        conn.execute('UPDATE sales SET count=? WHERE id=?',
                                     (int(active and real and row['aid'] not in sample_ids), old[0]))
                        continue
                    ledger=conn.execute("INSERT INTO sales(pack_id,store,count,ts,note,amount,currency) VALUES(?,'Gumroad',?,?, '',?,?)",
                                        (str(row['aid']),int(active and row["aid"] not in sample_ids),normalized,amount if active else None,currency)).lastrowid
                    conn.execute('INSERT INTO gumroad_sales VALUES(?,?,?,?,?,?,?)',
                                 (sid,row['aid'],normalized,auto.local_day(stamp),ledger,int(active),0 if active else 1))
                    import sale_sources
                    _source, real = sale_sources.record(conn, sid, ledger, sale, site_base)
                    conn.execute('UPDATE sales SET count=? WHERE id=?',
                                 (int(active and real and row['aid'] not in sample_ids), ledger))
                    if active and real and row["aid"] not in sample_ids:
                        new_sale_callbacks.append((sid, row['aid'], normalized, stamp))
                    if analytics is not None:
                        # CXLF-1: which channel brought this buyer (referrer when Gumroad gives one), private.
                        analytics.record_sale(conn,sid,row['aid'],auto.local_day(stamp),sale.get('referrer'),site_base)
            page=result.get('next_page_key')
            if not page:break
            if not isinstance(page,str) or page in seen:raise APIError('Sales pagination sari ledu')
            seen.add(page)
        else:raise APIError('Sales pages ekkuva; next run lo continue chestanu')
        if newest:auto.put('sales_cursor',newest,db_path)
        auto.put('sales_read_day',auto.local_day(now),db_path)   # S1-J-1: 'sales 0' is true only after a real read
    except (APIError,ValueError,sqlite3.Error) as exc:
        reason=exc.reason if isinstance(exc,APIError) else 'Sales response check fail ayindi'
        if isinstance(exc,APIError) and exc.status in (401,403,404):
            auto.put('enabled',False,db_path);auto.put('probe',{'ok':False,'reason':reason},db_path)
        send(reason+'\nNext: /autolist status')
    # A callback opens its own private DB connection. Run it only after the
    # receipt transaction commits, so it cannot deadlock against our writer.
    for sid, aid, normalized, stamp in new_sale_callbacks:
        try:
            import aftersale_drafts
            aftersale_drafts.on_sale(sid, aid, normalized, db_path, stamp)
        except Exception:
            pass
    try:
        import aftersale_drafts   # P4-F-1: 7-day review-request drafts + rating watcher (drafts only)
        aftersale_drafts.run(db_path, now)
    except Exception:
        pass
    import sale_sources
    sale_sources.queue_evening(db_path, now)
    return deliver(db_path,rows,send,now)


def sale_notice(title, sample=False, source='unknown', download=False):
    prefix = 'Free download vachindi ✅ ' if sample else 'Download vachindi ✅ ' if download else 'Sale vachindi 🎉 '
    return prefix + title + (' — source: ' + source if not sample else '') + '\nNext: /selltest list'


def first_sale_notice(title, source, like=()):
    title = ' '.join(str(title).split())[:90]
    return (f'Sale vachindi 🎉 Modati real sale — {title}; source: {source}\n'
            '1. Thank-you draft ready: /list lo undi.\n'
            + ('2. Ilantivi mundu chupistanu: ' + ', '.join(f'#{n}' for n in like) + '.\n' if like else '2. Ide niche ki posts penchandi.\n')
            + '3. Reviews lo honest rating adagandi; rewards vaddu.\n'
            + 'Next: /money')


def claim_first_sale(sale_id, db_path=None):
    """Reserve before transport: even an uncertain delivery cannot celebrate twice.

    A database that already notified an older real sale is initialized as historic;
    refunds never reset this once-ever record. Manual notes and free/test downloads
    cannot enter this path.
    """
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute('CREATE TABLE IF NOT EXISTS first_sale_moment(singleton INTEGER PRIMARY KEY CHECK(singleton=1), '
                     'sale_id TEXT NOT NULL, state TEXT NOT NULL)')
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM first_sale_moment').fetchone():
            return False
        first = conn.execute('SELECT g.sale_id,g.notified FROM gumroad_sales g '
                             'JOIN sale_sources a ON a.sale_id=g.sale_id JOIN sales s ON s.id=g.ledger_id '
                             'WHERE g.active=1 AND a.real=1 AND s.count>0 ORDER BY g.ts,g.sale_id LIMIT 1').fetchone()
        if not first:
            return False
        if first[1]:
            conn.execute('INSERT INTO first_sale_moment VALUES(1,?,?)', (first[0], 'historic'))
            return False
        if first[0] != sale_id:
            return False
        conn.execute('INSERT INTO first_sale_moment VALUES(1,?,?)', (sale_id, 'reserved'))
        return True


MAYBE = '\n(Idi mundu kuda vachi undavachu; sale okkate.)'


def _asked(send, text):
    """(answer, maybe): maybe = Telegram may have shown the message although its answer got lost on the way."""
    import telegram_diagnostics
    def call(state):
        before = state['errors']['timeout'] + state['errors']['invalid_response']
        answer = send(text)
        return answer, answer is False and state['errors']['timeout'] + state['errors']['invalid_response'] > before
    state = telegram_diagnostics._current.get()
    if state is not None:
        return call(state)
    with telegram_diagnostics.session() as state:
        return call(state)


def _telegram_works_since(stamp, db_path):
    """True when another message was surely delivered after this moment."""
    with auto.connect(db_path) as conn:
        try:
            return conn.execute('SELECT 1 FROM message_sends WHERE delivered=1 AND ts>? LIMIT 1', (stamp,)).fetchone() is not None
        except sqlite3.Error:
            return False


def deliver(db_path,rows,send,now=None):
    import sale_sources
    sale_sources.queue_evening(db_path)
    with auto.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():return 0
        pending=conn.execute('SELECT sale_id,aid FROM gumroad_sales WHERE active=1 AND notified=0 ORDER BY ts,sale_id').fetchall()
    sample_ids={r["aid"] for r in __import__("gumroad_samples").rows(db_path)}
    delivered=0
    maybe=auto.get('sales_maybe_told',{},db_path)
    for sid,aid in pending:
        row=rows.get(aid)
        if not row:continue
        # An uncertain message is not repeated every day: it waits until Telegram surely works, then comes once more, marked.
        if sid in maybe and not _telegram_works_since(maybe[sid],db_path):continue
        try:
            with auto.connect(db_path) as conn:
                schema(conn)
                attribution = conn.execute('SELECT source,real FROM sale_sources WHERE sale_id=?', (sid,)).fetchone()
            source = attribution[0] if attribution else 'unknown'
            first = aid not in sample_ids and claim_first_sale(sid, db_path)
            import money_card
            like = money_card.after_first_sale(aid, row['title'], db_path) if first else ()
            text = first_sale_notice(row['title'], source, like) if first else sale_notice(
                row['title'], aid in sample_ids, source, bool(attribution and not attribution[1]))
            sent,unsure=_asked(send,text.replace('\nNext:',MAYBE+'\nNext:',1) if sid in maybe else text)
        except Exception:
            continue
        if unsure:
            maybe[sid]=(now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat()
            auto.put('sales_maybe_told',maybe,db_path)
        if sent is False:continue
        if maybe.pop(sid,None):auto.put('sales_maybe_told',maybe,db_path)
        with auto.connect(db_path) as conn:
            conn.execute('UPDATE gumroad_sales SET notified=1 WHERE sale_id=?',(sid,))
            if first:
                conn.execute("UPDATE first_sale_moment SET state='delivered' WHERE sale_id=?", (sid,))
        delivered+=1
    return delivered
