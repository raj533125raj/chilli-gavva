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


OTHER = 0          # Y6-A: the number for products of the shop that the robot did not list (the owner made them by hand)
OTHER_NAMES, RETURNS = 'sales_other_names', 'sales_returns'


def _returned(changes, db_path=None):
    """Y6-A: money went back (or came again after a won dispute): drafts, shelf and one evening line follow the shop."""
    import aftersale_drafts
    import money_card
    waiting = auto.get(RETURNS, [], db_path) or []
    for sid, aid, active in changes:
        waiting.append([aid, bool(active)])
        aftersale_drafts.on_change(sid, active, db_path)
        front = auto.get(money_card.FRONT, [], db_path) or []
        if not active and front[:1] == [aid] and not any(r['id'] == aid and r['sales'] for r in counts(db_path)):
            auto.put(money_card.FRONT, [], db_path)
    auto.put(RETURNS, waiting[-50:], db_path)


def returns_line(db_path=None):
    """'' or one short evening line about money that went back; money_watch shows it and clears it after the card was delivered."""
    rows = auto.get(RETURNS, [], db_path) or []
    parts = []
    for words, kind in (('vellindi', False), ('vachindi', True)):
        numbers = [f'#{aid}' for aid, active in rows if active is kind]
        if numbers:
            parts.append(f"Dabbu venakki {words}: {', '.join(numbers[:4])}" + (f' +{len(numbers) - 4}' if len(numbers) > 4 else ''))
    return '; '.join(parts)


REST, PAGES, TURNS = 'sales_rest', 100, 40      # a long look back that did not fit into one run


def _pages(client, after, db_path):
    """The shop's sales, newest first, at most PAGES pages; then the part an earlier long look left over (Y6-I-1).
    At 50 sales a day a look back over 60 days is 300 pages: it used to stop with an error every day, so older refunds were never seen."""
    def read(after, page, turn):
        seen = {page} if page else set()
        for _ in range(PAGES):
            result = client.list_sales(after=after,page_key=page)
            yield result
            page = result.get('next_page_key')
            if not page:
                return
            if not isinstance(page,str) or page in seen:raise APIError('Sales pagination sari ledu')
            seen.add(page)
        if turn >= TURNS:raise APIError('Sales pages ekkuva')
        left.append({'after':after,'page':page,'turn':turn+1})
    left, rest = [], auto.get(REST, None, db_path)
    yield from read(after, None, 0)
    if left:
        if rest:raise APIError('Sales pages ekkuva; next run lo continue chestanu')
        auto.put(REST, left[0], db_path)
    elif rest:
        try:
            yield from read(rest['after'], rest['page'], rest['turn'])
        except APIError as exc:
            if exc.status in (401,403):raise
            if exc.status is not None and exc.status < 500 and exc.status != 429 or rest['turn'] >= TURNS:
                auto.put(REST, None, db_path)             # the place marker is not good any more: tomorrow's look starts again
            return
        auto.put(REST, left[0] if left else None, db_path)


