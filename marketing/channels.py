"""CXLC-1/2: the outward channel actions of the Captain's plan — Pinterest Pins and Telegram channel posts.

Both act only through official APIs and only behind the owner's switches:
  Pinterest  PINTEREST_ACCESS_TOKEN (+ PINTEREST_BOARD_ID fallback) and /autolist on; max 5 Pins a day in
             total (shared with the older planner path); each Pin goes to a keyword board and links to the
             free sample, else the live site page, else the store page — always with utm_source=pins (utm.py).
             Without a token the Pins stay ready files (Sunday card shows one "Optional: Pinterest" line).
  Channel    /channel @name and /autolist on; the public channel cap (3 a day, durable receipts) is kept.
             Launch post per new product + one "Free sample → Full version" post when a sample exists.
Every real post is reported to the owner through the message budget (evening card / /more).
"""
import hashlib
import json
import os
from pathlib import Path

import gumroad_autolist as auto

FUNNEL = 'Free sample → Full version'
PIN_DAILY = 5
# Refusals raised by pinterest_api.Client.create_pin BEFORE anything is sent: safe to try again later.
PIN_PRE_SEND = ('Pin listed Pack link sari ledu', 'Pin public copy safe kaadu', 'Pin PNG file sari ledu',
                'Pin PNG format kavali', 'Pin image verify kaaledu', 'Pinterest token/board ID ledu; OFF lo undi')


def _allowed(db_path):
    import cycle_safety
    return auto.enabled(db_path) and auto.guardrails.automation_allowed(db_path) and not cycle_safety.paused(db_path)


def _report(text, db_path, now):
    import message_diet
    message_diet.enqueue(text, db_path, now, group='post')


# ---- Pinterest -------------------------------------------------------------------------------------
def pinterest_ready(ctx, env=None):
    env = os.environ if env is None else env
    return bool(ctx.get('pinterest_client') or env.get('PINTEREST_ACCESS_TOKEN', '').strip())


def pin_link(aid, ctx):
    """(link, kind): free sample first, then the live site page, then the store page."""
    import gumroad_samples
    import selltest_site
    import site_seo
    import tg_listed
    db = ctx.get('db_path')
    sample = gumroad_samples.lead_link(int(aid), db)
    if sample:
        return sample, 'sample'
    live = auto.get(f'pages-cover:{aid}:cover.png', None, db) or (
        site_seo.auto_on(db) and int(aid) in (auto.get(site_seo.REQUEST_KEY, {}, db) or {}).get('listed', []))
    if live:
        return selltest_site.base_url(db) + f'/listed-{aid}/', 'site'
    row = tg_listed.get_listed(int(aid), db)
    return (row['url'], 'store') if row else ('', '')


def _pin_meta(folder, name):
    data = json.loads((Path(folder) / 'pins.json').read_text(encoding='utf-8'))
    return next((p for p in data.get('pins') or [] if p.get('file') == name), None)


