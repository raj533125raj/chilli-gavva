"""phone_story.py - the story of one product, and what the robot did today or this week, from its own records.

product(57): when it came, who said yes, whether the files are right, whether it is for sale, and the ONE thing that is missing.
did(1), did(7): true numbers against yesterday or last week, the best and the worst thing. A number nobody counted is said to be unknown.
"""
import datetime as dt
import sqlite3

import phone_reasons


def _rows(conn, sql, *args):
    try:
        return conn.execute(sql, args).fetchall()
    except sqlite3.OperationalError:                      # that part of the robot never ran
        return []


def sales(db_path=None):
    """[(Indian day, pack number, count)]: real sales only. Gumroad sales as gumroad_sales counts them (no refund, no test, no free sample),
    and what he wrote down himself for other shops."""
    import gumroad_sales
    import guardrails
    out = [(str(r['day']), str(r['id']), int(r['sales'] or 0)) for r in gumroad_sales.counts(db_path)]
    with guardrails.connect(db_path) as conn:
        out += [(str(_local(ts) or ''), str(pack), int(count or 0)) for ts, pack, count in _rows(conn, "SELECT ts,pack_id,count FROM sales WHERE COALESCE(store,'')!='Gumroad'")]
    return out


def _local(stamp):
    """The Indian day of a saved time (saved times without a zone are UTC), or None."""
    import notification_hours
    try:
        return notification_hours.local_now(dt.datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))).date()
    except ValueError:
        return None


def _day(stamp):
    day = stamp if isinstance(stamp, dt.date) else _local(stamp)
    return f'{day.day} {day:%b}' if day else ''


def _marks(review):
    import re
    found = re.search(r'\b(\d{1,3})/100', str(review or ''))
    return f' ({found.group(1)} marks)' if found else ''


def product(aid, db_path=None, now=None):
    """At most five lines about one product or Draft."""
    import gumroad_autolist as auto
    import guardrails
    import owner_titles
    item = guardrails.get_approval(aid, db_path)
    record = auto.records(db_path).get(aid)
    if not item and auto.get(f'truth_hold_{aid}', None, db_path):
        return f'#{aid} shop lo pettaledu.\nMigilindi: {missing(aid, ("built", ""), ("ready",), record, db_path, now)}\nNext: /ready {aid}'
    if not item:
        return f'#{aid} dorakaledu. Number okasari chudandi.\nNext: /find {aid}'
    name = (record or {}).get('title') or owner_titles.owner_title(item)
    head = f'#{aid} {name[:60].rstrip()}'
    with guardrails.connect(db_path) as conn:
        item = dict(item, reason=(_rows(conn, 'SELECT reason FROM approvals WHERE id=?', aid) or [('',)])[0][0])
        built = (_rows(conn, 'SELECT status,note,ts FROM product_builds WHERE approval_id=? ORDER BY ts DESC LIMIT 1', aid) or [None])[0]
        truth = (_rows(conn, 'SELECT verdict FROM truth_checks WHERE approval_id=?', aid) or [None])[0]
    sold = sum(count for _d, pack, count in sales(db_path) if pack == str(aid))
    came = f"{_day(item['ts'])} na Draft vachindi"
    by = 'nenu' if str(item.get('reason') or '') == 'auto-approved' or 'auto' in str(item.get('reason') or '').lower() else 'meeru'
    if item['status'] == 'pending':
        return '\n'.join([head, came + _marks(item.get('review')) + '.', 'Migilindi: mee OK. Emi cheppakapothe 24 gantala tarvata nene decide chestanu.', f'Next: /view {aid}'])
    decided = _day(item.get('decided_ts')) if item.get('decided_ts') else ''
    if item['status'] != 'approved':
        why = phone_reasons.say(item['reason']) if phone_reasons.group(item.get('reason')) else str(item.get('reason') or 'meeru vaddu annaru')[:90]
        return '\n'.join([head, f"{came}; {decided} {by if item.get('reason') else 'meeru'} vaddu annamu{_marks(item.get('review'))}." if by == 'nenu' else f'{came}; {decided} vaddu annaru.',
                          'Enduku: ' + why.rstrip('.') + '.', 'Next: /next (tarvata vachhe products)'])
    lines = [head, f"{came}; {decided or 'tarvata'} {by} OK {'cheppanu' if by == 'nenu' else 'chepparu'}{_marks(item.get('review'))}."]
    fine = bool(built) and built[0] == 'built' and (truth is None or truth[0] == 'ready')
    made = f'{_day(built[2])} na files tayaru' if built and built[0] == 'built' else ''
    if record and record['state'] == 'listed':
        lines.append((made + ' ✅; ' if made else '') + f"{_day(dt.date.fromisoformat(record['day']))} nunchi shop lo undi ✅")
        lines.append(f'Sales {sold}' + (' 🎉.' if sold else '. Migilindi: janam chudali.'))
        return '\n'.join(lines + ['Next: /money' if sold else 'Next: /traffic'])
    if made:
        lines.append(made + (' ✅, check pass.' if fine else ', kani check pass avvaledu.'))
    if record and record['state'] == 'disabled':
        return '\n'.join(lines + ['Shop nunchi teesesaru.', f'Next: /relist {aid}'])
    return '\n'.join(lines + ['Migilindi: ' + missing(aid, built, truth, record, db_path, now), f'Next: /pack {aid}' if fine else 'Next: /autolist'])