def watch(db_path=None, now=None, client=None, send=None, tell=True):
    """tell=False: read the numbers only. A silent read never uses up a message (the first sale is celebrated once)."""
    if not tell:
        send = lambda _text: False
    if send is None:
        import notify
        send = notify.send
    rows = auto.records(db_path)
    sample_ids={r["aid"] for r in __import__("gumroad_samples").rows(db_path)}
    if client is None and (not auto.configured_token() or not auto.get('probe',{},db_path).get('ok')):
        return deliver(db_path,rows,send,now) if tell else 0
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
    if after and auto.get('sales_deep_day', '', db_path) != today and not auto.get(REST, None, db_path):
        auto.put('sales_deep_day', today, db_path)
        # Y6-A: money can go back later than that (a card dispute): once a week the read goes back 200 days.
        long = (auto.get('sales_long_day', '', db_path) or '') <= (dt.date.fromisoformat(today) - dt.timedelta(days=7)).isoformat()
        if long:
            auto.put('sales_long_day', today, db_path)
        after = min(after, (dt.date.fromisoformat(today) - dt.timedelta(days=200 if long else 60)).isoformat())
    newest = prior
    new_sale_callbacks, changed, names = [], [], auto.get(OTHER_NAMES, {}, db_path) or {}
    with auto.connect(db_path) as conn:schema(conn)
    try:
        for result in _pages(client, after, db_path):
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
                if sale.get('is_bundle_product_purchase'):continue      # the parts of a bundle; the bundle has its own row
                if pid not in mapping:                                   # a product the owner made by hand: a sale all the same
                    if not isinstance(pid,str) or not pid:continue
                    names[sid]=' '.join(str(sale.get('product_name') or 'Shop product').split())[:90]
                row=mapping.get(pid) or {'aid':OTHER};active=not (sale.get('refunded') or (sale.get('disputed') and not sale.get('dispute_won'))
                                           or sale.get('chargebacked') or sale.get('chargedback'))
                price=sale.get('price');currency=sale.get('currency')
                amount=price/100 if type(price) is int and price>=0 else None
                currency=currency.upper() if isinstance(currency,str) and re.fullmatch('[A-Za-z]{3}',currency) else None
                with auto.connect(db_path) as conn:
                    conn.execute('BEGIN IMMEDIATE')
                    old=conn.execute('SELECT ledger_id,active,aid FROM gumroad_sales WHERE sale_id=?',(sid,)).fetchone()
                    __import__('money_accountant').note(conn,sid,sale,auto.local_day(stamp),today,active)      # Y6-E-3: price, fee, money back
                    if old:
                        if old[2]==OTHER and row['aid']!=OTHER:          # the robot knows this product now
                            conn.execute('UPDATE gumroad_sales SET aid=? WHERE sale_id=?',(row['aid'],sid))
                            conn.execute('UPDATE sales SET pack_id=? WHERE id=?',(str(row['aid']),old[0]))
                        conn.execute('UPDATE gumroad_sales SET active=? WHERE sale_id=?',(int(active),sid))
                        conn.execute('UPDATE sales SET count=?,amount=?,currency=? WHERE id=?',
                                     (int(active and row["aid"] not in sample_ids),amount if active else None,currency,old[0]))
                        import sale_sources
                        _source, real = sale_sources.record(conn, sid, old[0], sale, site_base)
                        conn.execute('UPDATE sales SET count=? WHERE id=?',
                                     (int(active and real and row['aid'] not in sample_ids), old[0]))
                        if bool(old[1])!=active and real and row['aid'] not in sample_ids:changed.append((sid,row['aid'],active))
                        continue
                    ledger=conn.execute("INSERT INTO sales(pack_id,store,count,ts,note,amount,currency) VALUES(?,'Gumroad',?,?, '',?,?)",
                                        (str(row['aid']),int(active and row["aid"] not in sample_ids),normalized,amount if active else None,currency)).lastrowid
                    conn.execute('INSERT INTO gumroad_sales VALUES(?,?,?,?,?,?,?)',
                                 (sid,row['aid'],normalized,auto.local_day(stamp),ledger,int(active),0 if active else 1))
                    import sale_sources
                    _source, real = sale_sources.record(conn, sid, ledger, sale, site_base)
                    conn.execute('UPDATE sales SET count=? WHERE id=?',
                                 (int(active and real and row['aid'] not in sample_ids), ledger))
                    if active and real and row["aid"] not in sample_ids and row['aid']!=OTHER:
                        new_sale_callbacks.append((sid, row['aid'], normalized, stamp))
                    if analytics is not None:
                        # CXLF-1: which channel brought this buyer (referrer when Gumroad gives one), private.
                        analytics.record_sale(conn,sid,row['aid'],auto.local_day(stamp),sale.get('referrer'),site_base)
        if names:auto.put(OTHER_NAMES,names,db_path)
        if newest:auto.put('sales_cursor',newest,db_path)
        auto.put('sales_read_day',auto.local_day(now),db_path)   # S1-J-1: 'sales 0' is true only after a real read
    except (APIError,ValueError,sqlite3.Error) as exc:
        reason=exc.reason if isinstance(exc,APIError) else 'Sales response check fail ayindi'
        if isinstance(exc,APIError) and exc.status in (401,403,404):
            auto.put('enabled',False,db_path);auto.put('probe',{'ok':False,'reason':reason},db_path)
        send(reason+'\nNext: /autolist status')
    if changed:
        try:
            _returned(changed, db_path)
        except Exception:
            pass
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
    return deliver(db_path,rows,send,now) if tell else 0


def sale_notice(title, sample=False, source='unknown', download=False):
    prefix = 'Free download vachindi ✅ ' if sample else 'Download vachindi ✅ ' if download else 'Sale vachindi 🎉 '
    return prefix + title + (' — source: ' + source if not sample else '') + '\nNext: /selltest list'


def many_notice(rows, copies=0):
    """Three or more sales in one message, so a good day never uses up the messages of the day. rows: [(title, source)]"""
    from collections import Counter
    packs = [f'{title[:60]} x{n}' if n > 1 else title[:60] for title, n in Counter(title for title, _s in rows).most_common()]
    sources = ', '.join(f'{name} {n}' for name, n in Counter(source for _t, source in rows).most_common(4))
    return (f'Sale vachindi 🎉 {len(rows)} kotha sales\n' + '; '.join(packs[:4]) + (f'; +{len(packs) - 4}' if len(packs) > 4 else '')
            + f'\nEkkada nunchi: {sources}\nNext: /money')