def post_pin(job, ctx, image, env=None):
    """Post one checked Pin image. Returns (state, detail)."""
    import pinterest_api
    from gumroad_api import APIError
    db, now = ctx.get('db_path'), ctx.get('now')
    env = os.environ if env is None else env
    if not _allowed(db):
        return 'done', 'ready file ' + image.name + ' (Autolist OFF: post cheyaledu)'
    meta = _pin_meta(image.parent, image.name)
    if not meta:
        return 'failed', 'pin details ledu'
    link, kind = pin_link(job['aid'], ctx)
    if not link:
        return 'skipped', 'pin link ledu'
    description = meta['description']
    if kind == 'sample':
        description = (FUNNEL + ': ' + description)[:800]
    description = __import__('public_channel').pin_description(description, db)
    key = hashlib.sha256((meta['title'] + '\n' + description + '\n' + link).encode() + image.read_bytes()).hexdigest()
    day = auto.local_day(now)
    with auto.connect(db) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_posts (asset_key TEXT PRIMARY KEY, day TEXT, state TEXT, pin_id TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS pinterest_daily (day TEXT, asset_key TEXT, PRIMARY KEY(day,asset_key))')
        conn.execute('BEGIN IMMEDIATE')
        old = conn.execute('SELECT state,pin_id FROM pinterest_posts WHERE asset_key=?', (key,)).fetchone()
        if old and old[0] == 'posted':
            return 'done', 'posted ' + str(old[1])
        if old and old[0] in ('working', 'uncertain'):
            return 'skipped', 'mundu Pin result confirm kaaledu; repeat cheyanu'
        if conn.execute('SELECT COUNT(*) FROM pinterest_daily WHERE day=?', (day,)).fetchone()[0] >= __import__('switch_board').room('pinterest', PIN_DAILY, db, now):
            return 'skipped', 'ee roju 5 Pins ayyayi'
        conn.execute('INSERT OR IGNORE INTO pinterest_daily VALUES(?,?)', (day, key))
        conn.execute("INSERT OR REPLACE INTO pinterest_posts VALUES(?,?,'working',NULL)", (key, day))
    client = ctx.get('pinterest_client')
    try:
        import selltest_site
        if client is None:
            client = pinterest_api.Client(env.get('PINTEREST_ACCESS_TOKEN', ''), env.get('PINTEREST_BOARD_ID', ''))
        if not getattr(client, 'site_base', ''):
            client.site_base = selltest_site.base_url(db)   # lets the Pin link to our live site page
        board = meta.get('board') or ''
        try:
            client.board_id = client.ensure_board(board, db) if board else client.board_id
        except APIError:
            if not client.board_id:
                raise
        pin_id = client.create_pin(meta['title'], description, link, image)
    except APIError as exc:
        sent = exc.status is not None or exc.reason not in PIN_PRE_SEND
        with auto.connect(db) as conn:
            conn.execute('UPDATE pinterest_posts SET state=? WHERE asset_key=?', ('uncertain' if sent and not exc.status
                                                                                 else 'failed', key))
            if not sent:
                conn.execute('DELETE FROM pinterest_daily WHERE day=? AND asset_key=?', (day, key))  # nothing was sent
        return 'failed', exc.reason
    with auto.connect(db) as conn:
        conn.execute("UPDATE pinterest_posts SET state='posted',pin_id=? WHERE asset_key=?", (pin_id, key))
    _report(f'Pinterest Pin pettanu ✅ Pack #{job["aid"]} ({kind})\nhttps://www.pinterest.com/pin/{pin_id}/\nNext: /team plan', db, now)
    return 'done', f'posted {pin_id} -> {kind}'


# ---- Telegram buyer channel -------------------------------------------------------------------------
def _cover(aid, ctx, sample=False):
    from marketing import runners
    pack = runners.pack_dir(aid, ctx)
    if pack is None:
        return None
    if sample:
        pack = runners.products_root(ctx) / 'lead-samples' / pack.name
    cover = pack / 'cover.png'
    return cover if cover.is_file() and not cover.is_symlink() else None


def buyer_title(aid, ctx):
    """The pack's own listing title (what buyers see in the store), not the internal draft title."""
    from marketing import runners
    import pin_ready
    pack = runners.pack_dir(aid, ctx)
    return (pin_ready.read_listing(pack).get('title') or '').strip() if pack is not None else ''


def channel_caption(aid, kind, ctx):
    """4 short lines: title, one honest line, the funnel, one tracked link. Raises ValueError when unsafe."""
    import gumroad_samples
    import public_channel
    import secret_guard
    import sell_ready
    import selltest_site
    import tg_listed
    db = ctx.get('db_path')
    row = tg_listed.get_listed(int(aid), db)
    if not row:
        raise ValueError('not listed')
    sample = gumroad_samples.lead_link(int(aid), db)
    title = ' '.join(str(buyer_title(aid, ctx) or row['title'] or '').split())[:120]
    if kind == 'sample-post':
        if not sample:
            raise ValueError('no sample')
        lines = ['Free sample: ' + title, 'Try two real pages first, then choose the full pack.', FUNNEL,
                 selltest_site.tracked_link(sample, 'telegram')]
    else:
        target = sample or row['url']
        lines = [title, 'New digital pack: see the real previews and the full file list.',
                 FUNNEL if sample else 'Full version on Gumroad', selltest_site.tracked_link(target, 'telegram')]
    text = '\n'.join(lines)
    if not title or sell_ready.check_money_text(text) or secret_guard.scan_text(text) or '@' in title or '<' in title:
        raise ValueError('unsafe channel copy')
    public_channel.username(db)  # validated channel name (empty means OFF)
    return text


def channel_post(job, ctx, env=None):
    """Send one channel post of the plan. Returns (state, detail)."""
    import guardrails
    import public_channel
    db, now = ctx.get('db_path'), ctx.get('now')
    channel = public_channel.username(db)
    if not channel:
        return 'skipped', 'Channel OFF (/channel @name)'
    if job['job'] == 'launch-post':
        with public_channel.connect(db) as conn:
            row = conn.execute('SELECT state FROM channel_posts WHERE channel=? AND aid=? ORDER BY rowid DESC LIMIT 1',
                               (channel, int(job['aid']))).fetchone()
        if row and row[0] == 'sent':
            return 'done', 'posted in ' + channel
        if row and row[0] in ('pending', 'reserved'):
            return 'skipped', 'channel queue lo undi (rojuki max 3)'
    if not _allowed(db):
        return 'skipped', 'Autolist OFF: channel post cheyaledu'
    import channel_plan
    if not channel_plan.product_allowed(db):   # T5-B-1: at most every third channel post is a product
        return 'skipped', 'channel lo mundu 2 tips; tarvata product'
    try:
        text = channel_caption(job['aid'], job['job'], ctx)
    except ValueError as exc:
        return 'skipped', 'channel post ready kaaledu (' + str(exc) + ')'
    cover = _cover(job['aid'], ctx, sample=job['job'] == 'sample-post') or _cover(job['aid'], ctx)
    if cover is None:
        return 'skipped', 'cover ledu'
    product = hashlib.sha256(f"{job['job']}:{job['aid']}".encode()).hexdigest()
    day = auto.local_day(now)
    env = {} if guardrails._TEST_DATABASE is not None and env is None else env
    reserved = public_channel.claim(channel, product, day, db, env=env)
    if reserved == 'cap':
        return 'skipped', 'channel ee roju 3 posts ayyayi'
    if reserved != 'reserved':
        return 'skipped', 'channel post already reserved'
    with public_channel.connect(db) as conn:
        conn.execute('INSERT OR REPLACE INTO channel_posts VALUES(?,?,?,?,?,?,?)',
                     (channel, product, int(job['aid']), text, str(cover), 'reserved', day))
    channel_plan.log(True, db, now)
    send = ctx.get('send_channel_photo')
    if send is None:
        import notify
        configured, token, _ = notify._telegram_configured()
        if not token:
            return 'skipped', 'Telegram bot token ledu'
        import telegram_inbox
        send = lambda target, path, caption: telegram_inbox.send_photo(token, target, path, caption=caption)
    try:
        ok = bool(send(channel, str(cover), text))
    except Exception:
        ok = False
    with public_channel.connect(db) as conn:
        conn.execute('UPDATE channel_posts SET state=? WHERE channel=? AND product=?', ('sent' if ok else 'uncertain', channel, product))
    if not ok:
        return 'failed', 'Telegram post confirm kaaledu (repeat cheyanu)'
    _report(f'Buyer Channel lo Pack #{job["aid"]} post pettanu ({job["job"]}).\nNext: /channel status', db, now)
    return 'done', 'posted in ' + channel