def missing(aid, built, truth, record, db_path=None, now=None):
    """The one thing that keeps an approved product out of the shop."""
    import gumroad_autolist as auto
    import product_builder
    if product_builder.is_held(aid, db_path):
        return phone_reasons.say('Owner hold: NOT FOR SALE')
    if not built:
        return 'files tayaru cheyadam. ' + phone_reasons.SOON
    if built[0] != 'built':
        return phone_reasons.say(built[1] or built[0])
    if truth is not None and truth[0] != 'ready':
        return phone_reasons.say('page text files tho match kaaledu')
    if record and record['state'] == 'failed':
        fail = auto.get('last_fail', {}, db_path) or {}
        return phone_reasons.say(fail.get('reason') if str(fail.get('aid')) == str(aid) else 'retry')
    held = (auto.get(f'truth_hold_{aid}', {}, db_path) or {}).get('reasons') or []
    block = ((auto.get('autolist_run', {}, db_path) or {}).get('blocks') or {}).get(str(aid))
    if held:                                              # the exact words that the files do not keep
        import listing_truth
        return f"page lo cheppinadi file lo ledu: {listing_truth.say(held[0])[:80].rstrip('. ')}. Robot text malli rastundi."
    if block:
        import ready_queue
        return phone_reasons.say(ready_queue.BLOCK_WORDS.get(block, block))
    if auto.get('enabled', False, db_path) is not True:
        return phone_reasons.say('Autolist OFF')
    return 'turn. Rojuki 2 products matrame pedatanu, idi line lo undi.'


# ---- today, this week --------------------------------------------------------------------------------------------------------------
def numbers(first, last, db_path=None):
    """{what: count or None} between two Indian days, both included."""
    import guardrails
    span = {str(first + dt.timedelta(days=n)) for n in range((last - first).days + 1)}
    with guardrails.connect(db_path) as conn:
        inside = lambda sql: sum(int(row[1] or 0) for row in _rows(conn, sql) if str(_local(row[0]) or '') in span)  # noqa: E731
        listed = sum(1 for (day,) in _rows(conn, 'SELECT day FROM gumroad_success') if str(day) in span)
        return {'listed': listed, 'built': inside("SELECT ts,1 FROM product_builds WHERE status='built'"), 'sales': sum(count for day, _p, count in sales(db_path) if day in span),
                'yes': inside("SELECT decided_ts,1 FROM approvals WHERE kind='public_draft' AND status='approved' AND decided_ts IS NOT NULL"),
                'no': inside("SELECT decided_ts,1 FROM approvals WHERE kind='public_draft' AND status='rejected' AND decided_ts IS NOT NULL"),
                'failed': inside("SELECT ts,1 FROM product_builds WHERE status IN ('needs_fix','retry','failed')")}


def did(days=1, db_path=None, now=None):
    """What the robot did today (days=1) or in the last seven days, against the same time before."""
    import notification_hours
    import ready_queue
    today = notification_hours.local_now(now).date()
    first = today - dt.timedelta(days=days - 1)
    new, old = numbers(first, today, db_path), numbers(first - dt.timedelta(days=days), first - dt.timedelta(days=1), db_path)
    when, before = ('Ee roju', 'ninna') if days == 1 else (f'Ee {days} rojullo', f'mundu {days} rojullo')
    part = lambda key, words: f'{words} {new[key]} ({before} {old[key]})'  # noqa: E731
    lines = [f"{when}: {part('listed', 'shop lo pettinavi')}, {part('sales', 'sales')}.",
             f"{part('built', 'Files tayaru')}; drafts ki OK {new['yes']}, vaddu {new['no']}."]
    best = f"{new['sales']} sales vachayi 🎉" if new['sales'] else f"{new['listed']} kotha products shop lo ki vellayi" if new['listed'] else f"{new['built']} packs tayaru ayyayi" if new['built'] else ''
    why = '' if new['listed'] else ready_queue.why_not_listed(db_path, now)
    worst = f"{new['failed']} files sariga raaledu, malli chestunna" if new['failed'] else 'shop lo kothadi pettaledu. ' + phone_reasons.say(why).rstrip('.') if why else ''
    lines.append('Manchidi: ' + (best or 'inka emi ledu') + '. ' + ('Baagalenidi: ' + worst if worst else 'Baagalenidi emi ledu') + '.')
    return '\n'.join(lines + ['Next: ' + ('/did week' if days == 1 else '/week')])