def first_sale_notice(title, source, like=()):
    title = ' '.join(str(title).split())[:90]
    return (f'Sale vachindi 🎉 Modati real sale — {title}; source: {source}\n'
            '1. Thank-you matalu ready: /aftersale lo unnayi.\n'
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


def _unclaim(sale_id, db_path=None):
    """Y6-A: the message surely did not reach the phone (night, no Telegram): the celebration is still open."""
    with auto.connect(db_path) as conn:
        conn.execute("DELETE FROM first_sale_moment WHERE sale_id=? AND state='reserved'", (sale_id,))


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
    sale_sources.queue_evening(db_path, now)
    with auto.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():return 0
        pending=conn.execute('SELECT sale_id,aid FROM gumroad_sales WHERE active=1 AND notified=0 ORDER BY ts,sale_id').fetchall()
    sample_ids={r["aid"] for r in __import__("gumroad_samples").rows(db_path)}
    delivered=0
    names=auto.get(OTHER_NAMES,{},db_path) or {}
    maybe=auto.get('sales_maybe_told',{},db_path)

    def facts(sid):
        """(source, a real sale, copies)"""
        with auto.connect(db_path) as conn:
            schema(conn)
            found=conn.execute('SELECT source,real,evidence FROM sale_sources WHERE sale_id=?',(sid,)).fetchone()
        return (found[0],bool(found[1]),sale_sources.copies(found[2])) if found else ('unknown',True,1)

    def tell(ids,text,first=False):
        nonlocal delivered
        sent,unsure=_asked(send,text)
        stamp=(now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat()
        if unsure:
            maybe.update(dict.fromkeys(ids,stamp));auto.put('sales_maybe_told',maybe,db_path)
        if sent is False:
            if first and not unsure and ids[0] not in maybe:_unclaim(ids[0],db_path)
            return
        if [maybe.pop(sid) for sid in ids if sid in maybe]:auto.put('sales_maybe_told',maybe,db_path)
        with auto.connect(db_path) as conn:
            conn.executemany('UPDATE gumroad_sales SET notified=1 WHERE sale_id=?',[(sid,) for sid in ids])
            if first:
                conn.execute("UPDATE first_sale_moment SET state='delivered' WHERE sale_id=?",(ids[0],))
        delivered+=len(ids)

    single=[]
    for sid,aid in pending:
        title=rows[aid]['title'] if rows.get(aid) else names.get(sid) if aid==OTHER else None
        if not title:continue
        # An uncertain message is not repeated every day: it waits until Telegram surely works, then comes once more, marked.
        if sid in maybe and not _telegram_works_since(maybe[sid],db_path):continue
        try:
            source,real,copies=facts(sid)
            if aid not in sample_ids and claim_first_sale(sid,db_path):
                import money_card
                like=money_card.after_first_sale(aid,title,db_path) if aid!=OTHER else ()
                tell([sid],first_sale_notice(title,source,like),True)
            else:
                single.append((sid,aid,title,source,real,copies))
        except Exception as exc:
            print(f'Sale message for pack {aid} not sent, next run tries again: {type(exc).__name__}')
            continue
    paid=[r for r in single if r[4] and r[1] not in sample_ids and r[0] not in maybe]
    if len(paid)>2:                                             # one message for all of them
        try:
            tell([r[0] for r in paid],many_notice([(r[2],r[3]) for r in paid]))
        except Exception as exc:
            print(f'Sale message for {len(paid)} packs not sent, next run tries again: {type(exc).__name__}')
        single=[r for r in single if r not in paid]
    free=[r for r in single if r[1] in sample_ids and r[0] not in maybe]
    if len(free)>5:                                             # Y5-I-1: 200 free downloads in a day are one message, not 200
        try:
            tell([r[0] for r in free],f'Free samples: {len(free)} downloads vachayi 🎁 Okkokkati cheppakunda ikkada kalipanu.\nNext: /money')
        except Exception as exc:
            print(f'Message for {len(free)} free downloads not sent, next run tries again: {type(exc).__name__}')
        single=[r for r in single if r not in free]
    with auto.connect(db_path) as conn:
        told=sum(1 for aid,real in conn.execute('SELECT g.aid,COALESCE(a.real,1) FROM gumroad_sales g LEFT JOIN sale_sources a ON a.sale_id=g.sale_id '
            'WHERE g.notified=1 AND g.active=1 AND g.day=?',(auto.local_day(now),)) if real and aid not in sample_ids)      # Y6-E: only paid sales have a number
    for sid,aid,title,source,real,copies in single:
        text=sale_notice(title+(f' ({copies} copies)' if copies>1 else ''),aid in sample_ids,source,not real)
        if real and aid not in sample_ids and told+delivered:   # two equal messages on one day would be taken for a repeat
            text=text.replace('\nNext:',f' (ee roju #{told+delivered+1})\nNext:',1)
        try:
            tell([sid],text.replace('\nNext:',MAYBE+'\nNext:',1) if sid in maybe else text)
        except Exception as exc:
            print(f'Sale message for pack {aid} not sent, next run tries again: {type(exc).__name__}')
    return delivered
